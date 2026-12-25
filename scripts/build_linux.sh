#!/usr/bin/env bash
#  CleanSum - Linux release build
#    scripts/build_linux.sh            tests, builds, starts the result and checks every page
#    scripts/build_linux.sh package    ...and makes a .deb and a .rpm in installer-output
#
#  Needs python3 with venv, dpkg-deb for the .deb, rpmbuild for the .rpm, and
#  xvfb if there is no screen. The packages carry their own Python and Qt. They
#  run on systems whose glibc is as new as this one's, so build on the oldest
#  system you want to support.
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"

prepare linux
APP="$ROOT/dist-linux/CleanSum"
SCREEN=(env)
if [ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] || [ -n "${CLEANSUM_XVFB:-}" ]; then
    command -v xvfb-run >/dev/null || fail "No screen, and xvfb-run is missing (sudo apt install xvfb)."
    SCREEN=(env -u WAYLAND_DISPLAY QT_QPA_PLATFORM=xcb LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a -s "-screen 0 1400x1000x24")
fi
check "$APP/cleansum" "$ROOT/build/shots-linux" "${SCREEN[@]}"
[ "${1:-}" = package ] || { echo "BUILD OK"; exit 0; }

OUT="$ROOT/installer-output"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$OUT"
TREE="$STAGE/tree"
install -d "$TREE/usr/lib" "$TREE/usr/bin" "$TREE/usr/share/doc/cleansum"
cp -r "$APP" "$TREE/usr/lib/cleansum"
ln -s ../lib/cleansum/cleansum "$TREE/usr/bin/cleansum"
install -Dm644 packaging/cleansum.desktop "$TREE/usr/share/applications/cleansum.desktop"
install -Dm644 packaging/cleansum.xml "$TREE/usr/share/mime/packages/cleansum.xml"
install -Dm644 packaging/cleansum.svg "$TREE/usr/share/icons/hicolor/scalable/apps/cleansum.svg"
install -Dm644 cleansum/icon.png "$TREE/usr/share/icons/hicolor/256x256/apps/cleansum.png"
install -m644 LICENSE THIRD-PARTY-NOTICES.md "$TREE/usr/share/doc/cleansum/"
chmod -R u=rwX,go=rX "$TREE"
GLIBC="$(getconf GNU_LIBC_VERSION | cut -d' ' -f2)"
BY="Master Pro Sounds and Lights Services"
SUMMARY="Mic coverage, phase and feedback planner for live sound"

if command -v dpkg-deb >/dev/null; then
    cp -r "$TREE" "$STAGE/deb"
    install -d "$STAGE/deb/DEBIAN"
    cat > "$STAGE/deb/DEBIAN/control" <<END
Package: cleansum
Version: $VERSION
Architecture: $(dpkg --print-architecture)
Maintainer: ${MAINTAINER:-$BY <noreply@alphabellsystems.com>}
Section: sound
Priority: optional
Homepage: https://cleansum.alphabellsystems.com/
Installed-Size: $(du -sk "$TREE" | cut -f1)
Depends: libc6 (>= $GLIBC), libgl1, libegl1, libfontconfig1, libdbus-1-3, libxkbcommon-x11-0, libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-randr0, libxcb-render-util0, libxcb-shape0, libxcb-xkb1
Recommends: pipewire-bin | pulseaudio-utils | alsa-utils
Description: $SUMMARY
 Shows where choir and stage mics cancel each other, what extra open mics cost
 before feedback, and lists microphones by brand with published figures.
END
    DEB="$OUT/cleansum_${VERSION}_$(dpkg --print-architecture).deb"
    dpkg-deb --root-owner-group -Zxz --build "$STAGE/deb" "$DEB" >/dev/null || fail "dpkg-deb failed."
    echo "Package: $DEB"
else echo "(no dpkg-deb: skipping the .deb)"; fi

if command -v rpmbuild >/dev/null; then
    cat > "$STAGE/cleansum.spec" <<END
Name: cleansum
Version: $VERSION
Release: 1
Summary: $SUMMARY
License: GPL-3.0-only
Vendor: $BY
URL: https://cleansum.alphabellsystems.com/
AutoReqProv: no
Requires: libc.so.6(GLIBC_$GLIBC)(64bit), libGL.so.1()(64bit), libEGL.so.1()(64bit), libfontconfig.so.1()(64bit), libdbus-1.so.3()(64bit)
Requires: libxkbcommon-x11.so.0()(64bit), libxcb-cursor.so.0()(64bit), libxcb-icccm.so.4()(64bit), libxcb-image.so.0()(64bit)
Requires: libxcb-keysyms.so.1()(64bit), libxcb-render-util.so.0()(64bit), libxcb-randr.so.0()(64bit), libxcb-shape.so.0()(64bit), libxcb-xkb.so.1()(64bit)
%define _build_id_links none
%define __os_install_post %{nil}
%define debug_package %{nil}
%description
Shows where choir and stage mics cancel each other, what extra open mics cost
before feedback, and lists microphones by brand with published figures.
%install
cp -a $TREE/. %{buildroot}/
%files
%defattr(-,root,root,-)
/usr/lib/cleansum
/usr/bin/cleansum
/usr/share/applications/cleansum.desktop
/usr/share/mime/packages/cleansum.xml
/usr/share/icons/hicolor/scalable/apps/cleansum.svg
/usr/share/icons/hicolor/256x256/apps/cleansum.png
/usr/share/doc/cleansum
END
    rpmbuild -bb --quiet --define "_topdir $STAGE/rpm" --define "_binary_payload w6.xzdio" --define "_rpmdir $OUT" --define "_rpmfilename %%{NAME}-%%{VERSION}-%%{RELEASE}.%%{ARCH}.rpm" "$STAGE/cleansum.spec" || fail "rpmbuild failed."
    echo "Package: $(ls "$OUT"/cleansum-"$VERSION"-1.*.rpm)"
else echo "(no rpmbuild: skipping the .rpm)"; fi
echo "BUILD OK"
