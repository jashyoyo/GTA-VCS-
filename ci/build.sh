#!/bin/bash
# JASH GTA VCS PortMaster - build script. Runs inside a Debian bookworm arm64
# container (see .github/workflows/build.yml). Bookworm = glibc 2.36, so the
# binary does not need newer glibc symbols than most handheld firmwares have.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
UPSTREAM_COMMIT=8d15d83
WRAPPER_COMMIT=ddf31dc5bfae9acbb6fdcb0366ccf5aa677dbe30
FFMPEG_TAG=n7.1.2
FFMPEG_COMMIT=7003a8c4544b780eb0ab5c02ac4ad89d2132f2a2
WORK=$ROOT/work
OUT=$ROOT/out
JOBS=${JOBS:-$(nproc)}

echo "== packages =="
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq --no-install-recommends \
    ca-certificates git build-essential cmake ninja-build pkg-config xz-utils patchelf zip \
    libsdl2-dev libegl-dev libgles-dev >/dev/null
g++ --version | head -1; cmake --version | head -1; ldd --version | head -1

mkdir -p "$WORK" "$OUT"
cd "$WORK"

echo "== sources =="
[ -d wrapper ] || git clone -q https://github.com/nyakaspeter/glOSports-gtavcs-psp wrapper
git -C wrapper checkout -q "$WRAPPER_COMMIT"
[ -d upstream ] || git clone -q https://github.com/OverkillLabs3/vice-city-stories-recomp upstream
git -C upstream checkout -q -f "$UPSTREAM_COMMIT"
git -C upstream clean -fdq
for p in wrapper/patches/[0-9]*; do
    echo "apply $(basename "$p")"
    case $p in *.xz) xz -dc "$p" | git -C upstream apply;; *) git -C upstream apply "../$p";; esac
done
for p in "$ROOT"/patches/[0-9]*.patch; do
    echo "apply $(basename "$p")"
    git -C upstream apply "$p"
done

echo "== FFmpeg $FFMPEG_TAG (LGPL, built-in codecs only, as upstream's macOS recipe) =="
if [ ! -f /opt/ffmpeg/lib/libavcodec.so.61 ]; then
    [ -d ffmpeg ] || git clone -q --depth 1 --branch "$FFMPEG_TAG" https://github.com/FFmpeg/FFmpeg ffmpeg
    [ "$(git -C ffmpeg rev-parse HEAD)" = "$FFMPEG_COMMIT" ] || { echo "FFmpeg tag moved!"; exit 1; }
    (cd ffmpeg && ./configure --prefix=/opt/ffmpeg --enable-shared --disable-static \
        --disable-gpl --disable-version3 --disable-nonfree --disable-programs --disable-doc \
        --disable-autodetect --disable-avdevice --disable-avfilter --disable-network --enable-pic \
        && make -j"$JOBS" && make install)
fi

echo "== VCSNative (aarch64, GLES2/SDL2, guest-memory window, no PGO) =="
FLAGS="-march=armv8-a -mtune=cortex-a35 -ffp-contract=off -fno-pie"
cmake -S upstream -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DPSPRECOMP_PROFILE=vcs -DPSPRECOMP_VCS_GE_BACKEND=GLES2 \
    -DPSPRECOMP_BUILD_TESTS=OFF -DPSPRECOMP_BUILD_PROFILE_TESTS=OFF \
    -DPSPRECOMP_AOT_ASSUME_NO_WRITE_WATCH=ON -DPSPRECOMP_AOT_PRODUCTION_FASTPATHS=ON \
    -DPSPRECOMP_GENERATED_OPT_LEVEL="${GEN_OPT:-3}" \
    -DCMAKE_LIBRARY_PATH=/opt/ffmpeg/lib \
    -DCMAKE_C_FLAGS="$FLAGS" -DCMAKE_CXX_FLAGS="$FLAGS" -DCMAKE_EXE_LINKER_FLAGS="-no-pie"
ninja -C build -j"$JOBS" VCSNative
BIN=$(find build -name VCSNative -type f -perm -u+x | head -1)
readelf -h "$BIN" | grep -E "Class|Machine"

echo "== package =="
PKG=$OUT/pkg
rm -rf "$PKG" && mkdir -p "$PKG"
cp -a "$ROOT/package/." "$PKG/"
G=$PKG/gtavcs
mkdir -p "$G/libs.aarch64" "$G/licenses"
strip -o "$G/VCSNative" "$BIN"
# copy only the real versioned files (libX.so.MAJOR.MINOR.PATCH), named by their SONAME
for f in /opt/ffmpeg/lib/lib{avcodec,avformat,avutil,swresample,swscale}.so.*.*.*; do
    soname=$(readelf -d "$f" | sed -n 's/.*SONAME.*\[\(.*\)\]/\1/p')
    cp "$f" "$G/libs.aarch64/$soname"
done
strip --strip-unneeded "$G"/libs.aarch64/*
patchelf --set-rpath '$ORIGIN/libs.aarch64' "$G/VCSNative"
for l in "$G"/libs.aarch64/*; do patchelf --set-rpath '$ORIGIN' "$l"; done
cp "$ROOT"/licenses/* "$G/licenses/"
cp "$WORK/ffmpeg/COPYING.LGPLv2.1" "$G/licenses/FFmpeg-COPYING.LGPLv2.1.txt"
chmod +x "$G/VCSNative" "$PKG/JASH GTA VCS.sh"

echo "== compatibility report =="
{
  echo "needed libs:";            readelf -d "$G/VCSNative" | grep NEEDED
  echo "highest GLIBC required:"; objdump -T "$G/VCSNative" "$G"/libs.aarch64/* 2>/dev/null | grep -o 'GLIBC_[0-9.]*' | sort -uV | tail -1
  echo "highest GLIBCXX required:"; objdump -T "$G/VCSNative" | grep -o 'GLIBCXX_[0-9.]*' | sort -uV | tail -1
  echo "built from: upstream $UPSTREAM_COMMIT, wrapper $WRAPPER_COMMIT, FFmpeg $FFMPEG_TAG"
} | tee "$G/BUILD-INFO.txt"
HI=$(objdump -T "$G/VCSNative" "$G"/libs.aarch64/* 2>/dev/null | grep -o 'GLIBC_[0-9.]*' | sort -uV | tail -1)
case $HI in GLIBC_2.3[0-6]|GLIBC_2.2*) ;; *) echo "ERROR: needs $HI, newer than bookworm's 2.36"; exit 1;; esac

(cd "$PKG" && zip -q -r -9 "$OUT/gtavcs-jash-portmaster.zip" .)
ls -la "$OUT"/gtavcs-jash-portmaster.zip
