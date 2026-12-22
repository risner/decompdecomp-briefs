#!/bin/bash
# Brief 04: Clang and lld 5.0.2 as native arm64 Mac programs, from LLVM's own source of that release.
# Usage: build-clang-5.0.2-arm64.sh WORK_FOLDER   (needs Xcode's command line tools, ninja and uv)
# Writes WORK_FOLDER/clang-5.0.2-macos-arm64.tar.xz
set -euo pipefail
mkdir -p "$1" && cd "$1"
name=clang-5.0.2-macos-arm64

get() {
    [ -f "$1-5.0.2.src.tar.xz" ] || curl -fsSLO "https://releases.llvm.org/5.0.2/$1-5.0.2.src.tar.xz"
    echo "$2  $1-5.0.2.src.tar.xz" | shasum -a 256 -c -
}
get llvm d522eda97835a9c75f0b88ddc81437e5edbb87dc2740686cb8647763855c2b3c
get cfe fa9ce9724abdb68f166deea0af1f71ca0dfa9af8f7e1261f2cae63c280282800
get lld 46456d72ec411c6d5327ad3fea1358296f0dfe508caf1fa63ce4184f652e07aa

rm -rf source build "$name"
mkdir -p source/tools/clang source/tools/lld
tar xJf llvm-5.0.2.src.tar.xz -C source --strip-components 1
tar xJf cfe-5.0.2.src.tar.xz -C source/tools/clang --strip-components 1
tar xJf lld-5.0.2.src.tar.xz -C source/tools/lld --strip-components 1

# The only change: this header's include guard is also the one of the Mac's own regex.h, which was then left out
sed -i '' 's/_REGEX_H_/LLVM_REGEX_IMPL_H/' source/lib/Support/regex_impl.h
grep -q LLVM_REGEX_IMPL_H source/lib/Support/regex_impl.h

# (CMake 4 refuses this source. macOS 12 is the oldest the app runs on)
uvx --from 'cmake==3.27.9' cmake -G Ninja -S source -B build -DCMAKE_BUILD_TYPE=Release -DLLVM_TARGETS_TO_BUILD=X86 \
    -DCMAKE_OSX_ARCHITECTURES=arm64 -DCMAKE_OSX_DEPLOYMENT_TARGET=12.0 -DLLVM_INCLUDE_TESTS=OFF \
    -DLLVM_INCLUDE_EXAMPLES=OFF -DCLANG_INCLUDE_TESTS=OFF -DLLVM_ENABLE_ZLIB=OFF -DLLVM_ENABLE_TERMINFO=OFF \
    -DLLVM_ENABLE_LIBXML2=OFF -DCLANG_ENABLE_ARCMT=OFF -DCLANG_ENABLE_STATIC_ANALYZER=OFF > cmake.log
ninja -C build clang lld > ninja.log

mkdir -p "$name/bin" "$name/lib"
cp build/bin/clang-5.0 "$name/bin/clang"
cp build/bin/lld "$name/bin/ld.lld"
cp -R build/lib/clang "$name/lib/"
cp source/LICENSE.TXT "$name/"
strip -x "$name/bin/clang" "$name/bin/ld.lld"
codesign --force --sign - "$name/bin/clang" "$name/bin/ld.lld"
"$name/bin/clang" --version
tar cJf "$name.tar.xz" "$name"
shasum -a 256 "$name.tar.xz"
