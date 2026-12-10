#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export MACOSX_DEPLOYMENT_TARGET="${MACOSX_DEPLOYMENT_TARGET:-11.0}"
cc -O2 '-DVERSION="2.3.1-local"' -o resources/as31 tools/as31/*.c
