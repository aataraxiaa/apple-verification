# Attribution

The XCUITest runner in `plugins/apple-verification/skills/apple-simulator/runner/Sources`
is adapted from the Apache-2.0-licensed DuckDuckGo apple-browsers verification runner,
reference checkout revision `041ac546a0`, `.agents/skills/verify-ios/runner/Sources`.
Original copyright and license headers are retained. Changes require an explicit app
bundle identifier, use independent runner bundle identifiers, and make animation-idle
swizzling opt-in. The surrounding Python harness is a new implementation following
that verifier's proof/driver/evidence separation. No DuckDuckGo feature maps, app setup,
telemetry integrations, signing configuration, or product source are included.
