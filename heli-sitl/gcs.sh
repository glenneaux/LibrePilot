#!/bin/bash
set -eu
cd "$HOME/lp-sitl"
export LP_HELI_SITL=1
export XDG_CONFIG_HOME="$PWD/build/heli-profile"
export QML2_IMPORT_PATH="$PWD/build/qml/usr/lib/x86_64-linux-gnu/qt5/qml"
export XDG_CACHE_HOME="$PWD/build/heli-cache"
if [[ -n ${LP_LIVE_3D:-} ]]; then
    export XDG_CONFIG_HOME="$PWD/build/live-profile"
    export XDG_CACHE_HOME="$PWD/build/live-cache"
fi
export LD_LIBRARY_PATH="$PWD/build/qml/usr/lib/x86_64-linux-gnu:$PWD/build/sdl/usr/lib/x86_64-linux-gnu:$PWD/build/librepilot-gcs_release/lib/librepilot-gcs:${LD_LIBRARY_PATH:-}"
export QT_QUICK_BACKEND=software
export QML_DISABLE_DISK_CACHE=1
mkdir -p "$XDG_CONFIG_HOME" "$XDG_CACHE_HOME"
sed '2823s/PfdQmlGadget/UAVObjectBrowser/;2825s/Model View/default/;s/<AutoConnect>true/<AutoConnect>false/' ground/gcs/src/share/configurations/default.xml > build/heli.xml
exec build/librepilot-gcs_release/bin/librepilot-gcs -config-file "$PWD/build/heli.xml" "$@"
