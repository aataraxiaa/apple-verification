# API 1

Requirements: macOS, full Xcode with an available iOS simulator runtime, Python 3.10+,
and a Git app checkout. XcodeGen is needed only to modify/regenerate the checked-in
runner/example projects. The base invokes local Xcode tools, not an MCP server.

The CLI accepts `--project-root`, `--config`, `--proof`, `--evidence-dir`, and `--check`.
`--check` validates config and Python syntax without importing the proof or touching a
device; it does not establish a runtime pass. Exit codes: 0 pass, 1 assertion failure,
2 inconclusive, 130 interrupted. Each actual run prints its unique evidence folder.

## Repo-owned configuration

`schema_version` must be 1. Required fields:

| Field | Meaning |
| --- | --- |
| `project` | Relative `.xcodeproj` or `.xcworkspace` inside app checkout |
| `scheme`, `configuration` | App-owned Xcode build settings |
| `app_product` | Relative `.app` path below DerivedData/Build/Products |
| `bundle_id` | Must match the built app's Info.plist |
| `device_type` | Installed CoreSimulator device type identifier |
| `runtime` | Installed iOS runtime identifier or `latest-ios` |
| `ready` | Native locator, e.g. `{"id":"home"}` |

`latest-ios` selects the newest available iOS runtime whose `supportedDeviceTypes`
includes the configured device. Explicit runtime identifiers must also support that
device; hardware-specific runtimes are not interchangeable with general iOS runtimes.

Optional: `launch_args` string array, `launch_env` string dictionary, `build_settings`
array of `KEY=VALUE` assignments, `skip_animation_idle` boolean. The latter opts into
the reference runner's private XCTest workaround; ordinary XCTest waits are default.
No shell strings are evaluated. Build scripts and proof files are executable repo code.
Use trusted local projects. Configured launch arguments/environment are evidence:
do not put credentials in them.

The plugin uses fresh build directories per attempt. It hashes Git-visible source
(including uncommitted and untracked files), records the revision and hashes, and refuses
source changes during the run. Ignored build inputs and external dependencies are outside
this fingerprint; it is not a hermetic-build guarantee. Keep required inputs tracked and
package resolution pinned. Dotenv content is excluded. No cached-build reuse is attempted.

## Repo-owned proof

A Python file has a claim docstring and `run(ios)` function. Maintained examples live
in the app repo; one-off proofs belong with external evidence. Imports can use Python's
standard library; this prototype does not install app dependencies into the plugin.

- `ios.tap(locator)` — native tap.
- `ios.expect_label(locator, expected, timeout=10)` — bounded wait with a sticky assertion.
- `ios.check(claim, ok, observed=None)` — a sticky assertion; catching its exception cannot produce PASS.
- `ios.shot(name)` — screenshot to evidence.
- `ios.command(body)` — runner operation; a caught refusal still makes the run inconclusive.
- `ios.expect_refusal(body, code)` — explicit negative driver-control assertion.

Locators are dictionaries such as `{"id":"save"}`, `{"label":"Done","role":"button"}`.
Only use `nth` after examining ambiguity; the base never guesses. The runner resolves
locators anew for each action. `command` exposes `tree`, `get`, `wait`, `tap`, `type`,
`key`, `swipe`, `alert`, `state`, `launch`, `terminate`, and the reference runner's other
operations. Consult runner source for advanced payloads; do not invent schemas.

Readiness is setup, not an assertion. A proof must record at least one assertion.
UI refusal is INCONCLUSIVE except when explicitly tested with `expect_refusal`.
An incorrect observed label is FAIL. A disconnected driver must never satisfy a
negative assertion. Final screenshots plus action/observation transcripts are retained;
this prototype does not record video.

## Ownership and evidence

A UUID-named attempt owns one newly created simulator and one runner subprocess.
No global defaults, existing devices, signing identities or app source are changed.
Build products are under the external attempt directory; installed plugin files are
read-only inputs. A reserved ephemeral port plus a per-run token prevents an unrelated
listener from being accepted as the runner. A port race produces a setup failure.

`manifest.json`, `proof.py`, `transcript.jsonl`, Xcode/simulator logs, screenshots,
`final-snapshot.json`, runner xcresult and `report.md` remain after cleanup. They are
local artifacts; the plugin never publishes them. Cleanup failure prevents PASS.
A hard kill/power failure can leave an owned simulator; inspect the saved manifest
and current inventory before targeted recovery.
