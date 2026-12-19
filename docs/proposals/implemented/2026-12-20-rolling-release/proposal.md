# Deliver independent rolling releases for dev and main

Accepted: 2026-12-20

## Scope

Build and package an Apple Silicon macOS Release app using GitHub Actions. The `dev` branch publishes the mutable prerelease `rolling-dev`, and `main` publishes `rolling-main`. Each channel has its own concurrency group with in-progress cancellation disabled. The manual workflow defaults to channel `dev` and artifact-only execution. To publish manually, enable `publish` and select the matching branch as the workflow ref. A manual artifact-only run can build another ref for testing. The previous Developer ID and nightly workflows are available by manual dispatch only and require the fork owner's signing setup.

## Version and artifact identity

[release_version.py](../../../../Scripts/release_version.py) uses a complete Git checkout and walks the first-parent history from fork baseline `24bbed786fe1d5acfb0ffc2e619e126bdc09f22b`. The initial base version is `3.1.0`. The latest formal `vMAJOR.MINOR.PATCH` tag on the fork's first-parent history becomes the new base. Rolling tags, prerelease tags, upstream tags before the fork baseline and tags reachable exclusively through a merge's second parent do not set the base.

An effective commit changes at least one path other than documentation (`docs/`, Markdown or reStructuredText), issue or pull request templates, license, ownership, funding, ignore or release-note configuration. The first-parent diff of a merge counts once if effective. Build and packaging scripts, dependencies, app resources and workflow changes count. The display version is `<base>+<effective commits after base>.<HEAD SHA first 7>` even when the count is zero. `CFBundleShortVersionString` uses the numeric base version. `CFBundleVersion` starts at the fork's existing build number `1633` and adds the effective commit count over the whole fork history, preserving the counter across formal tags. Counts are independently monotonic along each channel's first-parent history.

```sh
python3 Scripts/release_version.py --channel dev --json
```

The ZIP name is `PlayCoverK-<channel>-<version>-macos-arm64.zip`. The workflow passes the two numeric plist fields as Xcode build settings and verifies them in the extracted, signed app.

## Build and publication

The [rolling workflow](../../../../.github/workflows/rolling_release.yml) uses an ARM64 `macos-15` runner and checks the selected Xcode and both SDKs before the build. It caches the host SwiftPM checkout plus PlayTools SwiftPM and dependency DerivedData, keyed on Xcode version/build, architecture, the PlayTools lock and patch hashes, dependency build script and host Xcode project. PlayTools continues to fetch and verify the pinned upstream source archive, applies the patches and produces a new provenance manifest. The dependency build preserves DerivedData and copies the framework product before embedding its macOS bundle.

The workflow checks localization parity, synthetic migration and plist syntax, builds without signing or LaunchServices registration requests, then runs the [local packaging script](../../../../Scripts/package-local-app.sh). It independently expands the ZIP, strictly verifies the app, PlayToolsK and AKInterface signatures, checks numeric plist versions and prints SHA-256. It uploads the ZIP as an Actions artifact and, when publication is enabled, invokes [rolling_release.py](../../../../Scripts/rolling_release.py).

Each rolling prerelease contains a single ZIP asset. Its body records the channel, full source SHA, display version, numeric build, ZIP name, SHA-256, and an ad-hoc signing and Gatekeeper note. The helper checks both the release body marker and the current remote tag using Git ancestry. It rejects older, divergent or already-published commits. The tag update uses a force-with-lease against the observed tag, and absent tags are created as lightweight tags at the artifact's source commit. On first publication the release is a draft until the asset is ready. Existing releases retain their release identity while the ZIP is replaced. The publication marker advances only after the new ZIP upload succeeds and obsolete assets have been removed.

```sh
python3 Scripts/rolling_release.py --channel dev --artifact '/path/to/PlayCoverK-dev-<version>-macos-arm64.zip' --dry-run
```

Replace the example path with a ZIP whose filename matches the computed version. The dry run prints the body and tag without accessing GitHub. Add `--previous-commit <commit>` to exercise stale-commit rejection locally.

## Risks and rollback

GitHub must permit mutable releases, `contents: write` for the Actions token, and creation and movement of the two rolling tags. Repository rules or immutable releases can prevent rolling publication. The GitHub Actions scheduler may replace pending runs or run them out of order. Channel serialization and the ancestry checks protect a newer publication against stale runs.

GitHub tag, asset and release updates are separate requests. An interruption can leave the tag or asset set ahead of the body marker. Rerunning the interrupted commit or publishing a newer descendant can complete the update. If the published body already records the commit, the helper rejects repeat publication. To roll back a code change, build a new revert commit on the affected branch. A deliberate branch-history rewrite or inconsistent release marker requires owner review and repair of that channel's release state before automated publication resumes.

The ZIP is ad-hoc signed. It has no Developer ID signature or notarization, so users may encounter Gatekeeper warnings and need to approve launching manually. Formal signed or notarized distribution requires the fork's Apple credentials and an explicitly dispatched Developer ID workflow. The selected hosted Xcode and iOS SDK must compile the pinned PlayTools revision; the previous local macOS build used Xcode 27.3, so the first hosted build is the compatibility check.

## Acceptance criteria

- [x] The version helper computes first-parent versions with formal tag override, non-code exclusion, numeric plist fields and channel-specific artifact names.
- [x] The publication helper has a network-free dry-run mode, validates release identity, rejects stale commits and generates release notes containing the SHA-256 checksum.
- [x] The workflow separates both channels, defaults manual dispatch to artifact-only, caches build dependencies, validates the source and packaged app, uploads the ZIP and gates publication. Upstream signing workflows require manual dispatch.
- [x] The local regression test covers the version calculator, both channel dry runs, formal tag override and stale commits. Local YAML and enhanced verification are part of delivery.

## Result

The workflow and supporting scripts are implemented for local review. At `develop` commit `b7bd70d`, the 14 effective commits after the fork baseline yield `3.1.0+14.b7bd70d` and plist build `1647`.

- `python3 Scripts/test_release.py -v` passed four tests, including synthetic tag and merge histories, both channel dry runs, and stale, equal and divergent commit rejection.
- `python3 Scripts/verify-enhanced.py` passed localization parity (344 keys in each language, 32 affected UI keys) and the reversible migration fixtures, including collision, malformed input and write failure rollback.
- PyYAML parsed all four workflows. Shell syntax checks passed for both build and packaging scripts. The full actionlint scan reported two existing issues in the manual Developer ID release workflow (`$GITHUB_ENV` quoting and the deprecated `softprops/action-gh-release@v1` runtime).
- Documentation links passed validation. The proposal audit reported an existing missing `Result` section in the MaaTools proposal; the rolling release proposal had no freeze violations.

Hosted compilation and signature checks, first-time rolling tag creation, and live release updates require separately authorized GitHub Actions runs. No `dev` or `main` branch changes or GitHub releases are part of this local delivery.
