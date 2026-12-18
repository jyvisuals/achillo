#!/bin/sh
# Xcode Cloud: the web bundle and Capacitor plugin sources aren't in git, so build them before Xcode resolves packages.
set -e
cd "$CI_PRIMARY_REPOSITORY_PATH/app"
export HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_INSTALL_CLEANUP=1
# Network steps get three tries: a brew or npm hiccup on Apple's side shouldn't sink the build.
retry() { n=1; until "$@"; do [ $n -ge 3 ] && return 1; echo "Retry $n: $*"; n=$((n+1)); sleep 15; done; }
command -v node >/dev/null && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 22 ] || retry brew install node
node -v; npm -v
retry npm ci --no-audit --no-fund
node build.js
npx cap sync ios
# Version stays fixed so external testers only need Beta App Review once per version;
# the build number (Xcode Cloud's CI_BUILD_NUMBER) tells releases apart. Bump VERSION on purpose for a big release.
cd "$CI_PRIMARY_REPOSITORY_PATH/app/ios/App"
VERSION="1.2.119"
B="${CI_BUILD_NUMBER:-0}"
sed -i '' "s/MARKETING_VERSION = [^;]*;/MARKETING_VERSION = $VERSION;/; s/CURRENT_PROJECT_VERSION = [^;]*;/CURRENT_PROJECT_VERSION = $B;/" App.xcodeproj/project.pbxproj
V="$VERSION ($B)"
echo "Version $V"
# TestFlight's "What to Test" note comes from app/notes.txt
mkdir -p TestFlight
{ echo "Achilló $V"; cat "$CI_PRIMARY_REPOSITORY_PATH/app/notes.txt" 2>/dev/null; } > TestFlight/WhatToTest.en-US.txt
