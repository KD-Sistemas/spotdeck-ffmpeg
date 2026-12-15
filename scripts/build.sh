#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C TZ=UTC
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TARGET="${1:?Informe o alvo}"
SOURCES="${2:-$ROOT/sources}"
SOURCES="$(cd "$SOURCES" && pwd)"
WORK="$ROOT/work/$TARGET"
OUT="$ROOT/dist/$TARGET"
PREFIX="$WORK/prefix"
JOBS="${JOBS:-$(getconf _NPROCESSORS_ONLN)}"
VERSION="$(cat "$ROOT/VERSION")"
[[ "$VERSION" =~ ^v[0-9]+\.[0-9]+\.[0-9]+-sd\.[0-9]+$ ]]
HOST_ARGS=()
FF_TARGET=()
CROSS=''
EXE=''
case "$TARGET" in
  darwin-arm64|darwin-x64)
    [[ "$(uname -s)" == Darwin ]]
    ARCH=arm64; OPENSSL_TARGET=darwin64-arm64-cc
    if [[ "$TARGET" == darwin-x64 ]]; then ARCH=x86_64; OPENSSL_TARGET=darwin64-x86_64-cc; fi
    [[ "$(uname -m)" == "$ARCH" ]]
    export CC=clang CXX=clang++ AR=ar RANLIB=ranlib STRIP=strip MACOSX_DEPLOYMENT_TARGET=11.0
    export CFLAGS="-O2 -arch $ARCH -mmacosx-version-min=11.0" LDFLAGS="-arch $ARCH -mmacosx-version-min=11.0"
    ;;
  linux-x64)
    [[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]]
    export CC=gcc CXX=g++ AR=ar RANLIB=ranlib STRIP=strip CFLAGS='-O2 -fPIC' LDFLAGS=''
    OPENSSL_TARGET=linux-x86_64
    ;;
  win32-x64|win32-ia32)
    [[ "$(uname -s)" == Linux && "$(uname -m)" == x86_64 ]]
    TRIPLET=x86_64-w64-mingw32; ARCH=x86_64; OPENSSL_TARGET=mingw64
    if [[ "$TARGET" == win32-ia32 ]]; then TRIPLET=i686-w64-mingw32; ARCH=x86; OPENSSL_TARGET=mingw; fi
    CROSS="$TRIPLET-"; EXE=.exe
    export CC="${CROSS}gcc" CXX="${CROSS}g++" AR="${CROSS}ar" RANLIB="${CROSS}ranlib" STRIP="${CROSS}strip"
    export CFLAGS='-O2' LDFLAGS='-static -static-libgcc'
    HOST_ARGS=("--host=$TRIPLET")
    FF_TARGET=(--enable-cross-compile --target-os=mingw32 "--arch=$ARCH" "--cross-prefix=$CROSS")
    ;;
  *) echo "Alvo inválido: $TARGET" >&2; exit 2;;
esac
python3 "$ROOT/scripts/sources.py" verify "$SOURCES"
[[ ! -e "$WORK" && ! -e "$OUT" ]] || { echo "Remova os diretórios de trabalho e saída deste alvo antes de recompilar." >&2; exit 2; }
mkdir -p "$WORK/src" "$PREFIX" "$OUT/licenses" "$OUT/reports"
export PKG_CONFIG_PATH='' PKG_CONFIG_LIBDIR="$PREFIX/lib/pkgconfig:$PREFIX/share/pkgconfig"
unset PKG_CONFIG_SYSROOT_DIR
PKG_CONFIG="$(command -v pkg-config)"
export PKG_CONFIG
export CPPFLAGS="-I$PREFIX/include" LDFLAGS="$LDFLAGS -L$PREFIX/lib"
export ZERO_AR_DATE=1
collect_failure() {
  local status="$?" name
  if [[ "$status" -ne 0 ]]; then
    if [[ -f "$OUT/reports/opus-link.txt" ]]; then tail -n 40 "$OUT/reports/opus-link.txt" >&2 || true; fi
    for name in ogg vorbis opus lame zlib openssl ffmpeg; do
      if [[ -f "$WORK/src/$name/config.log" ]]; then cp "$WORK/src/$name/config.log" "$OUT/reports/$name-config.log" || true; fi
    done
    if [[ -f "$WORK/src/ffmpeg/ffbuild/config.log" ]]; then cp "$WORK/src/ffmpeg/ffbuild/config.log" "$OUT/reports/ffmpeg-config.log" || true; fi
  fi
}
trap collect_failure EXIT
python3 - "$ROOT/config/sources.json" "$SOURCES" "$WORK/src" <<'PY'
import json, pathlib, subprocess, sys
spec = json.load(open(sys.argv[1]))
for name, item in spec.items():
    target = pathlib.Path(sys.argv[3]) / name
    target.mkdir()
    subprocess.run(['tar', '-xf', str(pathlib.Path(sys.argv[2]) / item['file']), '--strip-components=1', '-C', str(target)], check=True)
