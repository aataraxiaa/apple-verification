# Native macOS proofs

This workflow runs on the execution machine selected by apple-verify: either the
host desktop or a VM guest. It uses native XCTest UI tests. It does not extend the
simulator helper's Python API or require a particular application's test framework.

## App-owned adapter

Read the app's verification skill, feature map and existing UI tests. Resolve:

- Workspace/project, build configuration, UI-test scheme and optional test plan.
- Exact target app product, bundle ID and test identifier(s).
- Launch arguments/environment, fixtures and starting-state requirements.
- Expected native observations and evidence attachments.
- Pre/post actions, signing, dependencies and allowed data cleanup.

Prefer an existing focused proof. If one must be added, follow the app's project
instructions and add a small native XCTest UI test with observable assertions.
Use public XCTest APIs and accessibility identifiers. Keep the product scenario
in the app's adapter; do not vendor a new general-purpose driver into each app.
Inspect existing test helpers before reuse: some use private APIs or globally
alter the desktop. Those are not automatically requirements of this foundation.

## Build identity and launch

Build from the verified source snapshot into a fresh attempt-owned DerivedData
directory. A macOS executable is usually beneath `App.app/Contents/MacOS`, not
at the iOS app-bundle path. Record the actual bundle ID, executable hash, signing
identity/entitlements and source fingerprint. Use the app's required signing;
do not copy the simulator's unconditional `CODE_SIGNING_ALLOWED=NO` setting.

Use the test target's explicit app relationship or an explicit application URL
to bind the proof to that build. A bundle ID alone can resolve to another installed
copy. Establish the launched executable path/identity before crediting its result;
ambiguity is INCONCLUSIVE. Refuse to replace an already running unrelated copy.

Build-for-testing and test-without-building can separate setup from the proof.
Adapt this command shape using the adapter's actual values; these are not literal
ready-to-run identifiers:

```sh
xcodebuild build-for-testing -workspace "$WORKSPACE" -scheme "$SCHEME" \
  -configuration "$CONFIGURATION" -destination 'platform=macOS' \
  -derivedDataPath "$ATTEMPT/DerivedData"

xcodebuild test-without-building -workspace "$WORKSPACE" -scheme "$SCHEME" \
  -configuration "$CONFIGURATION" -destination 'platform=macOS' \
  -derivedDataPath "$ATTEMPT/DerivedData" \
  -parallel-testing-enabled NO -only-testing:"$TEST_IDENTIFIER" \
  -resultBundlePath "$ATTEMPT/proof.xcresult"
```

Preserve command exit status and full logs. Use the selected test plan consistently
in both commands when required. Recheck source stability after execution. Building
tests or listing them is not execution. Verify the selected test actually ran,
was not skipped, and produced the intended assertions.

## Actions and observations

Use `click`, `rightClick`, text entry and modifier-aware `typeKey` for desktop
interaction; do not require a visible software keyboard. Query menus, menu items,
windows, toolbars, checkboxes and sheets as appropriate. Scope repeated controls
to their window instead of choosing the first match. Wait for observable states
with bounded timeouts. Do not use launch fixtures to carry out the tested action.

Attach screenshots and useful native element observations at proof milestones
and failures. Prefer app/window screenshots for app claims. A permission dialog
or other app stealing focus is a meaningful interruption: handle it explicitly
in the proof or report the blocked step, rather than dismissing every system alert.

The result must describe the claim and observed outcome, not only an XCTest exit
code. Retain the xcresult, logs, source/build identity and screenshots. Inspect
screenshots before making visual claims. Report system-integration or hardware
behaviors not exercised by the chosen guest or host.

## Result and cleanup

PASS requires executed assertions for the requested claim, no failed assertions
or unresolved driver errors, matching source/build identity, collected evidence
and successful owned-resource cleanup. An assertion mismatch is FAIL. Missing
tests, setup/signing/session failures, unavailable evidence or uncertain cleanup
are INCONCLUSIVE. Preserve an observed failure even if cleanup also fails.

Stop only the app/test/fixture processes owned by the attempt. For direct runs,
state whether app data persists and what was reset. For VM runs, export evidence
and discard the owned guest as described in the environment reference. No direct
run may claim disposable-machine isolation merely because its build was fresh.

Apple's [XCUIElement reference](https://developer.apple.com/documentation/xcuiautomation/xcuielement)
documents native keyboard, pointer and element-query operations.
