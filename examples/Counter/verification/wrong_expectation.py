"""Negative control: one tap must not be reported as a count of 99."""
def run(ios):
    ios.tap({"id": "counter.increment"})
    ios.expect_label({"id": "counter.value"}, "Count: 99", timeout=1)
