import Foundation

/// Compares marketing versions independently of their build numbers.
struct AppVersion: Comparable {
    private let components: [String]
    private let prerelease: [String]

    private static let pattern = try! NSRegularExpression(pattern:
        #"\A[vV]?([0-9]+(?:\.[0-9]+)*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?(?:\s*\([^()\r\n]+\))?\z"#)

    init?(_ text: String) {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        let range = NSRange(trimmed.startIndex..<trimmed.endIndex, in: trimmed)
        guard let match = Self.pattern.firstMatch(in: trimmed, range: range),
              let versionRange = Range(match.range(at: 1), in: trimmed) else { return nil }

        var numbers = trimmed[versionRange].split(separator: ".").map { Self.normalizeNumber(String($0)) }
        while numbers.last == "0" { numbers.removeLast() }
        components = numbers
        if let prereleaseRange = Range(match.range(at: 2), in: trimmed) {
            prerelease = trimmed[prereleaseRange].split(separator: ".").map { identifier in
                let value = String(identifier)
                return Self.isNumeric(value) ? Self.normalizeNumber(value) : value
            }
        } else {
            prerelease = []
        }
    }

    static func < (lhs: Self, rhs: Self) -> Bool {
        if lhs.components != rhs.components {
            return lhs.components.lexicographicallyPrecedes(rhs.components, by: numberPrecedes)
        }
        if lhs.prerelease.isEmpty || rhs.prerelease.isEmpty {
            return !lhs.prerelease.isEmpty && rhs.prerelease.isEmpty
        }
        return lhs.prerelease.lexicographicallyPrecedes(rhs.prerelease) { left, right in
            let leftNumeric = isNumeric(left)
            let rightNumeric = isNumeric(right)
            if leftNumeric && rightNumeric { return numberPrecedes(left, right) }
            if leftNumeric != rightNumeric { return leftNumeric }
            return left < right
        }
    }

    static func compare(_ lhs: String, _ rhs: String) -> ComparisonResult? {
        guard let left = Self(lhs), let right = Self(rhs) else { return nil }
        if left == right { return .orderedSame }
        return left < right ? .orderedAscending : .orderedDescending
    }

    /// Return the first item with the highest parseable version, preserving source priority for ties.
    static func highest<S: Sequence>(in sources: S, version: KeyPath<S.Element, String>) -> S.Element? {
        var best: (item: S.Element, version: Self)?
        for source in sources {
            guard let parsed = Self(source[keyPath: version]) else { continue }
            if let best, parsed <= best.version { continue }
            best = (source, parsed)
        }
        return best?.item
    }

    private static func isNumeric(_ value: String) -> Bool {
        value.utf8.allSatisfy { (48...57).contains($0) }
    }

    private static func normalizeNumber(_ value: String) -> String {
        let digits = value.drop(while: { $0 == "0" })
        return digits.isEmpty ? "0" : String(digits)
    }

    private static func numberPrecedes(_ lhs: String, _ rhs: String) -> Bool {
        if lhs.count != rhs.count { return lhs.count < rhs.count }
        return lhs < rhs
    }
}
