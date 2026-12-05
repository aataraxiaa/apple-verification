// SPDX-License-Identifier: Apache-2.0
import XCTest
import CoreFoundation

struct CommandFailure: Error {
    let code: String
    let message: String
    init(_ code: String, _ message: String) { self.code = code; self.message = message }
}

private struct Selector {
    let id: String?
    let label: String?
    let role: XCUIElement.ElementType
    let index: Int?

    init(_ input: Any?) throws {
        guard let fields = input as? [String: Any], !fields.isEmpty,
              Set(fields.keys).isSubset(of: ["id", "label", "role", "nth"]) else {
            throw CommandFailure("BAD_REQUEST", "sel requires id, label or role; optional nth is zero-based")
        }
        func string(_ key: String) throws -> String? {
            guard let value = fields[key] else { return nil }
            guard let text = value as? String, !text.isEmpty else {
                throw CommandFailure("BAD_REQUEST", "\(key) must be a nonempty string")
            }
            return text
        }
        id = try string("id")
        label = try string("label")
        let roleName = try string("role")
        let roles: [String: XCUIElement.ElementType] = [
            "button": .button, "text": .staticText, "staticText": .staticText,
            "textField": .textField, "secureTextField": .secureTextField, "textView": .textView,
            "switch": .switch, "slider": .slider, "cell": .cell, "link": .link,
            "image": .image, "scrollView": .scrollView, "table": .table,
            "collectionView": .collectionView, "navigationBar": .navigationBar,
            "alert": .alert, "sheet": .sheet, "other": .other
        ]
        if let roleName {
            guard let type = roles[roleName] else { throw CommandFailure("BAD_REQUEST", "Unknown role: \(roleName)") }
            role = type
        } else { role = .any }
        guard id != nil || label != nil || roleName != nil else {
            throw CommandFailure("BAD_REQUEST", "nth alone is not a selector")
        }
        if let raw = fields["nth"] {
            guard let number = raw as? NSNumber, CFGetTypeID(number) != CFBooleanGetTypeID(),
                  number.doubleValue >= 0, number.doubleValue < Double(Int.max),
                  number.doubleValue.rounded() == number.doubleValue else {
                throw CommandFailure("BAD_REQUEST", "nth must be a nonnegative integer")
            }
            index = number.intValue
        } else { index = nil }
    }

    func find(in root: XCUIElement) throws -> XCUIElement? {
        var query = root.descendants(matching: role)
        if let id { query = query.matching(NSPredicate(format: "identifier == %@", id)) }
        if let label { query = query.matching(NSPredicate(format: "label == %@", label)) }
        let count = query.count
        if let index { return index < count ? query.element(boundBy: index) : nil }
        guard count <= 1 else { throw CommandFailure("AMBIGUOUS", "Selector matched \(count) elements; inspect tree before using nth") }
        return count == 1 ? query.element(boundBy: 0) : nil
    }
}

@MainActor
final class NativeSession {
    private let app: XCUIApplication
    private(set) var finished = false

    init(bundleID: String) { app = XCUIApplication(bundleIdentifier: bundleID) }

    func execute(_ request: [String: Any]) -> [String: Any] {
        let op = request["op"] as? String ?? ""
        do {
            var response = try perform(op, request)
            response["ok"] = true
            response["op"] = op
            return response
        } catch let error as CommandFailure {
            return ["ok": false, "op": op, "code": error.code, "message": error.message]
        } catch {
            return ["ok": false, "op": op, "code": "UI_ERROR", "message": String(describing: error)]
        }
    }

    private func foreground() throws {
        guard app.state == .runningForeground else {
            throw CommandFailure("APP_NOT_RUNNING", "App is not foreground (state \(app.state.rawValue))")
        }
    }

    private func required(_ input: Any?) throws -> XCUIElement {
        guard let element = try Selector(input).find(in: app), element.exists else {
            throw CommandFailure("NOT_FOUND", "No element matched the selector")
        }
        return element
    }

    private func actionable(_ input: Any?) throws -> XCUIElement {
        let element = try required(input)
        guard element.isEnabled else { throw CommandFailure("DISABLED", "Element is disabled") }
        guard element.isHittable else { throw CommandFailure("NOT_HITTABLE", "Element is not hittable") }
        return element
    }

    private func snapshot(_ element: XCUIElement) -> [String: Any] {
        let rect = element.frame
        return ["id": element.identifier, "label": element.label,
                "value": element.value.map { String(describing: $0) } ?? "",
                "type": element.elementType.rawValue, "enabled": element.isEnabled,
                "hittable": element.isHittable,
                "frame": [rect.origin.x, rect.origin.y, rect.size.width, rect.size.height]]
    }

