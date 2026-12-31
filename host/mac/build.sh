#!/bin/sh
set -eu
app=bin/Bloodnes.app/Contents
mkdir -p "$app/MacOS" "$app/Resources"
cp tools/video.py "$app/Resources/"
swiftc -parse-as-library -O host/mac/*.swift -o "$app/MacOS/Library"
cp host/mac/Info.plist "$app/"
cp bin/bloodnes "$app/MacOS/bloodnes"
codesign --force --sign - bin/Bloodnes.app
