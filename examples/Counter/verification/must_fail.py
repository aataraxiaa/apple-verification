"""The driver refuses disabled/missing targets and observations of a stopped app."""
def run(ios):
    ios.expect_refusal({"op": "tap", "sel": {"id": "counter.disabled"}}, "DISABLED")
    ios.expect_refusal({"op": "tap", "sel": {"id": "does.not.exist"}}, "NOT_FOUND")
    ios.expect_label({"id": "counter.value"}, "Count: 0")
    ios.command({"op": "terminate"})
    ios.expect_refusal({"op": "wait", "sel": {"id": "counter.value"}, "state": "hidden"}, "APP_NOT_RUNNING")
    ios.command({"op": "launch", "args": [], "env": {}})
    ios.expect_label({"id": "counter.value"}, "Count: 0")
