#!/bin/bash
set -euo pipefail

if [[ $# != 2 || "$2" != *.zip ]]; then
    echo "Usage: $0 <PlayCover.app or input.zip> <output.zip>" >&2
    exit 2
fi

input=$1
output=$2
[[ "$input" = /* ]] || input="$PWD/$input"
[[ "$output" = /* ]] || output="$PWD/$output"
output_dir=$(cd "$(dirname "$output")" && pwd -P)
output_name=$(basename "$output")
output="$output_dir/$output_name"
if [[ -e "$output" || -L "$output" ]]; then
    echo "Output already exists: $output" >&2
    exit 1
fi

if [[ -d "$input" && "$input" = *.app ]]; then
    input=$(cd "$input" && pwd -P)
    if [[ "$output" = "$input/"* ]]; then
        echo "Keep the output outside the input app: $output" >&2
        exit 1
    fi
elif [[ ! -f "$input" || "$input" != *.zip ]]; then
    echo "Expected a built app or ZIP: $input" >&2
    exit 1
fi

script_dir=$(cd "$(dirname "$0")" && pwd -P)
entitlements="$script_dir/../PlayCover/PlayCoverRelease.entitlements"
work=$(mktemp -d "$output_dir/.playcover-signing.XXXXXXXX")
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM

app="$work/input/PlayCover.app"
if [[ -d "$input" ]]; then
    /usr/bin/ditto "$input" "$app"
else
    /usr/bin/ditto -x -k "$input" "$work/input"
fi

sign() {
    /usr/bin/codesign --force --sign - "$@"
}

verify() {
    /usr/bin/codesign --verify --strict --all-architectures "$@"
}

frameworks="$app/Contents/Frameworks"
playtools="$frameworks/PlayTools.framework"
sparkle="$frameworks/Sparkle.framework"
sign "$playtools/PlugIns/AKInterface.bundle"
sign "$playtools"

# Keep Sparkle's runtime options and entitlements when replacing its signatures.
for item in "$sparkle/Versions/Current/Autoupdate" \
            "$sparkle/Versions/Current/Updater.app" \
            "$sparkle/Versions/Current/XPCServices/Downloader.xpc" \
            "$sparkle/Versions/Current/XPCServices/Installer.xpc" \
            "$sparkle"; do
    sign --options runtime --preserve-metadata=identifier,entitlements "$item"
done

# Xcode can embed signed Swift runtime libraries of its own.
shopt -s nullglob
for item in "$frameworks"/*.dylib; do
    if ! verify "$item"; then
        sign "$item"
    fi
done

# The unsigned local build has no Hardened Runtime flag. Ad hoc libraries lack a Team ID.
sign --entitlements "$entitlements" "$app"

mkdir "$work/archive"
archive="$work/archive/$output_name"
/usr/bin/ditto -c -k --sequesterRsrc --keepParent "$app" "$archive"
/usr/bin/ditto -x -k "$archive" "$work/check"
verified_app="$work/check/PlayCover.app"
verified_frameworks="$verified_app/Contents/Frameworks"
verified_playtools="$verified_frameworks/PlayTools.framework"
verified_sparkle="$verified_frameworks/Sparkle.framework/Versions/Current"

# codesign can validate an executable bundle with its binary missing as a resource bundle.
for executable in "$verified_app/Contents/MacOS/PlayCover" \
                  "$verified_playtools/PlayTools" \
                  "$verified_playtools/PlugIns/AKInterface.bundle/Contents/MacOS/AKInterface" \
                  "$verified_sparkle/Sparkle" \
                  "$verified_sparkle/Autoupdate" \
                  "$verified_sparkle/Updater.app/Contents/MacOS/Updater" \
                  "$verified_sparkle/XPCServices/Downloader.xpc/Contents/MacOS/Downloader" \
                  "$verified_sparkle/XPCServices/Installer.xpc/Contents/MacOS/Installer"; do
    /usr/bin/lipo -verify_arch arm64 "$executable"
done
verify --deep --verbose=2 "$verified_playtools/PlugIns/AKInterface.bundle"
verify --deep --verbose=2 "$verified_playtools"
verify --deep --verbose=2 "$verified_app"

# Publish the verified ZIP atomically and refuse to overwrite any existing output.
ln "$archive" "$output_dir"
printf '%s\n' "$output"
