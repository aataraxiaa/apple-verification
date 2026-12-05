import Foundation

@main
struct HTTPFramingTests {
    static func main() throws {
        let body = Data("{\"op\":\"ping\",\"text\":\"café\"}".utf8)
        let header = Data("POST / HTTP/1.1\r\nContent-Length: \(body.count)\r\nHost: localhost\r\n\r\n".utf8)
        let request = header + body
        for split in 0..<request.count {
            var parser = HTTPRequestBuffer()
            let first = try parser.append(Data(request.prefix(split)))
            let second = try parser.append(Data(request.dropFirst(split)))
            precondition(first == nil && second == body)
        }
        var bytewise = HTTPRequestBuffer()
        for (index, byte) in request.enumerated() {
            let result = try bytewise.append(Data([byte]))
            precondition(result == (index == request.count - 1 ? body : nil))
        }
        let invalid = [
            "GET / HTTP/1.1\r\nContent-Length: 2\r\n\r\n{}",
            "POST / HTTP/1.1\r\n\r\n{}",
            "POST / HTTP/1.1\r\nContent-Length: -1\r\n\r\n",
            "POST / HTTP/1.1\r\nContent-Length: 0\r\n\r\n",
            "POST / HTTP/1.1\r\nContent-Length: 1048577\r\n\r\n",
            "POST / HTTP/1.1\r\nContent-Length: 2\r\ncontent-length: 2\r\n\r\n{}",
            "POST / HTTP/1.1\r\nContent-Length: 2\r\nTransfer-Encoding: chunked\r\n\r\n{}",
            "POST / HTTP/1.1\r\nContent-Length: 2\r\n\r\n{}extra",
            String(repeating: "a", count: 16385)
        ]
        for raw in invalid {
            var parser = HTTPRequestBuffer()
            do { _ = try parser.append(Data(raw.utf8)); fatalError("Accepted malformed HTTP") }
            catch is HTTPRequestBuffer.Invalid { }
        }
        print("PASS: all split boundaries, bytewise UTF-8 request and 9 malformed framing cases")
    }
}
