# Follow one verification run

[Start here](README.md) · [Who owns what?](architecture.md) · [Repository map](repository-map.md)

Consider the Counter flow: launch at zero, tap Add one twice, and require the
visible count to become one and then two. This page follows that flow through the
system. The [complete proof](../examples/Counter/verification/increment.py) is only
a few lines long.

## 1. The agent selects the app inputs

The agent reads the local verify skill, selects the feature map and proof, and
resolves `scripts/apple_verify.py` from the installed shared skill. It supplies four
things: the app checkout, configuration file, proof file and external evidence root.

The helper's `--check` mode validates the configuration and proof syntax. It does
not import the proof, build the app, launch a simulator or establish a runtime pass.
The agent then runs the actual verification command, documented in the
[shared skill](../plugins/apple-verification/skills/apple-simulator/SKILL.md#resolve-and-check).

## 2. The harness prepares a fresh attempt

```mermaid
flowchart TD
    Inputs["Validate inputs"] --> Folder["Create an external attempt folder"]
    Folder --> Source["Record revision and source fingerprint"]
    Source --> Device["Create and boot a compatible simulator"]
    Device --> Build["Build app and native runner"]
    Build --> Install["Install app and compare executable hashes"]
    Install --> Ready["Authenticate runner, launch app, wait for ready UI"]
    Ready --> Proof["Run the app's proof"]
    Proof --> Outcome["Evaluate assertions and final app state"]
    Outcome --> Evidence["Attempt final UI snapshot and screenshot"]
    Evidence --> Cleanup["Stop runner and delete this attempt's simulator"]
    Cleanup --> Report["Save final manifest and report"]
    Ready -.->|"Setup error"| Cleanup
    Proof -.->|"Assertion or driver error"| Evidence
```

The error arrows are representative, not every possible exception. The harness's
cleanup path also runs after ordinary exceptions and Ctrl-C. A forced kill or power
failure can interrupt cleanup; the manifest records the owned simulator for recovery.

The configured `ready` element is a setup condition. Reaching it does not count as
an assertion that the feature works. Launch arguments may seed a fixture, but the
behavior under test must still happen through the native UI.

## 3. A proof drives native UI and checks the result

This excerpt from Counter's proof performs one increment:

```python
ios.expect_label({"id": "counter.value"}, "Count: 0")
ios.tap({"id": "counter.increment"})
ios.expect_label({"id": "counter.value"}, "Count: 1")
```

`id` is the element's accessibility identifier. A selector can also use an exact
label and role. The runner resolves it afresh for each operation. A missing,
ambiguous, disabled or unhittable target can cause a refusal rather than a guessed tap.

```mermaid
sequenceDiagram
    participant Proof as App proof
    participant Harness as Python harness
    participant Runner as Native XCTest runner
    participant App as Counter app
    Proof->>Harness: tap(counter.increment)
    Harness->>Runner: Authenticated tap request
    Runner->>App: Find unique element and perform native tap
    App-->>Runner: Action completes
    Runner-->>Harness: Action response
    Harness-->>Proof: tap returns
    Proof->>Harness: expect_label(counter.value, Count: 1)
    loop Until expected label or deadline
        Harness->>Runner: Get element attributes
        Runner->>App: Read native UI element
        App-->>Runner: Current label
        Runner-->>Harness: Observed label
    end
    Harness->>Harness: Record passing or failing assertion
    Harness-->>Proof: Return, or raise assertion failure
```

A successful tap says the action completed. The following assertion establishes
whether the observed label is the expected one. The harness records assertions so
catching an assertion exception inside a proof cannot turn it into a pass.

Screenshots are separate evidence: `ios.shot("after")` saves an image. The agent must
inspect it before making a visual claim; the screenshot is not automatically a
visual assertion.

## 4. Read the result and the cleanup status

| Result | Meaning | Example |
| --- | --- | --- |
| PASS | Assertions passed and the run completed its required checks without recorded driver/evidence/cleanup problems | Two taps produced Count: 2 |
| FAIL | An assertion failed | Count: 1 was observed when the proof required Count: 99 |
| INCONCLUSIVE | The run could not establish a passing result because of setup, driver, evidence or cleanup trouble | Build failed or the driver could not find a tap target |

A proof must contain an assertion. Input validation, a successful build, and app
readiness alone do not produce PASS. The final pass checks also require the app to
be foreground and the source fingerprint to match the built inputs.

Read `problems` and `cleanup` in the manifest even when the status is FAIL: an
assertion failure remains a failure if cleanup also reports trouble. Cancellation
has exit code 130; see the [API reference](../plugins/apple-verification/skills/apple-simulator/references/api.md)
for the other exit codes.

The negative controls intentionally test the verifier:

- `must_fail.py` expects invalid actions to be refused, so the **proof should PASS**.
- `wrong_expectation.py` asks for Count: 99 after one tap, so the **proof should FAIL**
  with Count: 1 observed. A setup error would not satisfy this control.

## 5. Inspect what was saved

Each attempt gets its own folder outside both the app checkout and plugin. Build
outputs and evidence stay there after simulator deletion.

| File | What to look for |
| --- | --- |
| `report.md` | Result, assertions, screenshots, problems and cleanup summary |
| `manifest.json` | App revision, config, source and executable hashes, checks, simulator ownership and final status |
| `proof.py` | The copied proof used for this attempt |
| `transcript.jsonl` | Commands, native actions, observations and refusals in order |
| `*.png` | Named screenshots and the final capture when available |
| `final-snapshot.json` | Native UI attributes returned at the end, when the runner is available |
| `app-build.log`, `runner-build.log`, `runner.log` | Build and XCTest diagnostics |
| `runner.xcresult` | Xcode's native test result bundle |

Early setup failures will have fewer files. Start with the report, then follow its
reason into the relevant log or transcript entry.

Source and executable hashes help identify what ran. The source fingerprint covers
Git-visible files, including uncommitted inputs; it excludes dotenv files and does
not cover ignored inputs or every external dependency. The executable comparison
is not a hash of the entire app bundle. Keep dependencies pinned and treat this as
verification evidence, not a guarantee of a hermetic build.
