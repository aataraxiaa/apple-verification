"""The native runner enforces its command contract and drives text, alerts and scrolling."""
import concurrent.futures
import json
import socket
import time
import urllib.request


def run(ios):
    ios.expect_refusal({"op": "not-a-command"}, "UNKNOWN_OPERATION")
    for selector in ({}, {"id": "counter.value", "unknown": "x"},
                     {"role": "not-a-role"}, {"nth": 0},
                     {"id": "counter.value", "nth": True},
                     {"id": "counter.value", "nth": -1}):
        ios.expect_refusal({"op": "get", "sel": selector}, "BAD_REQUEST")
    ios.expect_refusal({"op": "get", "sel": {"id": "Add one"}}, "NOT_FOUND")
    ios.expect_refusal({"op": "get", "sel": {"label": "Duplicate", "role": "button"}}, "AMBIGUOUS")
    ios.expect_refusal({"op": "wait", "sel": {"label": "Duplicate", "role": "button"},
                        "state": "hidden", "timeout": 0}, "AMBIGUOUS")
    ios.expect_label({"label": "Duplicate", "role": "button", "nth": 1}, "Duplicate")
    ios.expect_refusal({"op": "wait", "sel": {"id": "missing"}, "state": "visible", "timeout": 0}, "TIMEOUT")
    ios.expect_refusal({"op": "wait", "sel": {"id": "missing"}, "state": "maybe"}, "BAD_REQUEST")
    ios.expect_refusal({"op": "wait", "sel": {"id": "missing"}, "state": "hidden", "timeout": True}, "BAD_REQUEST")
    ios.expect_refusal({"op": "type", "sel": {"id": "counter.increment"}, "text": "x"}, "BAD_REQUEST")
    ios.expect_refusal({"op": "swipe", "sel": {"id": "counter.scroll"}, "direction": "diagonal"}, "BAD_REQUEST")
    ios.expect_refusal({"op": "key", "key": "invented"}, "BAD_REQUEST")
    ios.expect_refusal({"op": "alert"}, "NOT_FOUND")

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    request = urllib.request.Request(f"http://127.0.0.1:{ios.port}/",
        data=json.dumps({"op": "ping", "token": "invalid"}).encode(), method="POST")
    with opener.open(request, timeout=5) as response:
        refused = json.load(response)
    ios.check("Wrong authentication token refused", refused.get("code") == "UNAUTHORIZED", refused)

    payload = json.dumps({"op": "ping", "token": ios.token}).encode()
    header = f"POST / HTTP/1.1\r\nHost: localhost\r\nContent-Length: {len(payload)}\r\n\r\n".encode()
    with socket.create_connection(("127.0.0.1", ios.port), timeout=5) as connection:
        for chunk in (header[:8], header[8:], payload[:3], payload[3:]):
            connection.sendall(chunk)
        received = b""
        while part := connection.recv(4096):
            received += part
    result = json.loads(received.split(b"\r\n\r\n", 1)[1])
    ios.check("Fragmented authenticated request succeeds", result.get("ok") is True, result)

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        waiting = pool.submit(ios.rpc, {"op": "wait", "sel": {"id": "missing"},
                                      "state": "visible", "timeout": 2})
        # Observe BUSY rather than assuming thread scheduling established admission.
        deadline = time.monotonic() + 1.5
        busy = None
        while time.monotonic() < deadline:
            busy = ios.rpc({"op": "ping"})
            if busy.get("code") == "BUSY": break
            time.sleep(0.05)
        ios.check("Concurrent command refused", busy.get("code") == "BUSY", busy)
        timeout = waiting.result(timeout=10)
        ios.check("Admitted wait finishes with timeout", timeout.get("code") == "TIMEOUT", timeout)

    ios.command({"op": "type", "sel": {"id": "counter.input"}, "text": "hello"})
    ios.expect_label({"id": "counter.echo"}, "Typed: hello")
    ios.command({"op": "key", "key": "delete"})
    ios.expect_label({"id": "counter.echo"}, "Typed: hell")
    ios.tap({"id": "counter.alert"})
    alert = ios.command({"op": "alert"})
    ios.check("App alert has Close button", any(b["label"] == "Close" for b in alert["buttons"]), alert)
    ios.tap({"label": "Close", "role": "button"})
    ios.expect_refusal({"op": "alert"}, "NOT_FOUND")
    # Relaunch restores the fixture and dismisses its keyboard before scrolling.
    ios.command({"op": "terminate"})
    ios.command({"op": "launch", "args": [], "env": {}})
    for _ in range(5):
        ios.command({"op": "swipe", "sel": {"id": "counter.scroll"}, "direction": "up"})
        result = ios.command({"op": "get", "sel": {"id": "counter.end"}})
        if result["element"]["hittable"]: break
    ios.check("Native swipes reveal end of list", result["element"]["hittable"], result)
    ios.shot("contract-end")
