"""Tapping Add one twice changes the visible count from zero to one to two."""
def run(ios):
    ios.expect_label({"id": "counter.value"}, "Count: 0")
    ios.shot("before")
    ios.tap({"id": "counter.increment"})
    ios.expect_label({"id": "counter.value"}, "Count: 1")
    ios.tap({"id": "counter.increment"})
    ios.expect_label({"id": "counter.value"}, "Count: 2")
    ios.shot("after")
