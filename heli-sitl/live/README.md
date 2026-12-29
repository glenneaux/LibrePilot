# Interactive Blade 360 SITL

Run **Start-Live.cmd** from the Windows project root. This launches native Linux fw_simposix and the modified LibrePilot GCS under WSLg. The Windows browser opens [the flight range](http://127.0.0.1:8765/). Use one flight tab. Wait for HITL and UAVTalk to connect. Close the live GCS to finish. If the page disconnects after restarting, reload it. Logs go in a fresh lp/live/flight-* folder.

Press Space to start the simulated motor. Allow about 7 seconds to reach 2,000 rpm. Use W/S to raise or lower collective, try 46–48% to lift and trim near 43% with H. H sets a fixed collective and does not hold altitude. The arrows control cyclic and A/D control yaw. The two sticks also work by dragging. P pauses or resumes, R resets the model and estimator, C changes cameras. Scroll to zoom. Losing browser focus while powered pauses the simulation. Click back into the view and resume. Restart the session for a full firmware reboot.

## What runs where

* Python owns the Rotorflight Blade 360 rigid body, rotor, contact physics and virtual sensors. It integrates ten 0.5 ms steps for every fresh controller response. Three.js displays the model pose. Neither the browser nor Python connects directly to the firmware.
* UDP 49000 → 6756 carries X-Plane 9 DATA on loopback to the GCS HITL plugin. Groups 18, 17, 21 and 4 carry display angles, body rates, NED coordinates converted to X-Plane axes and specific force in g. Local group 100 adds the sequence number, roll, pitch, collective, yaw, throttle, motor and reset epoch. This extension and the return packet require this fork.
* GCS converts these to FRD m/s², degrees/s, altitude from negative down, NED position/velocity and pilot channels. It forwards a 23-float little-endian sample to the simposix-only UDP endpoint 9025. Display angles stay in GCS GroundTruth. The firmware publishes GyroSensor, AccelSensor and BaroSensor, runs its complementary filter with the IMU sample and runs the stabilization loops at 200 Hz inner and 100 Hz outer. The ideal calibrated IMU bypasses startup bias calibration. The simulator uses temporary Blade 360 gains and simulated arming.
* A matching 15-float response returns through GCS on 6756 → 49000. It includes ActuatorDesired roll, pitch, yaw and thrust (collective), loop timing, telemetry status and estimated roll/pitch. Lost replies are retried with the same sequence. Firmware caches the last reply. Physics waits for the matching response. GCS also uses UAVTalk on UDP 9020 for telemetry/settings and a separate status/pause/reset socket on 9022.
* This is software-only. The high-rate injection uses a custom UDP link alongside UAVTalk. Navigation uses ideal position and velocity. There is no GPS or barometer fusion test. The throttle ramp, ESC and normalized actuator mapping bypass the hardware mixer and governor. Only the estimator and stabilization steps use the fixed simulation clock. Other firmware tasks run on host time. Actual speed depends on CPU and graphics load. No hardware settings or flight suitability are implied.

## Installation and verification

Follow the [parent build instructions](../README.md) for Ubuntu 24.04, Qt, GCS and native firmware. Copy heli-sitl to lp in the Windows project, placing Start-Live.cmd in the project root. Keep the [Rotorflight simulator](https://github.com/rotorflight/rotorflight-sim/tree/8a7597f75f58645ad34b3b69ce5027a82fbfa937) at rotorflight-sim alongside lp. Only the Python physics model is needed for live flight. Use a WebGL browser, Python 3.12, npm, tar and the following local dependencies. Run from the project root under WSL.

```bash
mkdir -p ~/lp-sitl/build/live
(
  set -e
  cd ~/lp-sitl/build/live
  apt-get download python3-websockets
  dpkg-deb -x python3-websockets*.deb .
  npm pack three@0.160.1 --silent
  tar xzf three-0.160.1.tgz package/build/three.module.min.js package/LICENSE
)
python3 lp/live/live.py --test
```

Tested with python3-websockets 10.4-1. The offscreen test starts its own GCS and firmware. Close other live sessions first. The test adds 30° to the X-Plane display roll only. The normal launcher applies no offset.

| Local integration test | Observed |
|---|---|
| Takeoff and three input pulses over 15 simulated seconds | 1.66 m at 14.72 s and 2,134 rpm |
| Peak absolute roll, pitch, yaw | 9.13°, 8.10°, 26.32° |
| Maximum firmware roll error vs model despite display offset | 0.92° |
| Sampled speed in flight | 0.99–1.01× |
| Pause and reset | Passed, motor off |
| Terminate test GCS with firmware alive | No further steps at sequence 3372 |
| Windows Chrome WebGL check | Rendered helicopter, HITL and UAVTalk connected |

The test exercises the actual Qt plugin and simposix using scripted WebSocket controls. Timing and pulse peaks vary slightly between runs.
