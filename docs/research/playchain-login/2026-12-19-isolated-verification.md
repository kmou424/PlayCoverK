# Isolated PlayChain and app build verification

Observed 2026-12-19 on Apple Silicon with Xcode 27.3 (27C47). The fixture compiled the public PlayChain storage code for macOS and redirected only its database URL into a temporary directory. Each stage ran as a separate process, using synthetic identities and byte strings. The Release app built separately from the production patch, with its normal database URL. The app and the framework were never launched.

## Cross-process results

| Scenario | PlayCover 3.1.0 PlayTools and unmodified 4.0 prerelease PlayTools | Patched 4.0 prerelease PlayTools |
| --- | --- | --- |
| First add in an empty directory | `errSecIO` (`-36`). A second call in a new process succeeded once the database file existed. | `errSecSuccess` (`0`) on the first call. |
| Restart and match limit `2` with data and attributes | Success with a dictionary. The Firebase array cast fails. | Success with an array of one dictionary and the original bytes. A three-row fixture returned two results. |
| Update and restart | Both controls persisted the replacement bytes and kept returning a dictionary for limit `2`. | Update succeeded and the next process read the replacement bytes in an array. |
| Explicit logout and restart | Delete returned `-36`, but the next process found no item. | Delete returned `0` and the next process returned `errSecItemNotFound` (`-25300`). |
| Same identity added multiple times | Three adds all returned `0`. | The duplicate returned `errSecDuplicateItem` (`-25299`) and kept the original bytes. Two tests of 16 concurrent processes each yielded one success and 15 duplicate statuses, both with and without an access group. |
| Legacy rows from the unmodified prerelease | Three rows existed for one identity. | All three payloads remained visible before and after failed add and ambiguous update attempts. An explicit logout then deleted the matching identity. |
| Identity isolation | — | Separate access groups, services and accounts retained their own bytes across update, logout and process restart. Missing group or service matches its own SQL NULL identity. Quotes and wildcard characters matched literally. |
| Constant and numeric limits | The `All` constant returned three rows. The 3.1.0 control omitted their data even with the data flag set. | The `One` constant, default and integer `1` returned a single result. The `All` constant and integer `2` returned arrays. Data-only and attributes-only queries returned the requested shape. Zero, negative, fractional, Boolean and unknown limits returned `errSecParam` (`-50`). |

With the patched database, mutation stays on the exact identity. An ambiguous existing identity returns `errSecDuplicateItem` on update and retains all old payloads. An explicit delete applies to that identity. Updates to primary identity fields are rejected. This fixture did not link Firebase Auth or run any game. The SDK’s shared-access-group reader still requires exactly one row, so an existing duplicate can still prevent restore. [Firebase Auth 11.14.0 source](https://github.com/firebase/firebase-ios-sdk/blob/11.14.0/FirebaseAuth/Sources/Swift/Storage/AuthKeychainServices.swift)

## App and framework evidence

The [isolated Release build command](../../build.md) completed both `Build PlayTools` and `Embed PlayTools`. Xcode reported device and simulator support warnings on the host. The generic macOS and iOS builds succeeded. An initial nested invocation inherited parent build settings and failed on a Swift package resource bundle. Clearing the child build environment resolved the error. The final rerun used `REGISTER_WITH_LAUNCH_SERVICES=NO` and did not register the app. The first build’s temporary registration was removed.

The unsigned arm64 app reports version `3.1.0`, and its PlayTools framework reports `1.1.7`, as configured by their respective projects. The framework was built from `e222ce0e75ad8f89d6f6372ae7bea7a3741cdbbd`. The manifest verified the patch and package lock, as well as the built input binaries. The embedded PlayTools Mach-O kept UUID `C6B1B242-1E28-3D18-A797-2E06B996A871` and the same `__TEXT,__text` bytes as the input. `vtool` reported `MACCATALYST` and the embedded `AKInterface` binary matched byte for byte. The embedded PlayTools SHA-256 was `8a59086ec896e7076fb0e1ec59259b84b93e6a4f55129de30d486e86694454de`.

The local verification artifacts are under the ignored `build/playchain-login/` directory.

| Artifact | SHA-256 |
| --- | --- |
| `PlayCover.app.zip` | `f44137a77c15f966ffdce99f8c206e6eba65e32f308be68e687ee43b980803be` |
| `PlayTools.framework.zip` | `f35d47604c83917509780f9919c77bc387223f48030fb724cbda5c04f84176a7` |
| `PlayTools-build.txt` | `3150cd120136fff3cdcd7ee2781f1bdf107601f69af5e2fc52d9cb862f809253` |

`SHA256SUMS` covers the archives, provenance, evidence log and fixture sources. Both ZIP archives passed integrity checks.

## Repeat the synthetic fixture run

On the Apple Silicon build host, place this repository and the retained `build/playchain-login/` fixtures together. From the repository root, run the following in Bash.

```sh
set -euo pipefail
fixture_root=$(mktemp -d)
trap 'rm -rf "$fixture_root"' EXIT
for revision in f17b9211211fb4cf5652d4930ea82613ee3c92a5 e222ce0e75ad8f89d6f6372ae7bea7a3741cdbbd; do
  curl --fail --location --silent --show-error \
    "https://codeload.github.com/PlayCover/PlayTools/tar.gz/$revision" -o "$fixture_root/$revision.tar.gz"
  tar -xzf "$fixture_root/$revision.tar.gz" -C "$fixture_root"
done
bash build/playchain-login/verify-playchain.sh "$fixture_root" "$PWD"
```

The fixture tests the original and patched storage sources. The independent Release build and its binary provenance cover the app packaging path. No real container, credential store or installation was used.
