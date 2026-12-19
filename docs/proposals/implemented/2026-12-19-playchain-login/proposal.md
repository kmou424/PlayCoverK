# Restore PlayChain login persistence compatibility

Accepted: 2026-12-19

## Scope

The fork owner approved independent PlayCoverK development and isolated verification. The baseline is `kmou424/PlayCoverK` `develop` at `24bbed786fe1d5acfb0ffc2e619e126bdc09f22b`. Fix generic password storage in the PlayTools revision used by the fork’s 4.0 dependency baseline. Keep upstream attribution, GPLv3 licensing and framework packaging conventions.

Build PlayTools from a fixed upstream revision and a local patch through the PlayCover build. Limit runtime changes to generic password match limits, result shape, duplicate additions, updates and deletion. Keep matching and mutations scoped to the access group, service and account. Preserve legacy duplicate rows without automatic cleanup, migration or selection.

Use only synthetic inputs in independent processes in a temporary directory on Apple Silicon. Compare 3.1.0 and the fork’s unmodified dependency with the patched framework. Exclude real credentials, databases, applications and containers, credential API routing, game changes, injection, system protections, authentication behavior and UI. Exclude installation, publication, PRs, pushes and new public repositories. The coordinator handles local Git delivery.

## Acceptance criteria

- [x] A fresh database accepts a synthetic login and a fresh process obtains up to two results as an array, including when there is one result. Constant and numeric single-item limits preserve single-item shape.
- [x] Update persists new bytes and explicit logout persists deletion across processes. Duplicate and concurrent adds keep the existing value. Legacy duplicates remain visible without cleanup. Different access groups, services and accounts stay isolated.
- [x] The PlayCover build produces an app containing the patched framework, with provenance linking the embedded binary to the fixed source and patch. Report any dependency or build gap and preserve isolated evidence and artifacts in the ignored build directory.

## Risks

Existing duplicate rows can still make Firebase’s shared-access-group reader reject a match. Retain those rows and verify the observable behavior. Link local build instructions and evidence through the [development index](../../../README.md).

## Result

Kotone built the unsigned Release app using the patched PlayTools source. The embedded binary retains the source build’s Mach-O UUID and executable text after Catalyst conversion. Independent processes passed the synthetic storage matrix against the 3.1.0 and 4.0 prerelease controls. The first nested build inherited app target settings and failed to build a Swift package resource bundle. The build phase now isolates the child Xcode environment, and the rerun succeeded. See the [verification report](../../../research/playchain-login/2026-12-19-isolated-verification.md) for commands, results and artifact checksums.
