#!/bin/sh
set -eu
app=bin/Bloodnes.app/Contents
mkdir -p "$app/MacOS" "$app/Resources"
cp tools/video.py "$app/Resources/"
swiftc -parse-as-library -O host/mac/*.swift -o "$app/MacOS/Library"
cp host/mac/Info.plist "$app/"
# macOS remembers a file's signature. Rewriting the signed player in place can crash its next launch.
rm -f "$app/MacOS/bloodnes"
cp bin/bloodnes "$app/MacOS/bloodnes"
codesign --force --sign - bin/Bloodnes.app
