# Move a PlayCover container between upstream and PlayCoverK

This procedure is for an owner-approved offline migration. The container mover itself has been exercised only on synthetic fixtures. Stop both launchers and all games, and keep them stopped until the move and the adjacent KeyCover and PlayTools steps are complete. The source and destination must be on the same filesystem, with no destination directory already present.

| Identity | Upstream | PlayCoverK |
| --- | --- | --- |
| Launcher | `PlayCover.app` | `PlayCoverK.app` |
| Container | `~/Library/Containers/io.playcover.PlayCover` | `~/Library/Containers/moe.kmou424.PlayCoverK` |
| User overrides | `~/.config/PlayCover` | `~/.config/PlayCoverK` |
| Shared framework | `~/Library/Frameworks/PlayTools.framework` | `~/Library/Frameworks/PlayToolsK.framework` |
| Launch aliases | `~/Applications/PlayCover` | `~/Applications/PlayCoverK` |
| KeyCover Keychain service and account | `io.playcover.masterkey` | `moe.kmou424.playcoverk.masterkey` |

## Prepare the launcher and encrypted chains

Remove the currently installed PlayTools from each game through its current launcher's per-app Misc settings before moving the container. Keep the games closed. This ensures the old absolute load command will no longer point to the previous shared framework when the destination launcher installs its version. Exported IPAs with an embedded PlayTools dylib require a fresh export from the destination launcher. The migration script does not rewrite game executables, signatures or alias bundles.

Choose the desired KeyCover transition before moving any data. The entire `PlayChain` directory moves, including every `*.db`, `*.keyCover` and any SQLite auxiliary file. The migration script leaves these bytes untouched. Moving an encrypted file does not change its encryption password.

- For a disabled KeyCover, no Keychain transfer is needed. Keep the destination KeyCover disabled until the data is accessible.
- For an enabled KeyCover, the preferred transition is to unlock all chains using the current launcher's normal unlock flow, verify each database has been decrypted successfully and then disable KeyCover using its normal reset flow with the correct master password. Do not use the force-reset option, which deletes encrypted chains. Confirm there are no locked `.keyCover` files remaining before removing the old master key. After the move, enable and configure KeyCover in the destination launcher. Its managed master key uses the destination's service and account in the table.
- Preserving encrypted `.keyCover` files instead requires a separately authorized transition of the existing KeyCover credential. Both `kSecAttrService` and `kSecAttrAccount` must move from the source tag to the destination tag while preserving the credential value, with the destination item absent. Reverse both attributes on rollback. The native KeyCover mode (`keyCoverEnabled`) and startup prompt setting live in the launcher-specific preferences, so configure the destination mode to match before attempting to open an encrypted chain. Setting up a new password while encrypted chains still use the source password risks loss of access. The container mover does not interact with the macOS Keychain or change these preferences.

## Move the directory

Run Python 3.8 or newer from the repository root. Forward:

```sh
python3 Scripts/migrate-playcover-container.py \
  --from "$HOME/Library/Containers/io.playcover.PlayCover" \
  --to "$HOME/Library/Containers/moe.kmou424.PlayCoverK"
```

Reverse, after preparing the reverse KeyCover and PlayTools transition in the same manner:

```sh
python3 Scripts/migrate-playcover-container.py \
  --from "$HOME/Library/Containers/moe.kmou424.PlayCoverK" \
  --to "$HOME/Library/Containers/io.playcover.PlayCover"
```

The script preflights all `Keymapping/<bundleID>/.config.plist` files. It rewrites only the absolute file URLs and paths in `defaultKm` and `keymapOrder` that begin at the source container boundary, preserving unrelated URLs and each file's XML or binary format. It refuses an existing target or contradictory target URLs and moves the original directory by rename. It replaces the affected plists atomically and rolls back changes and the rename if a handled write error interrupts the operation. There is no duplicate container backup. A process kill or power failure during the multi-file step can still leave the directory moved with some URLs rewritten. Keep both launchers stopped if this happens and inspect the affected paths before continuing. Do not run either launcher with partially rewritten settings.

## Complete the other isolated paths

The override directories are separate from the launcher container. If you want the same custom rules, rename `~/.config/PlayCover` to `~/.config/PlayCoverK` only if the latter does not exist. Reverse that rename on rollback. Review custom YAML for literal source container or framework paths and update those to the destination values in the table, recording any changes for reversal. The fork's bundled default rules already use the new locations. Application-specific preferences under the native bundle identifier remain independent.

After the container and KeyCover transition, start the destination launcher through the normal installation flow. Its shared framework is installed under its own framework path. Use per-app Misc settings to inject the destination PlayTools version, which also refreshes the app's signature. Recreate aliases through the destination launcher and remove obsolete aliases through their original launcher where appropriate. Keep each version's shared framework separate so switching back cannot replace the other version's framework.

The [synthetic migration and localization checks](../Scripts/verify-enhanced.py) run without touching live user directories or credentials:

```sh
python3 Scripts/verify-enhanced.py
```
