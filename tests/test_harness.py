import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / 'plugins/apple-verification/skills/apple-simulator/scripts/apple_verify.py'
spec = importlib.util.spec_from_file_location('apple_verify', SOURCE)
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)


class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'app'
        self.root.mkdir()
        self.proof = self.root / 'proof.py'
        self.proof.write_text('"""A fixture proof."""\ndef run(ios):\n    ios.check("observed state", True)\n')
        self.evidence = Path(self.temp.name) / 'evidence'

    def run_proof(self, source):
        self.proof.write_text(source)
        run = base.Run(self.root, {}, self.proof, self.evidence)
        def prepare():
            run.manifest['source_built'] = 'same'
        with patch.object(run, 'prepare', prepare), patch.object(run, 'command', return_value={'state': 4}), patch.object(base, 'fingerprint', return_value='same'):
            code = run.prove()
        return run, code

    def test_passing_check_keeps_evidence_after_cleanup(self):
        run, code = self.run_proof('def run(ios): ios.check("observed", True)')
        self.assertEqual(code, 0)
        self.assertEqual(run.manifest['cleanup'], 'complete')
        self.assertTrue((run.folder / 'proof.py').exists())
        self.assertTrue((run.folder / 'report.md').exists())

    def test_empty_proof_is_inconclusive(self):
        run, code = self.run_proof('def run(ios): pass')
        self.assertEqual(code, 2)
        self.assertIn('no assertions', run.manifest['reason'])

    def test_caught_assertion_is_still_failure(self):
        run, code = self.run_proof('def run(ios):\n    try: ios.check("wrong", False, "actual")\n    except Exception: pass\n    ios.check("other", True)')
        self.assertEqual(code, 1)
        self.assertEqual(run.manifest['status'], 'FAIL')

    def test_caught_driver_error_is_inconclusive(self):
        run, code = self.run_proof('def run(ios):\n    ios.driver_errors.append("disconnected")\n    ios.check("other", True)')
        self.assertEqual(code, 2)

    def test_source_change_after_build_is_inconclusive(self):
        run = base.Run(self.root, {}, self.proof, self.evidence)
        def prepare(): run.manifest['source_built'] = 'old'
        with patch.object(run, 'prepare', prepare), patch.object(run, 'command', return_value={'state': 4}), patch.object(base, 'fingerprint', return_value='new'):
            self.assertEqual(run.prove(), 2)
        self.assertIn('Source changed', run.manifest['reason'])

    def test_evidence_inside_app_is_refused(self):
        with self.assertRaises(base.Inconclusive):
            base.Run(self.root, {}, self.proof, self.root / 'evidence')

    def test_symlink_evidence_inside_app_is_refused(self):
        link = Path(self.temp.name) / 'link'
        link.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(base.Inconclusive):
            base.Run(self.root, {}, self.proof, link / 'evidence')

    def test_cleanup_only_targets_owned_uuid(self):
        run = base.Run(self.root, {}, self.proof, self.evidence)
        run.udid = 'owned-device'
        calls = []
        def shell(args, name, **kwargs):
            calls.append(args)
            return 0, json.dumps({'devices': {'runtime': [{'udid': 'someone-elses-device'}]}})
        with patch.object(run, 'shell', side_effect=shell): run.cleanup()
        self.assertEqual(calls[0][-1], 'owned-device')
        self.assertEqual(calls[1][-1], 'owned-device')
        self.assertNotIn('someone-elses-device', str(calls))
        self.assertEqual(run.manifest['cleanup'], 'complete')

    def test_build_preserves_simctl_destination_uuid(self):
        udid = 'A433BC3A-2980-488A-B646-7CA3E08EC723'
        config = {'runtime': 'latest-ios', 'device_type': 'iphone17',
                  'project': 'App.xcodeproj', 'scheme': 'App', 'configuration': 'Debug'}
        run = base.Run(self.root, config, self.proof, self.evidence)
        def shell(args, name, **kwargs):
            if name == 'runtimes':
                return 0, json.dumps(RuntimeSelectionTests().inventory())
            if name == 'create': return 0, udid + '\n'
            if name == 'app-build':
                self.assertEqual(args[args.index('-destination') + 1],
                                 'platform=iOS Simulator,id=' + udid)
                raise base.Inconclusive('Reached build with exact destination')
            return 0, ''
        with patch.object(run, 'shell', side_effect=shell), patch.object(base, 'fingerprint', return_value='same'):
            with self.assertRaisesRegex(base.Inconclusive, 'Reached build'):
                run.prepare()
        self.assertEqual(run.udid, udid)

    def test_cleanup_failure_prevents_pass(self):
        run = base.Run(self.root, {}, self.proof, self.evidence)
        def prepare(): run.manifest['source_built'] = 'same'
        def cleanup(): run.problems.append('device still running')
        with patch.object(run, 'prepare', prepare), patch.object(run, 'command', return_value={'state': 4}), patch.object(base, 'fingerprint', return_value='same'), patch.object(run, 'cleanup', cleanup):
            self.assertEqual(run.prove(), 2)
        self.assertEqual(run.manifest['status'], 'INCONCLUSIVE')

    def test_setup_failure_still_cleans_up_and_writes_report(self):
        run = base.Run(self.root, {}, self.proof, self.evidence)
        with patch.object(run, 'prepare', side_effect=base.Inconclusive('runtime unavailable')):
            self.assertEqual(run.prove(), 2)
        self.assertEqual(run.manifest['cleanup'], 'complete')
        self.assertTrue((run.folder / 'report.md').exists())
        self.assertEqual(run.checks, [])

    def test_negative_assertion_refuses_crashed_app(self):
        run = base.Run(self.root, {}, self.proof, self.evidence)
        with patch.object(run, 'rpc', return_value={'ok': False, 'code': 'APP_NOT_RUNNING'}):
            with self.assertRaises(base.Inconclusive): run.expect_label({'id': 'value'}, 'anything', timeout=0)
        self.assertEqual(run.checks, [])
        self.assertTrue(run.driver_errors)

    def test_wrong_observed_label_fails(self):
        run = base.Run(self.root, {}, self.proof, self.evidence)
        with patch.object(run, 'rpc', return_value={'ok': True, 'element': {'label': 'Count: 1'}}):
            with self.assertRaises(base.CheckFailed): run.expect_label({'id': 'value'}, 'Count: 99', timeout=0)
        self.assertEqual(run.checks[0]['observed'], 'Count: 1')
        self.assertFalse(run.checks[0]['passed'])

    def test_removed_private_idling_option_is_refused(self):
        (self.root / 'App.xcodeproj').mkdir()
        config = {'schema_version': 1, 'project': 'App.xcodeproj', 'scheme': 'App',
                  'configuration': 'Debug', 'app_product': 'Debug/App.app',
                  'bundle_id': 'example.app', 'device_type': 'iphone17',
                  'runtime': 'latest-ios', 'ready': {'id': 'home'},
                  'skip_animation_idle': True}
        path = self.root / 'app.json'
        path.write_text(json.dumps(config))
        with self.assertRaisesRegex(base.Inconclusive, 'public XCTest idling'):
            base.load_config(path, self.root)
        config['skip_animation_idle'] = False
        path.write_text(json.dumps(config))
        self.assertEqual(base.load_config(path, self.root), config)


