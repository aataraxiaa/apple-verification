---
name: apple-verify
description: Run app-agnostic Apple UI verification using an app's local proofs, with host and execution environment selected from the task prompt. Use for iPhone or iPad simulator verification and native macOS XCTest verification directly on a Mac or inside a VM, locally or remotely.
---

# Apple verification

Read the app's local verification instructions and selected feature map. The app
owns scenarios, locators, fixtures, build settings and proofs. This skill owns
execution selection, environment preparation and evidence handling. Do not copy
product-specific assumptions into this plugin.

## Select where this attempt runs

Resolve these independent choices from the task and established session context:

| Choice | Values |
| --- | --- |
| Platform | `ios` (including iPadOS) or `macos` |
| Host | `local` or a concrete remote Mac connection |
| Environment | `direct` or `vm` |
| Device, for iOS | The requested iPhone or iPad simulator type and runtime |

Examples:

- “Verify the Mac app here in a VM; I'm using this MacBook”: macOS, local, VM.
- “Verify directly on the Mac mini”: macOS, the specified remote mini, direct.
- “Verify on this MacBook; you can use its desktop”: macOS, local, direct.
- “Verify in a VM on the mini”: macOS, remote mini, VM.
- “Verify the iPad layout locally”: iOS, local, direct host, iPad simulator.

`direct` means run on the chosen host OS. For iOS the app still runs in a newly
created simulator; this choice does not request a physical iPhone or iPad.
`vm` means run inside a macOS guest on that host. Remote and VM are not synonyms.

Honor explicit task choices over adapter defaults. Reuse an established choice
within the same task. With no selection, existing iOS callers retain local
simulator execution. For macOS, ask for the missing host/environment choice before
touching a desktop; continue source inspection and proof preparation meanwhile.
An instruction to keep using the local desktop rules out local direct macOS UI
execution. Do not silently fall back from a VM or remote host to the local desktop.

Announce the resolved platform, host and environment once. If already specified,
do not ask the user to approve the selection again. A direct run does not require
a separate account or a dedicated machine. Hostnames, credentials, VM images and
machine preferences belong in local configuration/session context, not this skill.

## Prepare and run

Use the app's artifact convention. When available, run
`~/.agents/bin/agent-task-dir` in the app checkout and store attempts beneath its
`review-artifacts/`. Keep outputs outside both the app and installed plugin.

Read [execution environments](references/environments.md) for remote or VM runs,
and for the direct-desktop preflight. Record the resolved selection, actual host
and OS, Xcode version, source identity, proof and owned resources in the attempt's
`manifest.json`. Check the actual execution machine before launching the app.

For **iPhone/iPad**, load the sibling [apple-simulator skill](../apple-simulator/SKILL.md)
on the execution machine. Its API 1 helper supplies the simulator lifecycle,
Python proofs, screenshots and result classification. Select an iPad device for
iPad claims; an iPhone pass does not establish tablet layout or interaction
coverage. If running inside a VM, establish simulator availability there first.

For **macOS**, read [native macOS proofs](references/macos.md). Use repo-owned
XCTest UI proofs with the selected environment; the API 1 Python simulator helper
is not a macOS runner. If the app has no native proof adapter, prepare a minimal
adapter and proof for the requested flow using its existing project conventions.
Do not treat a successful build as a UI proof or replace native interactions with
fixture code that performs the behavior being tested.

## Finish

Retrieve remote/guest evidence before deleting owned resources. Inspect the test
result and screenshots, then write `report.md` beside the manifest. Record PASS,
FAIL or INCONCLUSIVE, the exact assertions exercised, environment, starting-state
assumptions, cleanup outcome and untested entry points. A failed assertion is FAIL;
setup, driver, evidence or cleanup uncertainty prevents PASS. A run with no executed
assertions is INCONCLUSIVE. A retry is a separate attempt, not an erased failure.

The current package includes an executable iOS simulator harness. macOS and remote/VM
execution are agent-orchestrated workflows using native XCTest and host tooling;
there is not yet a shared macOS Python driver or a single remote/VM CLI command.
