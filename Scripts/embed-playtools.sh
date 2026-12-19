#!/bin/zsh
set -euo pipefail

source=$1
frame=$2
rm -rf "$frame"
ditto "$source" "$frame"

echo "Converting to maccatalyst"
vtool -set-build-version maccatalyst 11.0 14.0 -replace -output "$frame/PlayTools" "$frame/PlayTools" || true

for bundle in "$frame"/PlugIns/*.bundle; do
    name=$(basename "$bundle" .bundle)
    if [ "$name" != AKInterface ] && [ -f "$bundle/$name" ]; then
        vtool -set-build-version maccatalyst 11.0 14.0 -replace -output "$bundle/$name" "$bundle/$name" || true
    fi
done

if [ ! -d "$frame/Versions" ]; then
    echo "Rebundling PlayTools as a macOS framework"
    tmp="$(dirname "$frame")/.PlayTools.framework.rebundle"
    rm -rf "$tmp"
    version="$tmp/Versions/A"
    mkdir -p "$version/Resources"
    mv "$frame/PlayTools" "$version/PlayTools"
    mv "$frame/Info.plist" "$version/Resources/Info.plist"

    if [ -d "$frame/Resources" ]; then
        ditto "$frame/Resources" "$version/Resources"
    fi
    for lproj in "$frame"/*.lproj(N); do
        mv "$lproj" "$version/Resources/"
    done
    for directory in Headers Modules PlugIns; do
        if [ -d "$frame/$directory" ]; then
            mv "$frame/$directory" "$version/"
            ln -s "Versions/Current/$directory" "$tmp/$directory"
        fi
    done

    ln -s A "$tmp/Versions/Current"
    ln -s Versions/Current/Resources "$tmp/Resources"
    ln -s Versions/Current/PlayTools "$tmp/PlayTools"
    rm -rf "$frame"
    mv "$tmp" "$frame"
fi