PY
{
  uname -a
  "$CC" --version
  "$AR" --version 2>&1 || true
  make --version
  nasm -v
  pkg-config --version
  if [[ "$(uname -s)" == Darwin ]]; then xcodebuild -version; xcrun --show-sdk-version; fi
  if [[ "$(uname -s)" == Linux ]]; then ldd --version; dpkg-query -W; fi
} > "$OUT/reports/toolchain.txt" 2>&1
build_autotools() (
  name="$1"; shift
  cd "$WORK/src/$name"
  if [[ "$name" == vorbis && "$TARGET" == darwin-* ]]; then
    python3 - <<'PATCH'
from pathlib import Path
file = Path('configure')
text = file.read_text()
flag = '-force_cpusubtype_ALL'
if flag not in text:
    raise RuntimeError('Receita Vorbis divergente: revisar correção do linker Darwin')
file.write_text(text.replace(flag, ''))
PATCH
  fi
  if [[ "$name" == lame ]]; then
    config_dir="${SPOTDECK_GNU_CONFIG_DIR:-$(automake --print-libdir)}"
    while IFS= read -r -d '' file; do
      cp "$config_dir/$(basename "$file")" "$file"
    done < <(find . -type f \( -name config.guess -o -name config.sub \) -print0)
    mkdir -p "$OUT/reports/gnu-config"
    cp "$config_dir/config.guess" "$config_dir/config.sub" "$OUT/reports/gnu-config/"
    export CFLAGS="$CFLAGS -Wno-error=implicit-function-declaration"
  fi
  ./configure --prefix="$PREFIX" --libdir="$PREFIX/lib" --disable-shared --enable-static ${HOST_ARGS[@]+"${HOST_ARGS[@]}"} "$@"
  make -j"$JOBS"
  make install
  cp config.log "$OUT/reports/$name-config.log"
  if [[ -f config.status ]]; then cp config.status "$OUT/reports/$name-config.status"; fi
)
if [[ -n "$CROSS" ]]; then
  SSP_ARCHIVE="$("$CC" -print-file-name=libssp.a)"
  [[ -f "$SSP_ARCHIVE" ]] || { echo "Runtime estático libssp.a não encontrado no MinGW: $SSP_ARCHIVE" >&2; exit 1; }
  printf '%s\n' "$SSP_ARCHIVE" > "$OUT/reports/mingw-libssp.txt"
  "${CROSS}nm" -g --defined-only "$SSP_ARCHIVE" > "$OUT/reports/mingw-libssp-symbols.txt"
  for symbol in __memcpy_chk __memset_chk; do
    grep -Eq "[[:space:]]_?${symbol}$" "$OUT/reports/mingw-libssp-symbols.txt" || { echo "Símbolo ausente em libssp.a: $symbol" >&2; exit 1; }
  done
fi
build_autotools opus --disable-doc --disable-extra-programs
if [[ -n "$CROSS" ]]; then
  python3 - "$PREFIX/lib/pkgconfig/opus.pc" <<'PYCODE'
from pathlib import Path
import sys
file = Path(sys.argv[1])
lines = file.read_text().splitlines()
indices = [i for i, line in enumerate(lines) if line.startswith('Libs.private:')]
if len(indices) != 1:
    raise RuntimeError('Metadados Opus divergentes: revisar Libs.private')
i = indices[0]
if '-lssp' not in lines[i].split():
    lines[i] += ' -lssp'
file.write_text('\n'.join(lines) + '\n')
PYCODE
  cp "$PREFIX/lib/pkgconfig/opus.pc" "$OUT/reports/opus.pc"
