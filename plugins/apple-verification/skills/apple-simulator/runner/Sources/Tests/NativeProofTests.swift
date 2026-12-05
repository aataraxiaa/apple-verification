// SPDX-License-Identifier: Apache-2.0
import XCTest

final class NativeProofTests: XCTestCase {
    private var issueCount = 0

    override func record(_ issue: XCTIssue) {
        issueCount += 1
        super.record(issue)
    }

    @MainActor
    func testCommands() throws {
        continueAfterFailure = true
        let env = ProcessInfo.processInfo.environment
        guard let bundle = env["APPLE_PROOF_BUNDLE"], !bundle.isEmpty,
              let token = env["APPLE_PROOF_TOKEN"], !token.isEmpty,
              let rawPort = env["APPLE_PROOF_PORT"], let port = UInt16(rawPort), port > 0 else {
            throw CommandFailure("CONFIGURATION", "Missing runner environment")
        }
        let session = NativeSession(bundleID: bundle)
        var listenerError: Error?
        let server = try CommandServer(port: port, token: token) { request, completion in
            DispatchQueue.main.async {
                let before = self.issueCount
                let result = session.execute(request)
                completion(self.issueCount == before ? result : [
                    "ok": false, "code": "UI_ERROR", "message": "XCTest recorded an issue; inspect runner log"
                ])
            }
        }
        server.start { error in DispatchQueue.main.async { listenerError = error } }
        defer { server.stop() }
        while !session.finished && listenerError == nil {
            RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.05))
        }
        if let listenerError { throw listenerError }
        // Allow the authenticated shutdown response to finish before ending XCTest.
        RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.2))
    }
}
