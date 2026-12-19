# Build PlayCoverK with PlayTools

Use Apple Silicon and Xcode with the macOS and iOS SDKs. The `PlayCover` scheme builds its PlayTools dependency from the pinned upstream `v4.0.0-prerelease` revision and the fork’s [PlayChain patch](../Scripts/PlayTools/playchain.patch). It embeds the result using the project’s existing Mac Catalyst conversion and macOS framework layout. The Release and Nightly Fastlane lanes use the same Xcode phases. The project and patch retain their upstream GPLv3 terms and attribution. [PlayCover license](../LICENSE) · [PlayTools license](https://github.com/PlayCover/PlayTools/blob/e222ce0e75ad8f89d6f6372ae7bea7a3741cdbbd/LICENSE)

From the repository root, build an unsigned app for isolated inspection. `FASTLANE=1` skips the project’s SwiftLint phase. Leave it unset for a normal Xcode build with SwiftLint available.

```sh
xcodebuild -project PlayCover.xcodeproj -scheme PlayCover \
  -configuration Release -destination 'generic/platform=macOS' \
  -derivedDataPath "$PWD/build/PlayCoverK" \
  -clonedSourcePackagesDirPath "$PWD/build/PlayCoverK/SourcePackages" \
  -disablePackageRepositoryCache CODE_SIGNING_ALLOWED=NO FASTLANE=1 \
  REGISTER_WITH_LAUNCH_SERVICES=NO build
```

The app is at `build/PlayCoverK/Build/Products/Release/PlayCover.app`. Look for `PlayTools.framework` in `Contents/Frameworks` and `PlayTools-build.txt` under the target intermediates. The latter lists source, patch, dependency lock and input binary hashes before the embedding phase performs the existing Mach-O platform conversion.

To build only the unsigned dependency, run the same entry point used by Xcode.

```sh
bash Scripts/build-playtools.sh "$PWD/build/PlayTools"
```

The first build fetches the upstream archive and public Swift packages. The input archive SHA-256 and the [Swift package lock](../Scripts/PlayTools/swiftpm-lock.json) pin the source inputs. The output directory holds the framework, provenance manifest and local Swift package cache. See the [PlayChain research index](research/playchain-login/README.md) for the compatibility evidence.
