# Add opt-in MaaTools automation to PlayCoverK

Accepted: 2026-12-19

## Scope

Build the MaaTools protocol v4 interface into PlayToolsK as a first-class patch of the pinned dependency. Keep it disabled by default per app. The owner selected a minimal port of the protocol core, a configurable literal bind IP (default `127.0.0.1`) and TCP port (default `1717`). The owner approved non-loopback IPv4 and IPv6 literals with an explicit exposure warning.

The Enhancements tab uses local state and deferred confirmation before enabling automation, validates its fields before saving, and disables the controls without current PlayToolsK. Changes take effect when the game restarts. Missing fields in older per-app plists retain existing settings and use the disabled, loopback, and port 1717 defaults.

Adapt the minimal protocol core from [hguandl/PlayTools MaaTools at 6497f811](https://github.com/hguandl/PlayTools/tree/6497f811768f7d5780e32c137a6e1162f7b6b4b6), whose source is [AGPL-3.0](https://github.com/hguandl/PlayTools/blob/6497f811768f7d5780e32c137a6e1162f7b6b4b6/LICENSE). Retain attribution and applicable GPLv3/AGPLv3 terms. Keep the existing four patches, upstream SDK selection, and fork app settings path. Exclude Arknights Metal capture hooks, the `MTL` command and upstream signing team changes.

## Acceptance criteria

- [x] Per-app settings and both locales expose the opt-in toggle, bind IP and port, preserve last valid values during invalid edits, and warn about unauthenticated access.
- [x] Missing MaaTools fields decode compatibly on the host and in PlayToolsK. Port bounds and literal loopback validation agree. Invalid persisted addresses fall back to loopback.
- [x] All five patches apply to the checksum-verified upstream revision. The listener is absent when disabled and restricted to the configured loopback endpoint when enabled. The isolated fixture verifies the protocol v4 handshake and version response.
- [x] The host accepts non-loopback IPv4 and IPv6 literals after warning and PlayToolsK binds to the configured address.
- [x] Kotone on Xcode 27.3 builds the Release framework, plugin and app. The local signed ZIP passes strict deep signature verification. Synthetic protocol, decoding, localization, migration and plist checks pass. Record the artifact SHA-256 and remove temporary build products and LaunchServices registrations.

## Security and capture caveats

MaaTools protocol v4 has no authentication or TLS. Any local process that can connect can read the game's screen, submit touches, and terminate that game. A non-loopback endpoint would expose these capabilities to anyone able to reach its IP and port. Keep automation off unless needed and restrict it to loopback. On macOS 27.3, in-process `SCRN` and `BGR` capture may produce gray frames. Prefer external `MacSCK` capture with the `VERN`, `SIZE`, `RECT`, `BNDL`, `TUCH` and `TERM` commands. Live game operation, real MAA/MaaFramework interoperability and gray-frame comparison, real user containers, Keychain items, `/Applications` installation, Gatekeeper and notarization are excluded from isolated verification.

## Progress

The implementation accepts valid bare IPv4 and IPv6 literals (default `127.0.0.1`), classifies loopback vs non-loopback, warns when a non-loopback IP is configured, and falls back to `127.0.0.1` only for invalid strings. On Kotone (macOS 27.3, Xcode 27.3), `NWListener` bind checks passed for `127.0.0.1`, `0.0.0.0`, `192.168.8.17`, `::1`, and `::`, the five-patch Release build succeeded with `FASTLANE=1`, and the packaged ZIP passed strict deep `codesign` verification (`477b99c50060cc3e639f01175a60503bcbc5bd97e3f9d0141f1bc444a52aa3a1`). The verified app was installed to `/Applications/PlayCoverK.app` on Kotone.

The shared framework retains the existing `Plugin` interface. The MaaTools bridge uses a separate protocol, so a previously copied `AKInterface.bundle` can still load through the original interface. An enabled app with the older plugin skips the listener. A supported plugin reports the effective endpoint in the window title and log. The listener processes one client session at a time to keep contact ownership stable and avoid queuing unbounded capture or touch commands.

The isolated Swift fixtures compiled the host settings code, PlayTools settings model and MaaTools listener. Older plists retained their existing settings, with MaaTools disabled at `127.0.0.1:1717`. Literal address classification, rejected hostnames and scoped IPv6 strings, invalid and non-loopback fallbacks, and port edges `1` and `65535` passed. The disabled and older-plugin fixtures exposed no listener. For IPv4 and IPv6 loopback, the actual socket address matched the configured endpoint, the other address family refused connections, and the fragmented `MAA\0` handshake and `VERN` request returned `OKAY` and `4`.

`Scripts/verify-enhanced.py` passed on Kotone. English and Simplified Chinese each have 340 keys, with zero missing or extra keys and 28 affected settings keys covered. `plutil -lint` passed for both localizations, the host Info.plist and both Xcode projects. Off-screen renders of the actual Enhancements view covered enabled in both languages, disabled, missing PlayToolsK and legacy PlayTools. The enable-confirmation alert and invalid text entry were not exercised interactively.

Kotone (macOS 27.3, Xcode 27.3 / 27C47) built `PlayCoverK.app` and `PlayToolsK.framework` as arm64 Release products. `AKInterface.bundle` contains arm64 and x86_64 slices. `codesign --verify --deep --strict --verbose=2` passed for all three bundles after independently expanding the ad hoc signed ZIP. The transferred ZIP passed `sha256sum -c` and `unzip -tq`. `build/maatools-v1/PlayCoverK-local-signed.zip` has SHA-256 `1d28720df9214f0dc412375a40b51bb335393f2546c04683aaea7872f92b0fd5`. `build/maatools-v1/SHA256SUMS` covers the ZIP and its `PlayTools-build.txt` provenance. The temporary build paths were unregistered from LaunchServices and removed from Kotone.
