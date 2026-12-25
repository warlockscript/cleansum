#!/usr/bin/env bash
#  CleanSum - macOS release build (run it on a Mac)
#    scripts/build_macos.sh        tests, builds CleanSum.app, starts it and checks every page
#    scripts/build_macos.sh dmg    ...and makes installer-output/CleanSum-<version>-<cpu>.dmg
#
#  Needs Python 3.11 or newer from python.org or Homebrew. The app is built for
#  the processor of this Mac. It is signed ad hoc, which is enough for this Mac;
#  for other people set SIGN_ID="Developer ID Application: ..." and notarize the
#  .dmg with: xcrun notarytool submit <file> --wait
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"
[ "$(uname)" = Darwin ] || fail "This script only works on macOS."

prepare macos
APP="$ROOT/dist-macos/CleanSum.app"
if [ -n "${SIGN_ID:-}" ]; then
    codesign --force --deep --options runtime --timestamp --entitlements packaging/macos.entitlements -s "$SIGN_ID" "$APP" || fail "Signing failed."
fi
check "$APP/Contents/MacOS/CleanSum" "$ROOT/build/shots-macos" env
[ "${1:-}" = dmg ] || { echo "BUILD OK: $APP"; exit 0; }

OUT="$ROOT/installer-output"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$OUT"
cp -R "$APP" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
DMG="$OUT/CleanSum-$VERSION-$(uname -m).dmg"
hdiutil create -volname "CleanSum $VERSION" -srcfolder "$STAGE" -ov -format UDZO "$DMG" >/dev/null || fail "hdiutil failed."
echo "Disk image: $DMG"
echo "BUILD OK"