fi
(
  cd "$WORK"
  "$PKG_CONFIG" --static --print-errors --exists opus
  "$PKG_CONFIG" --modversion opus
  "$PKG_CONFIG" --static --cflags --libs opus
  read -r -a opus_cflags <<< "$("$PKG_CONFIG" --static --cflags opus)"
  read -r -a opus_libs <<< "$("$PKG_CONFIG" --static --libs opus)"
  cat > opus-link.c <<'C'
#include <opus_multistream.h>
int main(void) {
    int error, streams, coupled;
    unsigned char mapping[2] = {0, 1};
    OpusMSEncoder *encoder = opus_multistream_surround_encoder_create(48000, 2, 0, &streams, &coupled, mapping, OPUS_APPLICATION_AUDIO, &error);
    OpusMSDecoder *decoder = opus_multistream_decoder_create(48000, 2, 1, 1, mapping, &error);
    if (encoder) opus_multistream_encoder_destroy(encoder);
    if (decoder) opus_multistream_decoder_destroy(decoder);
    return 0;
}
C
  "$CC" $CPPFLAGS $CFLAGS "${opus_cflags[@]}" opus-link.c $LDFLAGS "${opus_libs[@]}" -o "opus-link$EXE"
) > "$OUT/reports/opus-link.txt" 2>&1
build_autotools ogg
build_autotools vorbis
build_autotools lame --disable-frontend --disable-nasm
(
  cd "$WORK/src/zlib"
  if [[ -n "$CROSS" ]]; then
    make -f win32/Makefile.gcc -j"$JOBS" PREFIX="$CROSS" libz.a
    mkdir -p "$PREFIX/include" "$PREFIX/lib/pkgconfig"
    cp zlib.h zconf.h "$PREFIX/include/"
    cp libz.a "$PREFIX/lib/"
    printf 'prefix=%s\nlibdir=${prefix}/lib\nincludedir=${prefix}/include\nName: zlib\nDescription: zlib\nVersion: 1.3.2\nLibs: -L${libdir} -lz\nCflags: -I${includedir}\n' "$PREFIX" > "$PREFIX/lib/pkgconfig/zlib.pc"
  else
    ./configure --prefix="$PREFIX" --static
    make -j"$JOBS"
    make install
  fi
)
(
  cd "$WORK/src/openssl"
  OPENSSL_FLAGS=("$OPENSSL_TARGET" "--prefix=$PREFIX" --libdir=lib --openssldir=/etc/ssl no-shared no-module no-dso no-tests)
  if [[ -n "$CROSS" ]]; then
    unset CC CXX AR RANLIB STRIP
    OPENSSL_FLAGS+=("--cross-compile-prefix=$CROSS")
  fi
  perl ./Configure "${OPENSSL_FLAGS[@]}"
  make -j"$JOBS" build_libs
  make install_dev
  cp configdata.pm "$OUT/reports/openssl-configdata.pm"
)
(
  cd "$WORK/src/ffmpeg"
  FLAGS=("--prefix=$PREFIX" --disable-autodetect --disable-gpl --disable-nonfree --enable-version3 --disable-shared --enable-static --disable-ffplay --disable-ffprobe --disable-doc --enable-network --enable-libmp3lame --enable-libopus --enable-libvorbis --enable-openssl --enable-zlib "--pkg-config=$PKG_CONFIG" --pkg-config-flags=--static "--extra-cflags=$CPPFLAGS $CFLAGS" "--extra-ldflags=$LDFLAGS" "--cc=$CC" "--ar=$AR" "--ranlib=$RANLIB" "--strip=$STRIP" "--extra-version=spotdeck-${VERSION##*-sd.}")
  if [[ -n "$CROSS" ]]; then FLAGS+=(--enable-w32threads); else FLAGS+=(--enable-pthreads); fi
  if ! ./configure "${FLAGS[@]}" ${FF_TARGET[@]+"${FF_TARGET[@]}"}; then
    if [[ -f ffbuild/config.log ]]; then tail -n 100 ffbuild/config.log >&2; fi
    exit 1
  fi
  make -j"$JOBS" "ffmpeg$EXE"
  cp "ffmpeg$EXE" "$OUT/ffmpeg$EXE"
  "$STRIP" "$OUT/ffmpeg$EXE"
  cp config.h config_components.h ffbuild/config.mak ffbuild/config.log "$OUT/reports/"
  printf '%s\n' "${FLAGS[@]}" ${FF_TARGET[@]+"${FF_TARGET[@]}"} > "$OUT/reports/configure-arguments.txt"
)
if [[ "$TARGET" == darwin-* ]]; then codesign --force --sign - "$OUT/ffmpeg"; otool -L "$OUT/ffmpeg" > "$OUT/reports/linked-libraries.txt"; codesign --verify --strict "$OUT/ffmpeg"; elif [[ "$TARGET" == win32-* ]]; then "${CROSS}objdump" -p "$OUT/ffmpeg.exe" > "$OUT/reports/linked-libraries.txt"; else ldd "$OUT/ffmpeg" > "$OUT/reports/linked-libraries.txt"; readelf --version-info "$OUT/ffmpeg" > "$OUT/reports/symbol-versions.txt"; fi
for name in ffmpeg lame ogg vorbis opus openssl zlib; do
  mkdir -p "$OUT/licenses/$name"
  find "$WORK/src/$name" -maxdepth 1 -type f \( -iname 'copying*' -o -iname 'license*' -o -iname 'notice*' -o -iname 'copyright*' -o -iname 'patents*' -o -iname 'readme*' \) -exec cp {} "$OUT/licenses/$name/" \;
  [[ -n "$(ls -A "$OUT/licenses/$name")" ]]
done
cp "$WORK/src/zlib/zlib.h" "$OUT/licenses/zlib/"
cp "$ROOT/docs/LICENCIAMENTO.md" "$OUT/licenses/LEIA-ME.md"
cp "$SOURCES/sources-verified.json" "$OUT/reports/"
cp "$ROOT/VERSION" "$OUT/"
if [[ -f "$ROOT/build-commit.txt" ]]; then cp "$ROOT/build-commit.txt" "$OUT/reports/build-commit.txt"; else git -C "$ROOT" rev-parse HEAD > "$OUT/reports/build-commit.txt"; fi
if [[ "$TARGET" != win32-* ]]; then python3 "$ROOT/scripts/verify.py" "$TARGET" "$OUT"; fi
