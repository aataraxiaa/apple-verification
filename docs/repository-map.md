# Find your way around the repository

[Start here](README.md) · [Who owns what?](architecture.md) · [Follow a run](verification-run.md)

The repository packages the plugin, provides a sample consumer, and tests the shared
machinery. Your app's own feature map and proofs normally live in its repository.

```text
apple-verification/
├── .agents/plugins/marketplace.json       Codex marketplace entry
├── .claude-plugin/marketplace.json        Claude Code marketplace entry
├── docs/                                 These explanations and diagrams
├── plugins/apple-verification/           The installable package
│   ├── .codex-plugin/plugin.json          Codex package metadata
│   ├── .claude-plugin/plugin.json         Claude Code package metadata
│   ├── skills/apple-verify/
│   │   ├── SKILL.md                      Host/environment selection and orchestration
│   │   └── references/                   Direct/remote/VM and native macOS workflows
│   └── skills/apple-simulator/
│       ├── SKILL.md                      Agent-facing usage instructions
│       ├── references/api.md             Configuration and command contract
│       ├── scripts/apple_verify.py       Python harness and proof interface
│       └── runner/
│           ├── project.yml               XcodeGen project definition
│           ├── AppleProofRunner.xcodeproj/ Generated project, checked in
│           └── Sources/
│               ├── Host/ProofHost.swift
│               └── Tests/
│                   ├── HTTPRequestBuffer.swift
│                   ├── CommandServer.swift
│                   ├── NativeProofTests.swift
│                   └── NativeSession.swift
├── examples/Counter/                     Sample native app and local adapter
└── tests/                                Harness and HTTP framing checks
```

## A reading path through the implementation

| Read | What it answers |
| --- | --- |
| [Counter's local skill](../examples/Counter/.agents/skills/verify-counter/SKILL.md) | How does an app ask to use the plugin? |
| [Counter's feature map](../examples/Counter/verification/features/README.md) | What behavior is the app trying to prove? |
| [Counter's config](../examples/Counter/verification/app.json) | Which build, simulator and ready element are used? |
| [Increment proof](../examples/Counter/verification/increment.py) | What does a test author write? |
| [Shared skill](../plugins/apple-verification/skills/apple-simulator/SKILL.md) | How does the agent invoke and inspect a run? |
| [Python harness](../plugins/apple-verification/skills/apple-simulator/scripts/apple_verify.py) | How are setup, assertions, evidence and cleanup coordinated? Start at `main`, then `Run.prove` and `Run.prepare`. |
| [Native session](../plugins/apple-verification/skills/apple-simulator/runner/Sources/Tests/NativeSession.swift) | How are selectors resolved and UI commands performed or refused? |
| [Native test entry point](../plugins/apple-verification/skills/apple-simulator/runner/Sources/Tests/NativeProofTests.swift) | How does the runner start and dispatch XCTest work on the main thread? |
| [Command server](../plugins/apple-verification/skills/apple-simulator/runner/Sources/Tests/CommandServer.swift) | How are requests authenticated, serialized and answered? |
| [HTTP framing](../plugins/apple-verification/skills/apple-simulator/runner/Sources/Tests/HTTPRequestBuffer.swift) | How are fragmented or malformed HTTP requests handled? |

## Packaging is separate from execution

The two marketplace files tell the host where to find the installable package. The
package manifests declare its name, version and skills. They do not execute the
app's tests.

The [XcodeGen specification](../plugins/apple-verification/skills/apple-simulator/runner/project.yml)
owns the runner's project structure. The generated project is checked in so people
running the plugin do not need XcodeGen; regenerating the project does require it.

## What the tests establish

| Test | Scope |
| --- | --- |
| [Python harness tests](../tests/test_harness.py) | Mostly mocked lifecycle checks: sticky assertions, source changes, cleanup ownership, runtime selection and failure classification. These do not drive a simulator. |
| [HTTP framing tests](../tests/HTTPFramingTests.swift) | Real parser checks for split requests, UTF-8 bytes and malformed framing. These do not test app UI. |
| [Counter increment](../examples/Counter/verification/increment.py) | Real native taps and visible count assertions |
| [Counter refusals](../examples/Counter/verification/must_fail.py) | Disabled/missing target refusals and stopped-app observation refusal |
| [Wrong expectation](../examples/Counter/verification/wrong_expectation.py) | A deliberately false assertion must be reported as FAIL |
| [Native command contract](../examples/Counter/verification/native_contract.py) | Live selectors, authentication, request fragmentation, concurrent-command refusal, text entry, deletion, alerts and scrolling |

Use the [README test commands](../README.md#verify-this-package) to run the package
checks. Copy Counter to an independent Git checkout outside this repository before
running its native proofs, and keep evidence external to both checkouts. This
preserves the same consumer/plugin separation used by a real app.

## A sensible next extension

To check another flow in an existing app, add its feature-map entry and proof there.
If the proof needs a reusable operation that the plugin does not offer, extend the
shared runner and its command contract, then exercise that operation with a native
fixture. Keep the product scenario in the app and the general operation in the plugin.
