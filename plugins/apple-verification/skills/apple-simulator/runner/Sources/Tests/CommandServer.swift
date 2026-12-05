// SPDX-License-Identifier: Apache-2.0
import Foundation
import Network

final class CommandServer {
    typealias Handler = ([String: Any], @escaping ([String: Any]) -> Void) -> Void
    private let queue = DispatchQueue(label: "org.appleverification.commands")
    private let listener: NWListener
    private let token: String
    private let handler: Handler
    private var clients: [UUID: NWConnection] = [:]
    private var busy = false
    private var active: NWConnection?

    init(port: UInt16, token: String, handler: @escaping Handler) throws {
        self.token = token
        self.handler = handler
        let options = NWParameters.tcp
        options.requiredLocalEndpoint = .hostPort(host: "127.0.0.1", port: NWEndpoint.Port(rawValue: port)!)
        listener = try NWListener(using: options)
    }

    func start(failed: @escaping (Error) -> Void) {
        listener.stateUpdateHandler = { state in
            if case .failed(let error) = state { failed(error) }
        }
        listener.newConnectionHandler = { [weak self] connection in self?.accept(connection) }
        listener.start(queue: queue)
    }

    func stop() {
        queue.async {
            self.listener.cancel()
            self.active?.cancel()
            self.clients.values.forEach { $0.cancel() }
            self.clients.removeAll()
        }
    }

    private func accept(_ connection: NWConnection) {
        guard clients.count < 8 else { connection.cancel(); return }
        let id = UUID()
        clients[id] = connection
        connection.start(queue: queue)
        queue.asyncAfter(deadline: .now() + 10) { [weak self] in
            // An admitted request is removed from this deadline by receive().
            if let pending = self?.clients.removeValue(forKey: id) { pending.cancel() }
        }
        receive(connection, id: id, buffer: HTTPRequestBuffer())
    }

    private func receive(_ connection: NWConnection, id: UUID, buffer: HTTPRequestBuffer) {
        connection.receive(minimumIncompleteLength: 1, maximumLength: 16_384) { [weak self] data, _, ended, error in
            guard let self, self.clients[id] != nil else { return }
            var buffer = buffer
            do {
                if let body = try buffer.append(data ?? Data()) {
                    self.clients.removeValue(forKey: id)
                    self.dispatch(body, to: connection)
                } else if ended || error != nil {
                    self.clients.removeValue(forKey: id)
                    connection.cancel()
                } else {
                    self.receive(connection, id: id, buffer: buffer)
                }
            } catch {
                self.clients.removeValue(forKey: id)
                self.reply(["ok": false, "code": "BAD_REQUEST", "message": "Invalid HTTP framing"], to: connection)
            }
        }
    }

    private func dispatch(_ body: Data, to connection: NWConnection) {
        guard let request = (try? JSONSerialization.jsonObject(with: body)) as? [String: Any] else {
            reply(["ok": false, "code": "BAD_REQUEST", "message": "Expected a JSON object"], to: connection)
            return
        }
        guard !token.isEmpty, request["token"] as? String == token else {
            reply(["ok": false, "code": "UNAUTHORIZED"], to: connection)
            return
        }
        guard !busy else { reply(["ok": false, "code": "BUSY"], to: connection); return }
        busy = true
        active = connection
        handler(request) { result in
            self.queue.async {
                self.busy = false
                self.active = nil
                self.reply(result, to: connection)
            }
        }
    }

    private func reply(_ result: [String: Any], to connection: NWConnection) {
        let body = (try? JSONSerialization.data(withJSONObject: result, options: [.sortedKeys]))
            ?? Data("{\"ok\":false,\"code\":\"ENCODING_ERROR\"}".utf8)
        var response = Data("HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: \(body.count)\r\nConnection: close\r\n\r\n".utf8)
        response.append(body)
        connection.send(content: response, completion: .contentProcessed { _ in connection.cancel() })
    }
}
