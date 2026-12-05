#!/usr/bin/env python3
"""API v1: repo-owned Python proofs on an owned iOS simulator."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import plistlib
import runpy
import secrets
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

SKILL = Path(__file__).resolve().parents[1]


class Inconclusive(Exception):
    pass


class CheckFailed(Exception):
    pass


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inside(path, root):
    return path.resolve().is_relative_to(root.resolve())


def load_config(path, root):
    config = json.loads(path.read_text())
    required = {'schema_version', 'project', 'scheme', 'configuration', 'app_product',
                'bundle_id', 'device_type', 'runtime', 'ready'}
    allowed = required | {'launch_args', 'launch_env', 'build_settings', 'skip_animation_idle'}
    if config.keys() - allowed or required - config.keys() or config['schema_version'] != 1:
        raise Inconclusive('Config requires schema_version 1 and the documented fields')
    for key in required - {'schema_version', 'ready'}:
        if not isinstance(config[key], str) or not config[key]:
            raise Inconclusive(f'{key} must be a nonempty string')
    project = root / config['project']
    if not inside(project, root) or not project.is_dir() or project.suffix not in ('.xcodeproj', '.xcworkspace'):
        raise Inconclusive('project must be an existing project/workspace inside the app checkout')
    product = Path(config['app_product'])
    if product.is_absolute() or '..' in product.parts or product.suffix != '.app':
        raise Inconclusive('app_product must be a relative .app path under Build/Products')
    ready = config['ready']
    if not isinstance(ready, dict) or not ready or not all(isinstance(k, str) and isinstance(v, str) for k, v in ready.items()):
        raise Inconclusive('ready must be a nonempty native locator dictionary')
    for key in ('launch_args', 'build_settings'):
        if not isinstance(config.get(key, []), list) or not all(isinstance(v, str) for v in config.get(key, [])):
            raise Inconclusive(f'{key} must be a string array')
    if any('=' not in v or v.startswith('-') for v in config.get('build_settings', [])):
        raise Inconclusive('build_settings must contain KEY=VALUE assignments')
    if not isinstance(config.get('launch_env', {}), dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in config.get('launch_env', {}).items()):
        raise Inconclusive('launch_env must be a string dictionary')
    if not isinstance(config.get('skip_animation_idle', False), bool):
        raise Inconclusive('skip_animation_idle must be a boolean')
    if config.get('skip_animation_idle'):
        raise Inconclusive('skip_animation_idle=true is unsupported; the native runner uses public XCTest idling')
    return config


def select_runtime(inventory, requested, device_type):
    candidates = [r for r in inventory['runtimes']
                  if r.get('isAvailable') and '.iOS-' in r['identifier']
                  and any(d.get('identifier') == device_type
                          for d in r.get('supportedDeviceTypes', []))]
    if requested != 'latest-ios':
        candidates = [r for r in candidates if r['identifier'] == requested]
    if not candidates:
        raise Inconclusive(f'No available iOS runtime matching {requested!r} supports {device_type}')
    return max(candidates, key=lambda r: (tuple(int(n) for n in r['version'].split('.')),
                                         r['identifier']))['identifier']


def fingerprint(root):
    """Git-visible inputs, including dirty/untracked content. Never read dotenv files."""
    result = subprocess.run(['git', '-C', str(root), 'ls-files', '-z', '--cached', '--others', '--exclude-standard'],
                            capture_output=True, check=True)
    files = sorted(set(os.fsdecode(n) for n in result.stdout.split(b'\0') if n))
    h = hashlib.sha256()
    for name in files:
        path = root / name
        if path.name == '.env' or path.name.endswith('.env') or path.name.startswith('.env.'):
            continue
        if path.is_symlink():
            h.update(b'<symlink>' + os.readlink(path).encode())
            continue
        if not inside(path, root):
            raise Inconclusive(f'Source symlink leaves checkout: {name}')
        h.update(name.encode() + b'\0')
        if path.is_file():
            h.update(path.read_bytes())
        elif not path.exists():
            h.update(b'<deleted>')
    return h.hexdigest()


def stop_process(process, graceful=10):
    if process is None or process.poll() is not None:
        return
    try:
        process.wait(timeout=graceful)
        return
    except subprocess.TimeoutExpired:
        pass
    # Popen retains this unreaped child; its PID cannot have been reused.
    os.killpg(process.pid, signal.SIGTERM)
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait(timeout=5)


class Run:
    def __init__(self, root, config, proof, evidence):
        self.root, self.config, self.proof = root, config, proof
        evidence = evidence.resolve()
        if inside(evidence, root) or inside(evidence, SKILL.parents[1]):
            raise Inconclusive('Evidence and build outputs must be outside app and plugin source')
        evidence.mkdir(parents=True, exist_ok=True)
        self.folder = evidence / (time.strftime('%Y%m%d-%H%M%S-') + uuid.uuid4().hex[:8])
        self.folder.mkdir(mode=0o700)
        self.token = secrets.token_hex(24)
        self.udid = None
        self.runner = None
        self.port = None
        self.checks = []
        self.problems = []
        self.driver_errors = []
        self.manifest = {'api_version': 1, 'plugin_version': '0.2.0', 'checkout': str(root),
                         'config': config, 'proof_sha256': digest(proof), 'checks': self.checks,
                         'problems': self.problems, 'driver_errors': self.driver_errors,
                         'status': 'INCONCLUSIVE', 'cleanup': 'not started',
                         'claim': ast.get_docstring(ast.parse(proof.read_text())) or proof.name,
                         'helper': str(Path(__file__).resolve()),
                         'helper_sha256': digest(Path(__file__)),
                         'rerun_argv': [sys.executable, *sys.argv]}
        (self.folder / 'proof.py').write_bytes(proof.read_bytes())

    def record(self, data):
        with (self.folder / 'transcript.jsonl').open('a') as f:
            f.write(json.dumps({'time': time.time(), **data}) + '\n')

    def shell(self, args, name, timeout=120, required=True):
        args = [str(x) for x in args]
        self.record({'command': args, 'log': name + '.log'})
        with (self.folder / (name + '.log')).open('w') as log:
            process = subprocess.Popen(args, cwd=self.root, stdout=log, stderr=subprocess.STDOUT,
                                       start_new_session=True)
            try:
                code = process.wait(timeout=timeout)
            except BaseException:
                stop_process(process, 0)
                raise
        output = (self.folder / (name + '.log')).read_text(errors='replace')
        if required and code:
            raise Inconclusive(f'{name} exited {code}; see {name}.log')
        return code, output

    def rpc(self, body, timeout=30):
        request = urllib.request.Request(f'http://127.0.0.1:{self.port}/',
            data=json.dumps({**body, 'token': self.token}).encode(), method='POST',
            headers={'Content-Type': 'application/json'})
        # Loopback traffic must not go through a user's HTTP proxy.
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(request, timeout=timeout) as response:
            result = json.load(response)
        self.record({'action': body, 'result': result})
        return result

    def command(self, body):
        try:
            result = self.rpc(body)
            if not result.get('ok'):
                raise Inconclusive(f'Driver refused {body.get("op")}: {result}')
            return result
        except Exception as error:
            self.driver_errors.append(str(error))
            raise

    def tap(self, locator):
        return self.command({'op': 'tap', 'sel': locator})

    def check(self, claim, ok, observed=None):
        self.checks.append({'claim': claim, 'passed': bool(ok), 'observed': observed})
        if not ok:
            raise CheckFailed(claim + ': ' + str(observed))

    def expect_label(self, locator, expected, timeout=10):
        deadline = time.monotonic() + timeout
        observed = None
        while True:
            try:
                result = self.rpc({'op': 'get', 'sel': locator})
            except Exception as error:
                self.driver_errors.append(str(error))
                raise
            if not result.get('ok') and result.get('code') != 'NOT_FOUND':
                self.driver_errors.append(str(result))
                raise Inconclusive(str(result))
            observed = result.get('element', {}).get('label')
            if observed == expected or time.monotonic() >= deadline:
                break
            time.sleep(0.2)
        self.check(f'{locator} label equals {expected!r}', observed == expected, observed)

    def expect_refusal(self, body, code):
        try:
            result = self.rpc(body)
        except Exception as error:
            self.driver_errors.append(str(error))
            raise
        self.check(f'{body["op"]} refuses with {code}', not result.get('ok') and result.get('code') == code, result)

    def shot(self, name):
        if not name or Path(name).name != name or name in ('.', '..'):
            raise Inconclusive('Screenshot name must be a single filename component')
        self.shell(['xcrun', 'simctl', 'io', self.udid, 'screenshot', self.folder / (name + '.png')], 'shot-' + name)

    def prepare(self):
        _, rev = self.shell(['git', 'rev-parse', 'HEAD'], 'revision')
        self.manifest['revision'] = rev.strip()
        self.manifest['source_before'] = fingerprint(self.root)
        self.manifest['runner_sources_sha256'] = {str(p.relative_to(SKILL)): digest(p)
            for p in sorted((SKILL / 'runner/Sources').rglob('*.swift'))}
        self.shell(['xcodebuild', '-version'], 'xcode-version')
        _, data = self.shell(['xcrun', 'simctl', 'list', 'runtimes', '-j'], 'runtimes')
        runtime = select_runtime(json.loads(data), self.config['runtime'], self.config['device_type'])
        self.manifest['runtime'] = runtime
        name = 'apple-verify-' + self.folder.name
        _, data = self.shell(['xcrun', 'simctl', 'create', name, self.config['device_type'], runtime], 'create')
        # Validate without lowercasing: Xcode destination matching is case-sensitive.
        uuid.UUID(data.strip())
        self.udid = data.strip()
        self.manifest['simulator'] = self.udid
        self.manifest['simulator_name'] = name
        self.save()
        self.shell(['xcrun', 'simctl', 'boot', self.udid], 'boot')
        self.shell(['xcrun', 'simctl', 'bootstatus', self.udid, '-b'], 'boot-ready', timeout=240)
        destination = 'platform=iOS Simulator,id=' + self.udid
        project = self.root / self.config['project']
        flag = '-workspace' if project.suffix == '.xcworkspace' else '-project'
        self.shell(['xcodebuild', flag, project, '-scheme', self.config['scheme'], '-configuration',
                    self.config['configuration'], '-destination', destination, '-derivedDataPath', self.folder / 'app-build',
                    *self.config.get('build_settings', []), 'build'], 'app-build', timeout=1800)
        app = self.folder / 'app-build/Build/Products' / self.config['app_product']
        with (app / 'Info.plist').open('rb') as f:
            info = plistlib.load(f)
        if info['CFBundleIdentifier'] != self.config['bundle_id']:
            raise Inconclusive('Built app bundle ID differs from config')
        binary = info['CFBundleExecutable']
        if Path(binary).name != binary:
            raise Inconclusive('Invalid executable name in built app')
        self.manifest['binary_sha256'] = digest(app / binary)
        self.manifest['source_built'] = fingerprint(self.root)
        if self.manifest['source_before'] != self.manifest['source_built']:
            raise Inconclusive('Source changed during build; rerun against stable inputs')
        self.shell(['xcodebuild', '-project', SKILL / 'runner/AppleProofRunner.xcodeproj', '-scheme', 'AppleProofRunner',
                    '-destination', destination, '-derivedDataPath', self.folder / 'runner-build',
                    'CODE_SIGNING_ALLOWED=NO', 'build-for-testing'], 'runner-build', timeout=900)
        self.shell(['xcrun', 'simctl', 'install', self.udid, app], 'install')
        _, container = self.shell(['xcrun', 'simctl', 'get_app_container', self.udid, self.config['bundle_id'], 'app'], 'installed-app')
        installed = digest(Path(container.strip()) / binary)
        self.manifest['installed_binary_sha256'] = installed
        if installed != self.manifest['binary_sha256']:
            raise Inconclusive('Installed binary differs from build product')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            self.port = sock.getsockname()[1]
        # Another process can win the port race; the per-run secret makes readiness fail closed.
        xtr = list((self.folder / 'runner-build/Build/Products').glob('*.xctestrun'))
        if len(xtr) != 1:
            raise Inconclusive('Expected exactly one runner xctestrun')
        environment = {**os.environ, 'TEST_RUNNER_APPLE_PROOF_TOKEN': self.token,
                       'TEST_RUNNER_APPLE_PROOF_PORT': str(self.port),
                       'TEST_RUNNER_APPLE_PROOF_BUNDLE': self.config['bundle_id']}
        args = ['xcodebuild', 'test-without-building', '-xctestrun', str(xtr[0]), '-destination', destination,
                '-parallel-testing-enabled', 'NO', '-maximum-concurrent-test-simulator-destinations', '1',
                '-only-testing', 'NativeProofTests/NativeProofTests/testCommands', '-collect-test-diagnostics', 'never',
                '-resultBundlePath', str(self.folder / 'runner.xcresult')]
        self.record({'command': args})
        with (self.folder / 'runner.log').open('w') as log:
            self.runner = subprocess.Popen(args, env=environment, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            if self.runner.poll() is not None:
                raise Inconclusive('Runner exited before ready; see runner.log')
            try:
                if self.rpc({'op': 'ping'}, timeout=2).get('ok'):
                    break
            except (OSError, ValueError, urllib.error.URLError):
                pass
            time.sleep(0.5)
        else:
            raise Inconclusive('Runner readiness timed out')
        self.command({'op': 'launch', 'args': self.config.get('launch_args', []), 'env': self.config.get('launch_env', {})})
        self.command({'op': 'wait', 'sel': self.config['ready'], 'state': 'visible', 'timeout': 30})
        self.manifest['doctor'] = 'Build/installed binary match; runner authenticated; app foreground and ready'

    def save(self):
        (self.folder / 'manifest.json').write_text(json.dumps(self.manifest, indent=2) + '\n')

    def cleanup(self):
        if self.runner:
            try:
                self.rpc({'op': 'shutdown'}, timeout=3)
            except Exception:
                pass
            try:
                stop_process(self.runner)
            except Exception as e:
                self.problems.append('Runner cleanup: ' + str(e))
        if self.udid:
            try:
                self.shell(['xcrun', 'simctl', 'shutdown', self.udid], 'shutdown', required=False)
                self.shell(['xcrun', 'simctl', 'delete', self.udid], 'delete')
                _, output = self.shell(['xcrun', 'simctl', 'list', 'devices', '-j'], 'cleanup-inventory')
                remaining = [d for devices in json.loads(output)['devices'].values() for d in devices if d['udid'] == self.udid]
                if remaining:
                    raise Inconclusive('Owned simulator still exists after deletion')
            except Exception as e:
                self.problems.append('Simulator cleanup: ' + str(e))
        self.manifest['cleanup'] = 'complete' if not self.problems else 'incomplete'

    def prove(self):
        code = 2
        try:
            self.prepare()
            namespace = runpy.run_path(str(self.folder / 'proof.py'))
            self.manifest['claim'] = namespace.get('__doc__') or self.proof.name
            if not callable(namespace.get('run')):
                raise Inconclusive('Proof must define run(ios)')
            namespace['run'](self)
            if self.driver_errors:
                raise Inconclusive('Proof caught driver errors; cannot pass')
            if not self.checks:
                raise Inconclusive('Proof recorded no assertions')
            if any(not c['passed'] for c in self.checks):
                raise CheckFailed('A failed check was caught by the proof')
            if self.command({'op': 'state'}).get('state') != 4:
                raise CheckFailed('App is no longer foreground')
            if fingerprint(self.root) != self.manifest['source_built']:
                raise Inconclusive('Source changed after build')
            self.manifest['status'], code = 'PASS', 0
        except CheckFailed as e:
            self.manifest['status'], code = 'FAIL', 1
            self.manifest['reason'] = str(e)
        except KeyboardInterrupt:
            self.manifest['reason'], code = 'Cancelled', 130
        except Exception as e:
            self.manifest['reason'] = f'{type(e).__name__}: {e}'
        finally:
            if self.runner and self.runner.poll() is None:
                try:
                    (self.folder / 'final-snapshot.json').write_text(json.dumps(self.rpc({'op': 'tree'}), indent=2))
                    self.shot('final')
                except Exception as e:
                    self.problems.append('Final evidence: ' + str(e))
            self.cleanup()
            if self.problems and code == 0:
                self.manifest['status'], code = 'INCONCLUSIVE', 2
            self.manifest['exit_code'] = code
            self.save()
            lines = ['# Verification', '', self.manifest.get('claim', self.proof.name), '',
                     '**' + self.manifest['status'] + '**', '', self.manifest.get('reason', ''), '',
                     '## Checks', '']
            lines += [f'- {"PASS" if c["passed"] else "FAIL"}: {c["claim"]}; observed {c["observed"]}' for c in self.checks]
            lines += ['', '## Evidence', '', '[Manifest](manifest.json) · [Transcript](transcript.jsonl)', '']
            lines += [f'![{p.stem}]({p.name})' for p in sorted(self.folder.glob('*.png'))]
            lines += ['', '## Problems', '', *self.problems, '', 'Cleanup: ' + self.manifest['cleanup'], '',
                      '## Limits', '', 'iOS simulator only. No physical-device, macOS, performance, telemetry or video claims.']
            (self.folder / 'report.md').write_text('\n'.join(lines) + '\n')
        return code


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--api-version', action='version', version='1')
    parser.add_argument('--project-root', required=True, type=Path)
    parser.add_argument('--config', required=True, type=Path)
    parser.add_argument('--proof', required=True, type=Path)
    parser.add_argument('--evidence-dir', required=True, type=Path)
    parser.add_argument('--check', action='store_true', help='Validate inputs without building or touching a device')
    args = parser.parse_args()
    try:
        root = args.project_root.resolve()
        config_path = (root / args.config).resolve()
        proof = (root / args.proof).resolve()
        config = load_config(config_path, root)
        tree = ast.parse(proof.read_text(), filename=str(proof))
        if not any(isinstance(node, ast.FunctionDef) and node.name == 'run' and len(node.args.args) == 1 for node in tree.body):
            raise Inconclusive('Proof must define run(ios)')
        if args.check:
            print(json.dumps({'ok': True, 'api_version': 1, 'config': str(config_path), 'proof': str(proof)}))
            return 0
        run = Run(root, config, proof, args.evidence_dir)
        print(json.dumps({'evidence': str(run.folder)}), flush=True)
        code = run.prove()
        print(json.dumps({'status': run.manifest['status'], 'evidence': str(run.folder), 'exit_code': code}))
        return code
    except Exception as e:
        print(json.dumps({'status': 'INCONCLUSIVE', 'reason': str(e)}), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
