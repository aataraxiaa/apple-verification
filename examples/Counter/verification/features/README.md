# Counter feature map

This map belongs to the Counter app repository, not the plugin.

## Increment

On launch, `counter.value` reads `Count: 0`. Tap `counter.increment` (Add one).
The label must then read `Count: 1`. A second tap must produce `Count: 2`.
The worked proof is `../increment.py`; it uses native taps and reads the native label.
The app deliberately starts at zero on every launch; persistence is not claimed.

## Driver refusal fixture

`counter.disabled` is disabled. A tap must return DISABLED and leave the count unchanged.
A missing identifier must be refused, and a hidden assertion after app termination must
be refused as APP_NOT_RUNNING. `../must_fail.py` exercises these driver guarantees.

## Native command contract

`../native_contract.py` checks exact identifiers, invalid selectors, ambiguous
Duplicate buttons, explicit nth, bounded waits, authentication, fragmented requests
and concurrent-command refusal. It types into `counter.input`, checks `counter.echo`,
uses a delete key, opens/dismisses the app alert, and scrolls to `counter.end`.
The fixture is intentionally larger than the minimal increment example.
