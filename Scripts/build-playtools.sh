#!/bin/bash
set -euo pipefail

scripts=$(cd "$(dirname "$0")" && pwd)
revision=e222ce0e75ad8f89d6f6372ae7bea7a3741cdbbd
archive_sha256=f5da510ec7e3c1501a206a547e62608daea82b91fca491ef01897a619b33222f

mkdir -p "$1"
output=$(cd "$1" && pwd)
work=$(mktemp -d "$output/.build.XXXXXXXX")
trap 'rm -rf "$work"' EXIT

archive="$work/PlayTools.tar.gz"
curl --fail --location --silent --show-error --retry 2 \
    "https://codeload.github.com/PlayCover/PlayTools/tar.gz/$revision" -o "$archive"
printf '%s  %s\n' "$archive_sha256" "$archive" | shasum -a 256 -c -
tar -xzf "$archive" -C "$work"
source="$work/PlayTools-$revision"
patch_dir="$scripts/PlayTools"
patches=(playchain.patch playchain-google-auth.patch unity-fps.patch webview-identity.patch
         paths-isolation.patch maatools.patch appgroup-redirect.patch)
for patch in "${patches[@]}"; do
    git -C "$source" apply "$patch_dir/$patch"
done
test -f "$source/PlayTools/PlayAppGroupRedirection.m"

swiftpm="$source/PlayTools.xcodeproj/project.xcworkspace/xcshareddata/swiftpm"
mkdir -p "$swiftpm"
cp "$patch_dir/swiftpm-lock.json" "$swiftpm/Package.resolved"

# Xcode passes the parent target’s build settings to shell phases as environment variables.
/usr/bin/env -i PATH="$PATH" HOME="$HOME" TMPDIR="$work" \
    DEVELOPER_DIR="${DEVELOPER_DIR:-$(xcode-select -p)}" \
    xcodebuild -project "$source/PlayTools.xcodeproj" -scheme PlayTools \
    -configuration Release -destination 'generic/platform=iOS' \
    -derivedDataPath "$output/DerivedData" -clonedSourcePackagesDirPath "$output/SourcePackages" \
    -disablePackageRepositoryCache -onlyUsePackageVersionsFromResolvedFile -skipPackageUpdates \
    CODE_SIGNING_ALLOWED=NO FASTLANE=1 build

products="$output/DerivedData/Build/Products"
framework="$work/PlayToolsK.framework"
test -f "$products/Release-iphoneos/PlayToolsK.framework/PlayToolsK"
test -f "$products/Release/AKInterface.bundle/Contents/MacOS/AKInterface"
# Preserve the native build products in DerivedData for reuse by CI.
ditto "$products/Release-iphoneos/PlayToolsK.framework" "$framework"
mkdir -p "$framework/PlugIns"
rm -rf "$framework/PlugIns/AKInterface.bundle"
ditto "$products/Release/AKInterface.bundle" "$framework/PlugIns/AKInterface.bundle"

{
    printf 'PlayTools revision %s\n' "$revision"
    printf 'Upstream archive SHA-256 %s\n' "$archive_sha256"
    printf 'MaaTools protocol source: https://github.com/hguandl/PlayTools/tree/6497f811768f7d5780e32c137a6e1162f7b6b4b6 (AGPL-3.0)\n'
    (cd "$patch_dir" && shasum -a 256 "${patches[@]}" swiftpm-lock.json)
    (cd "$framework" && shasum -a 256 PlayToolsK PlugIns/AKInterface.bundle/Contents/MacOS/AKInterface)
} > "$work/PlayTools-build.txt"

rm -rf "$output/PlayToolsK.framework"
mv "$framework" "$output/PlayToolsK.framework"
mv "$work/PlayTools-build.txt" "$output/PlayTools-build.txt"
