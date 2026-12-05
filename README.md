# Apple Verification

An experimental Apple verification base for personal app projects. AStack selects the
app's repo-local verify skill; that skill loads this plugin for shared simulator,
build, native UI driving, evidence, and cleanup. The app keeps its feature maps,
launch configuration, selectors and proofs. There is no AStack runtime dependency.

The initial capability is **apple-simulator**, API 1, for iOS simulators. It follows
the Apple browsers verifier's Python-proof → harness → XCUITest-runner structure.
The generic Swift runner is adapted under Apache-2.0; see [NOTICE](NOTICE.md).
DuckDuckGo app behavior, telemetry and signing assumptions are not included.

## Install

With a Codex CLI supporting plugins:

```sh
codex plugin marketplace add aataraxiaa/apple-verification
codex plugin add apple-verification@apple-verification
```

For Claude Code:

```text
/plugin marketplace add aataraxiaa/apple-verification
/plugin install apple-verification@apple-verification
```

Start a fresh session to discover the skill. Installation does not create repo-local
skills or alter app settings automatically.

## Develop locally

From this repository root:

```sh
codex plugin marketplace add "$PWD"
codex plugin add apple-verification@apple-verification
```

For Claude Code, use:

```text
/plugin marketplace add /absolute/path/to/verify-apple-base
/plugin install apple-verification@apple-verification
```

For temporary Claude Code development loading:

```sh
claude --plugin-dir /absolute/path/to/verify-apple-base/plugins/apple-verification
```


## Use from an app repository

Create a local verify skill that names `apple-simulator` from `apple-verification`,
requires helper API 1, and supplies the app root, repo-owned config, proof, and an
external evidence directory. Resolve the helper from the installed skill location.
Do not hardcode a cache version or vendor shared helpers into the app.

The [Counter example](examples/Counter/.agents/skills/verify-counter/SKILL.md) shows
this composition. Its app configuration and feature map are under `verification/`.
Treat `examples/Counter` as an independent Git app checkout when running it; copy
it outside this repository, initialize Git and commit its initial source first.
The generated Xcode project is included; XcodeGen is only needed to regenerate it.

```text
personal-app/
  .agents/skills/verify-ios/SKILL.md
  .agents/skills/verify-ios/features/
  .agents/skills/verify-ios/app.json
  .agents/skills/verify-ios/proofs/

installed apple-verification plugin/
  skills/apple-simulator/SKILL.md
  skills/apple-simulator/scripts/apple_verify.py
  skills/apple-simulator/runner/
```

AStack can continue choosing the repo-local verifier; the plugin is its capability,
not a competing product-specific verifier. Claude projects can put their local skill
under `.claude/skills/`; the app-relative config and proof paths are supplied explicitly.

Read the [shared skill](plugins/apple-verification/skills/apple-simulator/SKILL.md)
and [API contract](plugins/apple-verification/skills/apple-simulator/references/api.md).

## Verify this package

```sh
python3 -m unittest discover -s tests -v
claude plugin validate plugins/apple-verification
```

The runtime acceptance sequence is: real increment proof PASS; driver-refusal proof
PASS; deliberately wrong expectation FAIL with the observed value; evidence remains
and each owned simulator is deleted. Pica supplies a second, repo-owned Settings
round-trip proof in its own repository. On 5 December 2026, the installed plugin
passed the Counter increment and refusal proofs and Pica's Settings round trip on
an iPhone 17 Pro simulator with iOS 27.2 and Xcode 27.2. The deliberate Counter
failure reported Count: 1 versus expected Count: 99. Owned simulators were deleted;
16 harness unit tests passed. A syntax check or compilation alone does not prove
this acceptance sequence.

## Current scope

Fresh simulator and fresh build per attempt; explicit app build parameters; source
and installed-binary hashes; authenticated generic XCUITest driver; Python proofs;
sticky assertions; screenshots and action transcripts; external evidence; cleanup
on normal completion, exceptions and Ctrl-C. Existing simulators are untouched.

Not yet included: macOS, physical devices, build reuse, video, telemetry, before/after
comparison, an automatic repo adapter generator, or full upstream driver trust-suite
coverage. These are experimental sources, not a claim of runtime certification.
