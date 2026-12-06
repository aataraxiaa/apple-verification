# Apple Verification

Shared Apple verification skills for repo-local app verifiers. Load `apple-verify`
to select a local/remote host and direct/VM environment from the task prompt. It
guides native macOS XCTest proofs and delegates iPhone/iPad simulator runs to
`apple-simulator`. No dedicated account is required for direct Mac execution.

The executable simulator harness builds the app, drives a repo-owned Python proof,
preserves evidence and cleans up. It requires macOS, full Xcode, a compatible iOS
simulator runtime, Python 3.10+ and Git. macOS and remote/VM execution currently use
agent-orchestrated workflows, not the Python simulator driver. These new workflows
have not yet been validated end to end by this package.

Feature maps, bundle IDs, schemes, launch arguments and scenarios belong in the app
repository. See `skills/apple-verify/SKILL.md` and `skills/apple-simulator/SKILL.md`.
LICENSE is Apache-2.0.

Install in Claude Code:

```text
/plugin marketplace add aataraxiaa/apple-verification
/plugin install apple-verification@apple-verification
```

Install in Codex:

```sh
codex plugin marketplace add aataraxiaa/apple-verification
codex plugin add apple-verification@apple-verification
```
