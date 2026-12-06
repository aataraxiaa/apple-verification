# Apple Verification

Apple Verification supplies app-agnostic skills for native Apple UI verification.
Each app owns its feature maps, build configuration, fixtures and proofs.

**apple-verify** selects the host and execution environment from the task prompt:
local or remote Mac, directly on that Mac or inside a VM. For example:

- “Verify the Mac app directly on the Mac mini.”
- “Verify locally in a VM so I can keep using my MacBook.”
- “Verify directly on this MacBook; you can use its desktop.”
- “Verify the iPad layout in a local simulator.”

Remote execution does not imply a VM, and direct execution does not require a
separate account. The selected environment is recorded with each attempt.

The executable **apple-simulator** capability, helper API **1**, builds and drives
iOS simulator apps with a Python harness and native XCTest runner. **apple-verify**
uses that capability for iPhone/iPad and guides native macOS XCTest proofs for Mac
apps. Remote/VM preparation and macOS execution are agent-orchestrated workflows;
there is no shared macOS Python driver or remote/VM CLI yet.
The project is Apache-2.0 licensed. AStack can select an app's local verify skill,
but is not required by the harness.

## Understand the project

**[Start here: the pieces in plain English](docs/README.md)**

| Question | Guide |
| --- | --- |
| What lives in the plugin versus my app? | [Who owns what?](docs/architecture.md) |
| What happens when I run a proof? | [Follow one verification run](docs/verification-run.md) |
| Which files should I read or change? | [Repository map](docs/repository-map.md) |
| What are the exact fields and commands? | [API reference](plugins/apple-verification/skills/apple-simulator/references/api.md) |

The guides include editable Mermaid diagrams for architecture and execution flow.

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
/plugin marketplace add /absolute/path/to/apple-verification
/plugin install apple-verification@apple-verification
```

For temporary Claude Code development loading:

```sh
claude --plugin-dir /absolute/path/to/apple-verification/plugins/apple-verification
```


## Use from an app repository

For host/environment selection, start with the shared
[apple-verify skill](plugins/apple-verification/skills/apple-verify/SKILL.md).
The app's local verifier supplies product knowledge; execution choices come from
the task. macOS adapters supply focused native XCTest proofs and build settings.
Existing iOS adapters can continue calling apple-simulator directly:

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

Version 0.2.0 passed Pica's Settings round trip and the Counter increment/refusal
proofs on an iPhone 17 Pro simulator with iOS 27.2 and Xcode 27.2. The deliberate
Counter failure reported Count: 1 versus expected Count: 99. The expanded native
command proof passed 27 checks, including authentication, selectors, text, alerts
and scrolling. All owned simulators were deleted. The harness has 17 passing unit
tests; HTTP framing checks cover fragmented input and malformed requests.

To run the framing checks, set EVIDENCE to an external artifact directory:

```sh
swiftc plugins/apple-verification/skills/apple-simulator/runner/Sources/Tests/HTTPRequestBuffer.swift \
  tests/HTTPFramingTests.swift -o "$EVIDENCE/http-framing-tests"
"$EVIDENCE/http-framing-tests"
```

Run all four Counter proofs from an independent checkout of the example. The wrong
expectation must return FAIL with the observed value; the other proofs must PASS.
A syntax check or compilation alone does not establish native UI behavior.

## Current scope

Fresh simulator and fresh build per attempt; explicit app build parameters; source
and installed-binary hashes; authenticated generic XCUITest driver; Python proofs;
sticky assertions; screenshots and action transcripts; external evidence; cleanup
on normal completion, exceptions and Ctrl-C. Existing simulators are untouched.

The apple-verify skill additionally describes direct/VM execution on local/remote
Macs and native macOS XCTest proofs. These workflows have not yet been exercised
end to end by this package. iPad device selection uses the iOS capability, but the
recorded native validation above is iPhone-only.

Not yet included in the executable harness: macOS, remote/VM lifecycle, physical
devices, build reuse, video, telemetry, before/after comparison, an automatic repo
adapter generator, or exhaustive driver contract coverage. These are experimental
sources, not a claim of runtime certification.
