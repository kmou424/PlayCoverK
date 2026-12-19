# Build PlayCoverK with PlayToolsK

Use Apple Silicon and Xcode with the macOS and iOS SDKs. The `PlayCover` scheme builds the `PlayCoverK` target and its PlayToolsK dependency from the pinned upstream `v4.0.0-prerelease` revision. It applies the [PlayChain](../Scripts/PlayTools/playchain.patch), [PlayChain Google Authenticator](../Scripts/PlayTools/playchain-google-auth.patch), [Unity FPS](../Scripts/PlayTools/unity-fps.patch), [WebView identity](../Scripts/PlayTools/webview-identity.patch), [path isolation](../Scripts/PlayTools/paths-isolation.patch), [MaaTools](../Scripts/PlayTools/maatools.patch) and [App Group redirection](../Scripts/PlayTools/appgroup-redirect.patch) patches in that order. Its output is embedded using the existing Mac Catalyst conversion and macOS framework layout. The Release and Nightly Fastlane lanes use the same Xcode phases. The project and patches retain their upstream GPLv3 and AGPLv3 terms and attribution. [PlayCover license](../LICENSE) · [PlayTools license](https://github.com/PlayCover/PlayTools/blob/e222ce0e75ad8f89d6f6372ae7bea7a3741cdbbd/LICENSE) · [MaaTools source license](https://github.com/hguandl/PlayTools/blob/6497f811768f7d5780e32c137a6e1162f7b6b4b6/LICENSE)

From the repository root, build an unsigned app for isolated inspection. `FASTLANE=1` skips the project’s SwiftLint phase. Leave it unset for a normal Xcode build with SwiftLint available.

```sh
xcodebuild -project PlayCover.xcodeproj -scheme PlayCover \
  -configuration Release -destination 'generic/platform=macOS' \
  -derivedDataPath "$PWD/build/PlayCoverK" \
  -clonedSourcePackagesDirPath "$PWD/build/PlayCoverK/SourcePackages" \
  -disablePackageRepositoryCache CODE_SIGNING_ALLOWED=NO FASTLANE=1 \
  REGISTER_WITH_LAUNCH_SERVICES=NO build
```

The app is at `build/PlayCoverK/Build/Products/Release/PlayCoverK.app`. Look for `PlayToolsK.framework` in `Contents/Frameworks` and `PlayTools-build.txt` under the target intermediates. The latter lists source, patch, dependency lock and input binary hashes before the embedding phase performs the existing Mach-O platform conversion. The shared install target uses `~/Library/Frameworks/PlayToolsK.framework/PlayToolsK`. The upstream Sparkle updater and feed have been removed. The launcher uses its own bundle identifier and container. See [migration](migration.md) for the separately approved offline move.

Reinject PlayToolsK into previously installed games to replace their per-game `AKInterface.bundle` before using MaaTools.

## PlayChain compatibility patches

- Software keys retain their application tag, access group and other lookup attributes. Per-key attributes take precedence over top-level attributes. Secure Enclave and access-control options still reach Security.framework. [PlayTools #251](https://github.com/PlayCover/PlayTools/pull/251)
- Attribute-only results work without `kSecValueData` and report `PLAYCOVER.<bundle identifier>` for a missing access group. Storage keeps a missing group as SQL `NULL` to preserve existing generic-password identities. Schema verification retains the existing per-connection checks so each open validates the database it actually opened. [PlayTools #256](https://github.com/PlayCover/PlayTools/pull/256)
- Lookup and deletion bind supported attribute predicates, including binary application tags. Deletion requires a supported qualifier and rejects unsupported constraints. Empty data remains a zero-length blob. Key sizes and capability flags round-trip with their original types. Generic passwords and keys have persistent references and a local synchronizable flag. The additive migration preserves existing rows and treats them as nonsynchronizable. Explicit `true` and `false` constrain matches, while `kSecAttrSynchronizableAny` accepts both. [PlayTools #274](https://github.com/PlayCover/PlayTools/pull/274)

## Package an app for local testing

On the macOS build host, use the app built above or a trusted local build ZIP with `PlayCoverK.app` at its root. Choose a new filename in an existing output directory.

```sh
bash Scripts/package-local-app.sh \
  build/PlayCoverK/Build/Products/Release/PlayCoverK.app \
  build/PlayCoverK-local-signed.zip
```

The script signs a temporary copy from the inner bundles out, then expands the new ZIP and verifies its signatures and required arm64 executables before writing it. It preserves the input and refuses to replace existing output. The local app is ad hoc signed, with the Release entitlement file and the unsigned build’s runtime settings. Its ZIP is intended for local testing and has no Developer ID signature or notarization. Authorized distribution through Fastlane requires the fork owner's `PLAYCOVERK_TEAM_ID`, `FASTLANE_USER`, `MATCH_GIT_URL`, and matching signing credentials and profiles. The upstream team's account and match repository are no longer configured.

## Build PlayTools alone

To build only the unsigned dependency, run the same entry point used by Xcode.

```sh
bash Scripts/build-playtools.sh "$PWD/build/PlayToolsK"
```

The first build fetches the upstream archive and public Swift packages. The input archive SHA-256 and the [Swift package lock](../Scripts/PlayTools/swiftpm-lock.json) pin the source inputs. The output directory holds `PlayToolsK.framework`, the provenance manifest, local Swift package cache and dependency DerivedData. See the [PlayChain research index](research/playchain-login/README.md) for the storage compatibility evidence and the [Enhanced Edition proposal](proposals/implemented/2026-12-19-enhanced-edition/proposal.md) for the additional changes and limits.

For CI packaging and publication, see [Rolling releases](proposals/implemented/2026-12-20-rolling-release/proposal.md).
