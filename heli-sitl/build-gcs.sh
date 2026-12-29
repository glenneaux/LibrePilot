#!/bin/bash
set -eu
cd ~/lp-sitl
export CPLUS_INCLUDE_PATH="$PWD/build/sdl/usr/include"
export LIBRARY_PATH="$PWD/build/sdl/usr/lib/x86_64-linux-gnu"
export LD_LIBRARY_PATH="$LIBRARY_PATH"
export UAVOBJGENERATOR="$PWD/build/uavobjgenerator/uavobjgenerator"
make -C build/librepilot-gcs_release -j6 -k >gbuild2.log 2>&1