    private func perform(_ op: String, _ request: [String: Any]) throws -> [String: Any] {
        switch op {
        case "ping": return ["driver": "apple-proof", "protocol": 1]
        case "shutdown": finished = true; return [:]
        case "state": return ["state": app.state.rawValue]
        case "launch":
            guard let args = request["args"] as? [String], let env = request["env"] as? [String: String] else {
                throw CommandFailure("BAD_REQUEST", "launch requires args array and env object")
            }
            app.launchArguments = args
            app.launchEnvironment = env
            app.launch()
            try foreground()
            return [:]
        case "terminate": app.terminate(); return [:]
        case "tree", "get", "wait", "tap", "type", "key", "swipe", "alert": break
        default: throw CommandFailure("UNKNOWN_OPERATION", "Unsupported operation: \(op)")
        }
        try foreground()
        switch op {
        case "tree":
            let elements = app.descendants(matching: .any).allElementsBoundByIndex
            return ["elements": elements.prefix(500).map(snapshot), "truncated": elements.count > 500,
                    "state": app.state.rawValue]
        case "get": return ["element": snapshot(try required(request["sel"]))]
        case "tap":
            let element = try actionable(request["sel"])
            element.tap()
            try foreground()
            return [:]
        case "type":
            guard let text = request["text"] as? String else { throw CommandFailure("BAD_REQUEST", "type requires text") }
            let element = try actionable(request["sel"])
            guard [.textField, .secureTextField, .textView].contains(element.elementType) else {
                throw CommandFailure("BAD_REQUEST", "type requires an editable text element")
            }
            element.tap()
            element.typeText(text)
            try foreground()
            return [:]
        case "key":
            guard let key = request["key"] as? String,
                  let value = ["return": "\n", "delete": XCUIKeyboardKey.delete.rawValue, "tab": "\t"][key] else {
                throw CommandFailure("BAD_REQUEST", "key must be return, delete or tab")
            }
            guard app.keyboards.count > 0 else { throw CommandFailure("NOT_FOUND", "No software keyboard is visible") }
            app.typeText(value)
            try foreground()
            return [:]
        case "swipe":
            guard let direction = request["direction"] as? String,
                  ["up", "down", "left", "right"].contains(direction) else {
                throw CommandFailure("BAD_REQUEST", "swipe requires direction up, down, left or right")
            }
            let element = try actionable(request["sel"])
            switch direction {
            case "up": element.swipeUp()
            case "down": element.swipeDown()
            case "left": element.swipeLeft()
            default: element.swipeRight()
            }
            try foreground()
            return [:]
        case "alert":
            guard app.alerts.count <= 1 else { throw CommandFailure("AMBIGUOUS", "Multiple app alerts") }
            guard app.alerts.count == 1 else { throw CommandFailure("NOT_FOUND", "No app alert") }
            let alert = app.alerts.element(boundBy: 0)
            return ["element": snapshot(alert), "buttons": alert.buttons.allElementsBoundByIndex.map(snapshot)]
        case "wait": return try wait(request)
        default: throw CommandFailure("UNKNOWN_OPERATION", op)
        }
    }

    private func wait(_ request: [String: Any]) throws -> [String: Any] {
        let selector = try Selector(request["sel"])
        guard let state = request["state"] as? String, ["visible", "hidden"].contains(state) else {
            throw CommandFailure("BAD_REQUEST", "wait state must be visible or hidden")
        }
        let seconds: Double
        if let raw = request["timeout"] {
            guard let number = raw as? NSNumber, CFGetTypeID(number) != CFBooleanGetTypeID(),
                  number.doubleValue.isFinite, (0...30).contains(number.doubleValue) else {
                throw CommandFailure("BAD_REQUEST", "timeout must be between 0 and 30 seconds")
            }
            seconds = number.doubleValue
        } else { seconds = 10 }
        let deadline = ProcessInfo.processInfo.systemUptime + seconds
        repeat {
            try foreground()
            let element = try selector.find(in: app)
            let visible = element.map { $0.exists && $0.isHittable } ?? false
            if visible == (state == "visible") { return [:] }
            if ProcessInfo.processInfo.systemUptime >= deadline { break }
            RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.1))
        } while true
        throw CommandFailure("TIMEOUT", "Element did not become \(state)")
    }
}