class RuntimeSelectionTests(unittest.TestCase):
    def inventory(self):
        return {'runtimes': [
            {'identifier': 'com.apple.CoreSimulator.SimRuntime.iOS-27-2', 'version': '27.2',
             'isAvailable': True, 'supportedDeviceTypes': [{'identifier': 'iphone17'}]},
            {'identifier': 'com.apple.CoreSimulator.SimRuntime.iOS-27-2-iPhone19-4', 'version': '27.2',
             'isAvailable': True, 'supportedDeviceTypes': [{'identifier': 'iphone19'}]},
            {'identifier': 'com.apple.CoreSimulator.SimRuntime.iOS-28-0', 'version': '28.0',
             'isAvailable': False, 'supportedDeviceTypes': [{'identifier': 'iphone17'}]}]}

    def test_latest_skips_incompatible_and_unavailable(self):
        self.assertEqual(base.select_runtime(self.inventory(), 'latest-ios', 'iphone17'),
                         'com.apple.CoreSimulator.SimRuntime.iOS-27-2')

    def test_explicit_incompatible_runtime_is_refused(self):
        with self.assertRaises(base.Inconclusive):
            base.select_runtime(self.inventory(), 'com.apple.CoreSimulator.SimRuntime.iOS-27-2-iPhone19-4', 'iphone17')

    def test_missing_compatibility_is_not_assumed(self):
        data = self.inventory()
        for runtime in data['runtimes']: runtime.pop('supportedDeviceTypes')
        with self.assertRaises(base.Inconclusive):
            base.select_runtime(data, 'latest-ios', 'iphone17')


if __name__ == '__main__': unittest.main()
