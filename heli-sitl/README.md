# LibrePilot helicopter SITL

For interactive flight with GCS injecting sensors, run **Start-Live.cmd**. See the [3D flight guide](live/README.md) for dependencies, controls, routing and test results. The scripted comparison below uses a separate, older direct feedback path.

## Scripted comparison

Run **Start-LibrePilot.cmd** from the Windows project directory, or use `wsl.exe -d Ubuntu -- bash lp/launch.sh`. Choose **Flight data**. A scripted Blade 360 flight starts automatically. The helicopter lifts off at 18 s, rolls at 21 s and pitches at 23 s. After 27 simulated seconds the firmware exits and GCS stays open. Close GCS before launching again. The simulation uses a temporary settings directory. No transmitter, flight controller or X-Plane is needed. The app is a Linux source build displayed on Windows via WSLg. There is no native Windows installation.

## Scope

This is a test of attitude control. The two firmwares use the same Rotorflight Blade 360 dynamics and 250 µs integration interval. Rotorflight was run with mixer outputs and its stock angle-mode schedule. LibrePilot runs the actual simposix Stabilized1 attitude and AxisLock loops with ideal quaternion and body-rate feedback. Its new local UDP interface uses 9015, separate from UAVTalk on 9000. Set LP_HELI_SITL=1 only for simulation. This selects simulated arming, model feedback and a 2 ms inner loop and 8 ms outer loop. The GCS profile selects UDP loopback. Regular simposix UDP ports in this fork bind only to loopback.

For a 30% roll pulse at 21–22 s and forward pitch at 23–24 s, LibrePilot sends normalized ActuatorDesired roll, pitch and yaw directly to the physics model. It replays Rotorflight throttle and collective as 100 ms sample-and-hold inputs. This bypasses the physical swashplate and governor. Setpoint shaping, default gains, controller sample rates and input conventions differ. Only the two stabilization loops are synchronised to model time. The rest of simposix uses host time. The comparison does not test the onboard estimator, GPS, rescue or a T-Rex 600E.

## Recorded comparison

Both runs used 10 Hz samples for the table. Peaks use absolute angles over the two seconds starting at each input. The initial asynchronous trial was excluded because the integral and derivative terms used host time.

| Measurement | Rotorflight | LibrePilot |
|---|---:|---:|
| Peak roll | 16.25° | 14.93° |
| Roll at 23 s | −0.20° | +5.32° |
| Peak pitch | 16.24° | 16.89° |
| Pitch at 25.5 s | −0.28° | +1.86° |
| Height at 24 s | 4.84 m | 4.69 m |

Rotorflight passed the stock hover check. In this run LibrePilot exceeded the 3° roll recovery threshold. This is a baseline for tuning, not evidence of an intrinsic deficiency. GCS received 468 attitude messages in the offscreen verification run and firmware status was connected throughout 18–27 s. The simulator did not supply all requested objects. GCS logged 42 failed transactions during initial retrieval including hardware settings, receiver and radio metadata. Some system health SVG elements and a legacy telemetry monitor configuration produced warnings. The non-OSG build uses the PFD and object browser in place of a 3D model. Terrain, video, physical connections and interactive flying have not been tested.

## Rebuild in Ubuntu 24.04 x86-64

Check out glenneaux/LibrePilot branch heli-sitl at ~/lp-sitl. Use GCC 13, Make, Git, Python 3.12 and Qt 5.15.13. Install build-essential, qtbase5-dev, qtbase5-private-dev, qt5-qmake, qttools5-dev-tools, qtdeclarative5-dev, qtscript5-dev, qtmultimedia5-dev, libqt5svg5-dev, libqt5serialport5-dev, libqt5sql5-sqlite, libudev-dev, libusb-1.0-0-dev, qml-module-qtquick2, qml-module-qtquick-controls, qml-module-qtquick-layouts and qml-module-qtgraphicaleffects. SDL 1.2 and QML XML dependencies were extracted locally because an unrelated Mesa package was unavailable.

From the Windows project directory in Ubuntu, with the two Rotorflight repositories already built as described in SITL.md, run the following. On a new machine copy the contents of the fork's heli-sitl directory to the project as lp/ first.

```bash
project=$PWD
cd ~/lp-sitl
mkdir -p build/{sdl,qml}
(cd build/sdl && apt-get download libsdl1.2-dev libsdl1.2debian && for pkg in *.deb; do dpkg-deb -x "$pkg" .; done)
(cd build/qml && apt-get download qml-module-qtquick-xmllistmodel libqt5xmlpatterns5 && for pkg in *.deb; do dpkg-deb -x "$pkg" .; done)
make -j5 simposix PYTHON=python3 ARM_GCC_VERSION_CHECK_TEMPLATE=
make gcs_qmake PYTHON=python3 GCS_WITH_OSG=0
bash "$project/lp/build-gcs.sh"
cd "$project"
python3 rotorflight-sim/heli/heli_bridge.py rotorflight-firmware/obj/main/rotorflight_SITL.elf --controls mixer --seconds 34 --check --log lp/rf.csv > lp/rf.log
QT_QPA_PLATFORM=offscreen bash lp/launch.sh
```

The native target has no ARM compiler dependency. The empty version check applies only to this native build. Use Rotorflight firmware 7bb049af2a82cd263b955766471e2cd72370013b and simulator 8a7597f75f58645ad34b3b69ce5027a82fbfa937. Each launch writes a new run directory containing flight.csv, flight.log, gcs.log and report.txt.
