// SPDX-License-Identifier: Apache-2.0
import Foundation

struct HTTPRequestBuffer {
    enum Invalid: Error { case header, length, tooLarge, trailingData }
    private var bytes = Data()
    private var bodyOffset: Int?
    private var bodyLength = 0
    private let headerLimit = 16_384
    private let bodyLimit = 1_048_576

    mutating func append(_ chunk: Data) throws -> Data? {
        bytes.append(chunk)
        guard bytes.count <= headerLimit + bodyLimit else { throw Invalid.tooLarge }
        if bodyOffset == nil {
            guard let separator = bytes.range(of: Data("\r\n\r\n".utf8)) else {
                guard bytes.count <= headerLimit else { throw Invalid.tooLarge }
                return nil
            }
            guard separator.upperBound <= headerLimit,
                  let header = String(data: bytes[..<separator.lowerBound], encoding: .utf8) else {
                throw Invalid.header
            }
            let lines = header.components(separatedBy: "\r\n")
            guard lines.first == "POST / HTTP/1.1" else { throw Invalid.header }
            var fields: [String: String] = [:]
            for line in lines.dropFirst() {
                guard let colon = line.firstIndex(of: ":") else { throw Invalid.header }
                let name = line[..<colon].lowercased()
                guard !name.isEmpty, fields[name] == nil else { throw Invalid.header }
                fields[name] = line[line.index(after: colon)...].trimmingCharacters(in: .whitespaces)
            }
            guard fields["transfer-encoding"] == nil,
                  let rawLength = fields["content-length"], !rawLength.isEmpty,
                  rawLength.allSatisfy({ $0.isASCII && $0.isNumber }),
                  let length = Int(rawLength), length > 0 else { throw Invalid.length }
            guard length <= bodyLimit else { throw Invalid.tooLarge }
            bodyOffset = separator.upperBound
            bodyLength = length
        }
        let start = bodyOffset!
        guard bytes.count <= start + bodyLength else { throw Invalid.trailingData }
        return bytes.count == start + bodyLength ? bytes.subdata(in: start..<bytes.count) : nil
    }
}
