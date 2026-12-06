# Who owns what?

[Start here](README.md) · [Follow a run](verification-run.md) · [Repository map](repository-map.md)

There are three separate places: the app checkout, the installed plugin, and an
external evidence folder. The agent connects them for each verification attempt.

The shared [apple-verify skill](../plugins/apple-verification/skills/apple-verify/SKILL.md)
resolves platform, host and environment from the task before execution. Host
(`local` or a remote Mac) and environment (`direct` or `vm`) are independent. The
same native macOS proof can run in either desktop. The existing simulator harness
remains the executable iOS capability illustrated below; macOS and remote/VM
execution currently use agent-orchestrated workflows rather than this harness.

```mermaid
flowchart TB
    Request["You ask to verify an app flow"] --> Agent["Agent"]
    subgraph App["App repository — for example, Pica"]
        Local["Local verify skill"]
        Map["Feature maps"]
        Config["Build and launch configuration"]
        Proof["Python proofs"]
        Code["App source"]
        Local --> Map
        Local --> Config
        Local --> Proof
    end
    subgraph Plugin["Installed Apple Verification plugin"]
        Skill["Shared apple-simulator skill"]
        Harness["Python harness"]
        Runner["Native XCTest runner"]
        Skill --> Harness
        Harness --> Runner
    end
    Agent --> Local
    Agent --> Skill
    Config --> Harness
    Proof --> Harness
    Code --> Harness
    Harness --> Device["New simulator containing the built app"]
    Runner -->|"Native UI actions and observations"| Device
    Harness --> Evidence["External evidence folder"]
```

The arrow from app source to the harness means the harness builds that checkout.
The agent reads the instructions and chooses the proof; the harness executes it.

## What belongs in the app?

The app owns anything that describes its product or build:

| File or directory | Responsibility |
| --- | --- |
| `.agents/skills/verify-ios/SKILL.md` | Tell the agent which shared capability to load, which app inputs to use, and how to review the result. The skill name can differ by app. |
| `features/` | Describe the app's flows, entry points, expectations and known caveats. |
| `app.json` | Identify the Xcode project, scheme, product, bundle, simulator and launch setup. |
| `proofs/` | Perform app-specific actions and assert app-specific outcomes. |

These paths are a convention, not a hardcoded directory structure. Counter uses
`verification/` for its maps, configuration and proofs; its local skill points there.
The helper accepts explicit paths relative to the app checkout.

Installing the plugin does **not** create these files. An agent or developer writes
and maintains them in the app repository. No shared harness needs to be copied into
the app.

## What belongs in the plugin?

The plugin owns reusable mechanics: simulator creation, builds, app installation,
runner startup, the proof interface, native UI operations, evidence collection and
cleanup. It does not contain Pica's Settings identifiers, fixture arguments or
feature map.

The Swift runner is split into small components:

```mermaid
flowchart TB
    Harness["Python harness"] -->|"HTTP request on loopback"| Server["CommandServer"]
    Server --> Framing["HTTPRequestBuffer parses a complete request"]
    Framing --> Gate["Authentication and one-command admission"]
    Gate --> Test["NativeProofTests dispatches on the main thread"]
    Test --> Session["NativeSession owns the target application"]
    Session --> XCTest["Public XCTest APIs"]
    XCTest --> App["Native app UI"]
    Session -->|"Observation or refusal"| Test
    Test --> Server
    Server -->|"JSON response"| Harness
```

`CommandServer` owns connections and rejects bad authentication or concurrent
commands. `NativeSession` owns the target `XCUIApplication`, validates selectors,
and performs native actions. `NativeProofTests` connects those pieces and turns
unexpected XCTest issues into command errors. `ProofHost` is the minimal app that
hosts the UI test bundle; it is separate from the app being verified.

The transport is local to the Mac and simulator environment. There is no hosted
verification service in this architecture.

## Source checkout versus installed copy

The Git checkout is where you edit the plugin. Codex and Claude Code use an
**installed copy** supplied by their plugin installer. Editing this repository alone
does not update that copy; use the native installer to deliver the changes. Never
patch an installed cache by hand.

The app's verify skill resolves the helper relative to the installed skill location.
It should not hardcode a machine-specific cache path or version directory. Plugin
version `0.2.0` and helper API `1` describe different things: the package release and
the interface the app adapter expects.

## Where should a change go?

| You want to… | Change… |
| --- | --- |
| Verify a new Pica flow | Pica's feature map and proof |
| Use a different launch fixture or scheme | The app's configuration |
| Fix how every app creates a simulator | The shared Python harness |
| Add a reusable native UI operation | The Swift runner, API docs and relevant contract checks |
| Understand a failed attempt | Its external report, transcript and logs |
| Add another Apple platform | A deliberate shared capability extension; it is not supplied by an app feature map |
