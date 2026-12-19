import Foundation

// Run: swiftc PlayCover/Utils/AppVersion.swift Scripts/test-app-version.swift -o /tmp/test-app-version && /tmp/test-app-version
@main
struct AppVersionTests {
    private struct Source {
        let bundleID: String
        let version: String
        let link: String
    }

    static func main() {
        let groups: [(String, [(String, String, ComparisonResult?)])] = [
            ("Trailing zero padding", [
                ("154.8", "154.8.0", .orderedSame),
                ("1.2.0.0", "1.2", .orderedSame),
                ("1.2.0.1", "1.2", .orderedDescending),
                ("01.002", "1.2", .orderedSame),
                ("1.10", "1.9", .orderedDescending)
            ]),
            ("Whitespace and v prefix", [
                ("1.2.3", " v1.2.3 ", .orderedSame),
                ("\nV1.2.3\t", "1.2.3", .orderedSame)
            ]),
            ("Build metadata", [
                ("1.2.3", "1.2.3+6", .orderedSame),
                ("1.2.3+build.7", "1.2.3+build.8", .orderedSame)
            ]),
            ("Prerelease precedence", [
                ("1.2.3", "1.2.3-beta.1", .orderedDescending),
                ("1.2.3-beta.2", "1.2.3-beta.10", .orderedAscending),
                ("1.2.3-beta", "1.2.3-beta.1", .orderedAscending),
                ("1.2.3-1", "1.2.3-alpha", .orderedAscending),
                ("1.2.4-beta.1", "1.2.3", .orderedDescending),
                ("1.2.3-beta.1+6", "1.2.3-beta.1", .orderedSame)
            ]),
            ("Parenthetical suffix", [
                ("154.8", "154.8 (6)", .orderedSame),
                ("1.2.3", " V1.2.3.0+6 (7) ", .orderedSame)
            ]),
            ("Unparseable input", [
                ("latest", "1.2.3", nil),
                ("1.2.3", "unknown", nil),
                ("1..2", "1.2.3", nil),
                ("1.2+", "1.2.3", nil),
                ("1.2 unknown", "1.2.3", nil),
                ("", "1.2.3", nil)
            ])
        ]

        for (name, cases) in groups {
            for (local, remote, expected) in cases {
                precondition(AppVersion.compare(local, remote) == expected, "\(name): \(local) vs \(remote)")
                let reverse: ComparisonResult? = expected.map {
                    $0 == .orderedAscending ? .orderedDescending : ($0 == .orderedDescending ? .orderedAscending : .orderedSame)
                }
                precondition(AppVersion.compare(remote, local) == reverse, "\(name): reverse comparison")
            }
            print("PASS: \(name) (\(cases.count) comparisons, both directions)")
        }

        let sources = [
            Source(bundleID: "game", version: "unknown", link: "invalid"),
            Source(bundleID: "game", version: "154.8", link: "first"),
            Source(bundleID: "other", version: "200", link: "other"),
            Source(bundleID: "game", version: "154.10-beta.1", link: "prerelease"),
            Source(bundleID: "game", version: "154.10", link: "highest"),
            Source(bundleID: "game", version: "154.10.0 (6)", link: "tied"),
            Source(bundleID: "game", version: "154.9", link: "last")
        ]
        let candidates = sources.lazy.filter { $0.bundleID == "game" }
        precondition(AppVersion.highest(in: candidates, version: \.version)?.link == "highest")
        precondition(AppVersion.highest(in: candidates.filter { $0.link == "invalid" }, version: \.version) == nil)
        precondition(AppVersion.highest(in: [Source](), version: \.version) == nil)
        print("PASS: Multiple sources (highest parseable version, source priority on ties, invalid/empty sources)")
    }
}
