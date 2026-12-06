# Execution environments

Select host and environment independently. The same app proof should run directly
on the selected Mac or inside its macOS guest. Keep machine selection out of the
product's proof code.

## Direct

Inspect the selected Mac's OS/architecture, Xcode, graphical session and relevant
running apps. Establish that native UI automation and screenshots work in that
session. SSH connectivity alone does not establish desktop readiness.

Run only one verification owner in a desktop session at a time. Use an atomic
session lock in the host's external artifact area and record its owner/attempt.
An existing lock requires checking its owner; do not terminate another run to
acquire it. This coordinates cooperating verifiers, not human interaction.

Use the existing account if that is the selected workstation. No separate account
is required. Direct macOS actions use that workstation's desktop; VM guest actions
use the guest desktop. A request to use a remote workstation directly is not a
request to use the local Mac's UI.

Inspect scheme pre-actions and app cleanup before running them. A fresh build
directory does not isolate preferences, containers, shared groups, keychain,
permissions or system settings. Launch flags and a changed HOME do not establish
that isolation either. Identify the exact test app and data touched by its adapter.
Preserve unrelated running apps and data. Where existing user data would be deleted,
prepare the exact reset scope and obtain authorization unless already given.
Selection of direct execution alone is not authorization for unrelated data resets.

Cleanup only processes and files owned by this attempt, plus explicitly authorized
app-state changes. Do not use global process-name kills or broad container globs.
Record retained app state rather than claiming the whole Mac was reset.

## Remote host

Discover the host through the current agent application's connected-host/project
tools before asking for SSH details. In Codex desktop, list projects and match the
requested host and repository. A connected remote-control host does not require
separate Tailscale or SSH access from this chat. A saved project establishes a
route, not that the host is awake or that native automation is ready.

When using Codex's remote chat tools, execution belongs to a chat on that host;
local shell tools do not change hosts merely because a remote project exists.
Create a remote verification chat only when the user explicitly requests the new
chat, as required by that tool. Reuse an existing verification chat only with
authorization to message it. Do not repurpose another active task. Follow progress
with the app's wait/read tools and inspect the returned evidence. If chat creation
is needed, explain that specific requirement instead of asking for SSH credentials.

Give the remote run the requested claim, platform, environment, exact source state,
feature map/proof location, plugin version and evidence contract. Files at identical
paths on two Macs are not necessarily identical. Establish availability of the
selected plugin revision and app inputs on the execution host. If the connection
cannot transfer local changes, do not claim that a remote checkout tested them.
Report which remote revision actually ran, or establish a verified transfer before
testing the requested local changes. Chat summaries alone are not runtime evidence.

The host connection method is separate from direct/VM execution. The same remote
verification chat can run directly on its Mac or prepare an owned VM there.
Keep Codex-specific orchestration here; native app proofs must not depend on Codex,
SSH, the Mac mini's name or a particular host path.

For an SSH transport, or when the agent application has no connected-host route:

Resolve an existing connection from task context or permitted local configuration.
If the address/user is missing, ask for it; do not invent a Mac mini hostname or
read credentials to discover one. Use the existing authenticated remote transport
and host identity verification. Do not disable SSH host-key checking.

Use a unique checkout/workspace on the remote host. Transfer the exact intended
source state, including relevant uncommitted changes, pinned dependencies and
submodules. A checkout of the same branch name is not proof of identical source.
Exclude credentials, dotenv files and unrelated local data. Record source hashes
before transfer and after receipt, and refuse a mismatch. Do not overwrite another
working checkout. Resolve the plugin on the execution host and record its version
or source hash; do not patch an installed cache.

Build and run the proof on that host (or its selected guest). Keep native driver
traffic on execution-machine loopback; no public driver listener is needed.
Copy the report, manifest, proof, logs, screenshots and xcresult back to the local
attempt folder, verify the copied files, then clean owned remote resources. A lost
connection is not proof of cleanup: retain the attempt/resource identity for
recovery and report INCONCLUSIVE until the result and cleanup can be established.

## VM on either host

Use the configured VM provider and prepared macOS/Xcode baseline. Prefer existing
working infrastructure; Tart is one possible provider, not a required dependency.
Check installed provider help and compatibility on the selected host before use.
If no provider or baseline is available, report the concrete prerequisite and
prepare setup separately; do not substitute direct execution.

For a disposable attempt:

1. Record the provider, immutable baseline identity, host and unique attempt name.
2. Clone the baseline into a newly owned guest. Never run the baseline itself as
   the disposable test machine or delete a pre-existing guest.
3. Boot the clone, establish authenticated guest access and a usable graphical
   session, and check Xcode, app signing requirements and UI automation inside it.
4. Transfer source and proof with the same identity checks as a remote host.
   Build/run inside the guest, using guest-local fixture services and loopback.
5. Copy evidence out and verify it before stopping/deleting the exact owned clone.
   Record confirmed cleanup; on interruption retain enough identity to recover.

A baseline can include approved automation permissions. Report that initial state;
it is not a first-permission-prompt test. For onboarding or permission proofs,
choose a baseline with the relevant state unset. Avoid writable host-directory
sharing that would let app resets or test writes escape into unrelated host data.

Do not auto-create accounts, change host login/security settings or install large
VM images merely because the user requested a proof. Reuse task authorization
where setup was explicitly included. Missing setup should name the actual blocker,
not lead to a generic approval checklist.

Provider references (check current installed behavior):

- [Tart quick start](https://tart.run/quick-start/) describes cloning, guest access
  and macOS/Xcode images for Apple silicon hosts.
- [Tart headless-host FAQ](https://tart.run/faq/) describes host keychain/session
  prerequisites; a headless VM still needs host preparation.
- [Apple command-line testing](https://developer.apple.com/library/archive/documentation/DeveloperTools/Conceptual/testing_with_xcode/chapters/08-automation.html)
  explains the graphical-session requirement for remote UI work.
