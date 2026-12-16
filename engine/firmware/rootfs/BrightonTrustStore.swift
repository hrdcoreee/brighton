import Foundation

/// The user trust store securityd keeps in /private/var/Keychains/TrustStore.sqlite3. A store cut short (its
/// b-tree pointing at pages past the end of the file, as after a power-off that lost the file's last pages) is
/// opened without complaint, but every query and insert in it fails, and with them each root the user adds
enum BrightonTrustStore {
    static let path = "/private/var/Keychains/TrustStore.sqlite3"
    static let companions = ["-journal", "-wal", "-shm"]

    /// the store and its sqlite side files, when the store is damaged
    static func damagedFiles(in builder: RootFilesystemBuilder) throws -> [String] {
        guard builder.contains(path), isDamaged(try builder.contents(of: path)) else { return [] }
        return [path] + companions.map { path + $0 }.filter { builder.contains($0) }
    }

    static func isDamaged(_ bytes: [UInt8]) -> Bool {
        if bytes.isEmpty { return false } // sqlite starts an empty file as a new database
        guard bytes.count >= 100, Array(bytes[0..<16]) == Array("SQLite format 3\0".utf8) else { return true }
        func be16(_ at: Int) -> Int { Int(bytes[at]) << 8 | Int(bytes[at + 1]) }
        func be32(_ at: Int) -> Int { be16(at) << 16 | be16(at + 2) }
        var pageSize = be16(16)
        if pageSize == 1 { pageSize = 65536 }
        guard pageSize >= 512, pageSize & (pageSize - 1) == 0, bytes.count % pageSize == 0 else { return true }
        let pages = bytes.count / pageSize
        // the header's page count holds while its change counter matches the version-valid-for number
        if be32(24) == be32(92), be32(28) > pages { return true }
        // a WAL database can be longer than the main file; leave those to sqlite
        if bytes[18] == 2 || bytes[19] == 2 { return false }
        for page in 0..<pages {
            let start = page * pageSize, header = start + (page == 0 ? 100 : 0)
            let type = bytes[header]
            guard type == 0x02 || type == 0x05 else { continue } // interior index / table pages
            let cells = be16(header + 3)
            guard header + 12 + cells * 2 <= start + pageSize else { return true }
            var children = [be32(header + 8)]
            for cell in 0..<cells {
                let offset = be16(header + 12 + cell * 2)
                guard offset >= 12, offset + 4 <= pageSize else { return true }
                children.append(be32(start + offset))
            }
            if children.contains(where: { $0 < 1 || $0 > pages }) { return true }
        }
        return false
    }
}
