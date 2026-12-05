# Apple Verification

Shared iOS simulator verification infrastructure for repo-local app skills. Load
`apple-simulator` to build an app, create an isolated simulator, drive native UI with
a repo-owned Python proof, preserve evidence and clean up. Feature maps, bundle IDs,
schemes, launch arguments and scenarios belong in the app repository. Requires macOS,
full Xcode, an installed iOS simulator runtime, Python 3.10+ and Git. This is an
experimental first capability; macOS, physical devices and video are not included.

See `skills/apple-simulator/SKILL.md` and its API reference. The runner's upstream
attribution and modifications are recorded in NOTICE.md; LICENSE is Apache-2.0.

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
