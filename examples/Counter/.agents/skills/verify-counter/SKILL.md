---
name: verify-counter
description: Verify the Counter sample app's increment behavior through the installed Apple Verification plugin on an isolated iOS simulator.
---

# Verify Counter

Read `verification/features/README.md` in this app checkout. Load the installed
`apple-simulator` skill from the `apple-verification` plugin. Resolve its helper from
that skill's installed path, and require API version 1. The plugin owns infrastructure;
this repo owns the feature map, app configuration, and proof.

Use this checkout as APP_ROOT, `verification/app.json` as APP_CONFIG, and
`verification/increment.py` as APP_PROOF. Run the plugin's documented check and prove
commands with an external evidence directory. Then run `verification/must_fail.py`:
it must PASS because each invalid operation is refused. `verification/wrong_expectation.py`
must FAIL with Count: 1 observed versus Count: 99 expected, not a setup error.

Inspect reports and screenshots. Report increment behavior only if the real proof
passes. Input validation, installation, or a successful build alone are not UI proof.

For native runner changes, also run `verification/native_contract.py` from a fresh
independent copy of this example. It exercises transport refusals, selectors, text,
keyboard, alert and scroll operations against the native app.
