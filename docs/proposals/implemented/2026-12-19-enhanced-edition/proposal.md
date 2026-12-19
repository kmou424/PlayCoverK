# Deliver PlayCoverK Enhanced Edition v1

Accepted: 2026-12-19

## Scope

The owner approved implementation on local `develop` from `6ff116b`. Give PlayCoverK its own app identity, container, framework, launch aliases, KeyCover keychain tag, and configuration override directory. Disable the upstream Sparkle feed. Preserve GPLv3 licensing and upstream attribution.

Provide a reversible, offline container rename that rewrites absolute keymapping URLs. Document configuration overrides, PlayChain and KeyCover, and re-injection. Default missing jailbreak-bypass preferences to enabled and preserve explicit `false`. Complete English and Simplified Chinese localization. Add a per-app Enhancements tab with explicit risk confirmation for Unity FPS unlock and a target in `30...240`. Port PlayTools PR #263 to the pinned revision and compare the existing PlayChain patch with PRs #240 and #247. Keep PR #279 outside this release.

Kotone verification is confined to synthetic fixtures and an isolated arm64 Release build with Xcode 27.3. Local Git commits and a local ad-hoc signed ZIP are the delivery targets. Installation in `/Applications`, real containers or Keychain items, pushing, pull requests, and publication require separate authorization.

## Acceptance criteria

- [x] The app, embedded and shared framework, injection paths, metadata, and build scripts agree on the fork identities. The upstream update feed is disabled.
- [x] Synthetic forward and reverse migration preserve files, keymapping URLs and layout. The procedure explains adjacent config, KeyCover and framework steps.
- [x] On-disk bypass values are preserved. Missing bypass uses the new default. Both locales contain the new UI and previously missing keys.
- [x] FPS unlock requires PlayTools and explicit first-use consent. The runtime defaults to off, validates the target, and safely skips unsupported runtimes. The WebView patch applies to the pinned dependency.
- [x] Kotone builds and packages `PlayCoverK.app`. Strict signatures, Mach-O identity and Catalyst provenance, path isolation, and synthetic PlayChain persistence pass. Record artifacts and SHA-256 values.

## Risks

Unity FPS changes can be detected by anti-cheat systems and may change thermals or game speed. Unity and the macOS display can constrain the requested rate. Validate the supported range before saving and make activation opt-in. Real-game validation, real-data migration, Gatekeeper and notarization are outside the approved verification.

## Result

Kotone (arm64, Xcode 27.3 / 27C47) built the Release application from the fixed PlayTools revision `e222ce0e75ad8f89d6f6372ae7bea7a3741cdbbd` and the four patches in [build order](../../../build.md). Sparkle was removed along with its upstream update feed. The app's extracted executable and all fork framework paths use the new identities. Native signing and publication remain separate owner-controlled actions.

The new Enhancements tab stores the consent flag independently per app. It saves valid integer FPS targets and retains the last valid value on invalid input. PlayToolsK decodes older settings with the new feature off and a 120 FPS default. For opted-in games, it waits until the application becomes active and resolves the two Unity IL2CPP frame-rate functions from the loaded framework. It applies the requested values on the main thread once per second while active, without inline hooks. A missing framework, uninitialized or unavailable IL2CPP runtime, or missing frame-rate API results in a single skip log. An application that starts Unity later than the first activation delay may need a different lifecycle integration, and games that overwrite the setting more frequently can still limit the actual rate. Real-game behavior was outside this verification.

### Upstream compatibility comparison

- [PR #263](https://github.com/PlayCover/PlayTools/pull/263) applied directly to the pinned source, with the generated Swift header name updated by the later isolation patch. It adds the WKWebView document-start compatibility script, handles both initializer paths and reinstalls the script if its user content controller clears scripts. The patch compiled into the framework. Live WKWebView behavior remains untested.
- [PR #240](https://github.com/PlayCover/PlayTools/pull/240) supplies multi-match array limits, early flagless existence checks and reference-only array results. The existing PlayChain patch covers the approved generic-password numeric/constant limits and existence checks. Reference-only arrays and numeric limits for other item classes remain out of scope for the current generic-password patch.
- [PR #247](https://github.com/PlayCover/PlayTools/pull/247) proposes wider password duplicate checks and a version-2 database migration that deletes older duplicate rows. The existing patch makes generic-password mutations atomic and identity-scoped, preserving legacy duplicates. Internet-password handling and other classes are unchanged. Neither PR was merged into the existing PlayChain patch. PR #279 was not fetched or applied.

### Verification

- All four patches applied in build order on a fresh checksum-verified upstream archive. Both the dependency and app Release builds succeeded.
- On the signed ZIP's independently expanded app, framework and `AKInterface.bundle`, `codesign --verify --deep --strict --verbose=2` succeeded. The app and PlayToolsK are arm64. AKInterface contains arm64 and x86_64 slices. The framework carries the `MACCATALYST` platform and install name `@rpath/PlayToolsK.framework/PlayToolsK`. The input and embedded PlayToolsK have the same Mach-O UUID (`E8651B99-EA97-3B89-8278-513605C8CBEA`) and executable `__TEXT,__text` bytes. The input and embedded AKInterface binaries matched byte-for-byte before signing. The signed app retains UUID `73B59A83-0161-3764-BEE8-802A88C7EED4`. No old host container or shared framework string was found in either signed executable. The packaged app has the new bundle ID and UTI.
- The existing synthetic PlayChain cross-process regression passed the prerelease and stable control comparison and all patched checks, including two concurrent 16-process adds, numeric limits, updates, deletion, legacy duplicates and identity isolation.
- [Synthetic migration and localization](../../../../Scripts/verify-enhanced.py) passed on Linux and Kotone. Both directions preserved the directory inode and layout, XML and binary plist values, unaffected URLs and all non-config bytes including actual synthetic SQLite and dummy encrypted chains. Destination collisions, malformed plists, and a write error after a prior rewrite all left the original fixture intact. The [migration instructions](../../../migration.md) describe the offline procedure and separately controlled KeyCover, overrides and re-injection steps.
- The English and Simplified Chinese localizations have 324 unique keys each, with no missing or extra keys and all 16 affected settings/download keys present. `plutil -lint` passed for both locales, `Info.plist` and the Xcode project. Shell and Fastlane Ruby syntax checks passed.
- The synthetic host settings fixture compiled the actual `AppSettings.swift`. Fresh settings and missing bypass decode enabled, pre-existing `bypass = false` retained its original bytes on load and value after sync, missing FPS settings decoded to disabled/120, consent and target bounds decoded correctly, and 30/120/240 targets survived persistence. The PlayToolsK model decoded host settings with and without the new fields. Off-screen SwiftUI renders of the actual enhancement view covered the disabled, enabled and missing-PlayTools states in both languages. The first-use modal was not interactively exercised.
- The built app and framework were never launched. Despite requesting no LaunchServices registration, Xcode invoked its registration step for the temporary build product. That path was unregistered, and the temporary Kotone directory was removed after artifact transfer. Real user containers, Keychain items, games, `/Applications`, Developer ID/notarization and Gatekeeper behavior remain untested.

### Local artifact

`build/enhanced-v1/PlayCoverK-local-signed.zip` (SHA-256 `47b2b082c063160f8c039820be3342de2227633dc491a6805a843be0da16d2bd`) passed ZIP integrity and transfer hash verification. `build/enhanced-v1/SHA256SUMS` covers the archive, dependency provenance, build and signature reports, synthetic test logs and localized UI screenshots. The artifact directory remains ignored by Git.
