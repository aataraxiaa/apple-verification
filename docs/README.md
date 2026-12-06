# Start here

Apple Verification supplies shared skills for native Apple UI verification.
The `apple-verify` entry point selects a local or remote Mac and direct or VM
execution from the task prompt. Its executable iOS capability builds the app,
performs native UI actions in a simulator, checks results and saves evidence.
macOS uses an agent-orchestrated native XCTest workflow.

Each app supplies the knowledge of **what to check**. This repository supplies the
machinery for **running those checks**.

## The pieces, in plain English

| Piece | What it means | Example |
| --- | --- | --- |
| Plugin | The package installed into Codex or Claude Code | `apple-verification` |
| Shared skill | Select execution, then run the appropriate capability | `apple-verify`, `apple-simulator` |
| App's verify skill | Instructions inside an app repository that connect its checks to the plugin | Pica's `verify-ios` |
| Feature map | A written description of a flow, how to reach it, and what should happen | Home → Settings → Done → Home |
| Configuration | The project's build and launch details | Scheme, bundle ID, simulator, ready element |
| Proof | An app-owned Python simulator proof or native macOS XCTest | Activate Add one; require Count: 1 |
| Harness | The Python program that manages a complete attempt | `apple_verify.py` |
| Native runner | The Swift XCTest program that finds and operates native UI elements | `NativeSession` and its test host |
| Evidence | Files left behind so a person can inspect the result | Report, screenshots, action transcript, logs |

A skill is an instruction file read by the agent. A proof is executable code run by
the harness. A feature map describes behavior; it does not execute the test.

## What you ask for

In an app repository with an adapter, a request can be as simple as:

> Use verify-ios to verify the Settings flow.

The agent reads that app's verify skill and feature map, resolves the installed
plugin, runs the relevant proof, and inspects the report and screenshots. The plugin
itself does not choose product requirements or generate a complete test suite.

If the app has no adapter yet, ask the agent to create its local verify skill,
configuration, feature map and first proof using the installed plugin. Start with
one small flow. Add more proofs as features grow.

## Where Pica fits

Pica is a consumer of this plugin. Its `verify-ios` adapter and Settings proof live
in Pica's repository. They are not shipped inside this package. The Settings proof
was exercised against version 0.2.0; this is one checked flow, not coverage of all
of Pica.

[Counter](../examples/Counter/) is the small sample app included here so the plugin
can also be understood and tested without access to Pica.

## Read next

1. [Who owns what?](architecture.md) — the app, the installed plugin and the evidence folder.
2. [Follow one verification run](verification-run.md) — setup, native actions, assertions and cleanup.
3. [Find your way around the repository](repository-map.md) — which files to read or change.
4. [API reference](../plugins/apple-verification/skills/apple-simulator/references/api.md) — exact configuration fields and commands.

The diagrams are Mermaid source embedded in Markdown, so they can be edited with
the explanation and rendered by GitHub.

## Current boundaries

The executable harness supports iOS simulators. The apple-verify skill also guides
macOS proofs and local/remote, direct/VM execution; those workflows are not yet
validated end to end by this package. An iPhone proof does not establish iPad
coverage. Physical devices are not supported. Remote/VM attempts retrieve evidence
to the initiating machine; evidence is not published. AStack can select the app's
local verify skill, but the harness has no AStack runtime dependency.
