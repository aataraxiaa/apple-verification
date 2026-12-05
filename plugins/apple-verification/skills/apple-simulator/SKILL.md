---
name: apple-simulator
description: Supply shared iOS simulator build, launch, native UI proof, evidence and cleanup capabilities to a repo-local verification skill. Use when an app's verifier requests Apple Verification infrastructure. App feature maps and scenarios remain in the app repository.
---

# Apple simulator capability

This is infrastructure for a repo-local verifier, not the app's feature map. Read the
calling repo's verify skill and selected feature map first. Keep the app checkout,
plugin installation and evidence directory distinct. Never write app knowledge or
build outputs into this installed skill.

## Resolve and check

Resolve this skill's actual installed directory from the skill metadata/path supplied
by the host. The helper is `scripts/apple_verify.py` relative to this SKILL.md. Do not
hardcode a user's plugin cache path, search for the first matching installed version,
or copy the helper into the app. If this skill is unavailable, report the missing
`apple-verification` plugin rather than substituting a duplicate driver.

Set `BASE` to that absolute helper path and confirm `python3 "$BASE" --api-version`
prints `1`. The repo supplies its checkout root, app config, proof and evidence root:

```sh
python3 "$BASE" --project-root "$APP_ROOT" \
  --config "$APP_CONFIG" --proof "$APP_PROOF" --evidence-dir "$EVIDENCE" --check
python3 "$BASE" --project-root "$APP_ROOT" \
  --config "$APP_CONFIG" --proof "$APP_PROOF" --evidence-dir "$EVIDENCE"
```

Config and proof paths resolve against APP_ROOT. Evidence must be outside both the
app checkout and plugin. Honor the app's artifact convention; when available,
`~/.agents/bin/agent-task-dir` prints its project artifact root (run in APP_ROOT),
and evidence belongs beneath `review-artifacts/`.

Read [the API contract](references/api.md) when preparing an app adapter or proof.

## Launch, doctor, drive, finish

The helper creates a new, exclusively owned simulator, builds the app from the supplied
checkout, checks source stability, installs it, checks the installed binary hash,
starts the generic XCUITest runner, and waits for the repo-defined ready element.
The native runner uses public XCTest APIs. No fixed app identifiers, launch flags, onboarding actions or telemetry are supplied
by this plugin. Existing simulators and their app data are never reset.

The repo's Python proof acts through native UI and asserts observable results. Setup
arguments may establish a fixture, but may not perform the behavior under proof.
A passing action is not an assertion. Missing or ambiguous elements are refused;
observations of a stopped/backgrounded app are refused.

Read the emitted `report.md` and `manifest.json`; inspect screenshots before making
visual claims. PASS requires assertions, no failed checks or caught driver errors,
a foreground app, unchanged source, evidence capture and successful cleanup.
FAIL means an assertion failed; INCONCLUSIVE means setup/driver/evidence/cleanup
could not establish a result. Report unexercised feature-map entry points explicitly.

Cleanup shuts down the runner and deletes only this attempt's simulator. Evidence
survives. If interrupted forcibly, use the manifest's exact simulator UUID and name
to inspect ownership before manual cleanup. Do not delete devices by prefix or name
alone. Ordinary exceptions and Ctrl-C use the helper's finally cleanup.

This first capability supports iOS simulators only. It does not yet include macOS,
physical devices, recording, telemetry, build reuse, or before/after comparison.
