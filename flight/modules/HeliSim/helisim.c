// SPDX-License-Identifier: GPL-3.0-or-later
// simposix only. GCS sensor bridge (live) or model truth (legacy replay).
#include "../StateEstimation/inc/stateestimation.h"
#include "CoordinateConversions.h"
#include <accelsensor.h>
#include <accelstate.h>
#include <gyrosensor.h>
#include <barosensor.h>
#include <openpilot.h>
#include <arpa/inet.h>
#include <sys/socket.h>
#include <unistd.h>
#include <stdlib.h>
#include <attitudestate.h>
#include <gyrostate.h>
#include <positionstate.h>
#include <velocitystate.h>
#include <actuatordesired.h>
#include <manualcontrolcommand.h>
#include <flightmodesettings.h>
#include <flightstatus.h>
#include <systemsettings.h>
#include <stabilizationdesired.h>
#include <ratedesired.h>
#include <flighttelemetrystats.h>
#include <string.h>
#include <stabilizationsettingsbank1.h>

extern void heliSimInnerStep(void);
extern void heliSimOuterStep(void);

bool heliSimEnabled(void)
{
    const char *flag = getenv("LP_HELI_SITL");
    return flag && !strcmp(flag, "1");
}

bool heliSimLive(void)
{
    return heliSimEnabled() && getenv("LP_LIVE_3D") != NULL;
}

static void heliTask(void *arg)
{
    (void)arg;
    const bool live = heliSimLive();
    struct sockaddr_in addr = { .sin_family = AF_INET, .sin_port = htons(live ? 9025 : 9015),
                                .sin_addr.s_addr = htonl(INADDR_LOOPBACK) };
    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    if (fd < 0 || bind(fd, (struct sockaddr *)&addr, sizeof(addr))) {
        perror("heli-sitl");
        if (fd >= 0) close(fd);
        vTaskDelete(NULL);
        return;
    }
    SystemSettingsAirframeTypeOptions type = SYSTEMSETTINGS_AIRFRAMETYPE_HELICP;
    SystemSettingsAirframeTypeSet(&type);
    FlightModeSettingsArmingOptions simArm = FLIGHTMODESETTINGS_ARMING_ALWAYSARMED;
    if (live) simArm = FLIGHTMODESETTINGS_ARMING_ALWAYSDISARMED;
    FlightModeSettingsArmingSet(&simArm);
    if (live) {
        // Blade 360 simulation only. Changes are in memory and can be tuned in GCS.
        StabilizationSettingsBank1Data bank;
        StabilizationSettingsBank1Get(&bank);
        bank.RollPI.Kp = bank.PitchPI.Kp = 6.5f;
        bank.RollRatePID.Kp = 0.0026f; bank.PitchRatePID.Kp = 0.006f;
        bank.RollRatePID.Ki = 0.009f; bank.PitchRatePID.Ki = 0.014f;
        bank.RollRatePID.Kd = bank.PitchRatePID.Kd = 0.000003f;
        StabilizationSettingsBank1Set(&bank);
    }
    stateFilter cf = {0};
    if (live) filterCFInitialize(&cf);
    float epoch = -1, previous[15] = {-1};
    unsigned idle = 0;
    unsigned count = 0;
    for (;;) {
        float f[24] = {0};
        socklen_t len = sizeof(addr);
        if (recvfrom(fd, f, sizeof(f), MSG_DONTWAIT, (struct sockaddr *)&addr, &len) != (live ? 23 : 20)*sizeof(float)) {
            if (live && idle++ < 45) usleep(100);
            else vTaskDelay(1);
            continue;
        }
        idle = 0;
        if (live && f[0] == previous[0] && epoch == f[5]) {
            sendto(fd, previous, sizeof(previous), MSG_DONTWAIT, (struct sockaddr *)&addr, len);
            continue;
        }
        // Legacy replay supplies attitude directly. Live uses the onboard estimator.
        AttitudeStateData a = {0};
        if (!live) {
            a = (AttitudeStateData){ .q1=f[1], .q2=f[2], .q3=f[3], .q4=f[4],
                .Roll=f[5], .Pitch=f[6], .Yaw=f[7], .NavYaw=f[7] };
        }
        GyroStateData g = { .x=f[8], .y=f[9], .z=f[10] };
        if (live) {
            if (epoch != f[5]) {
                epoch = f[5];
                cf.init(&cf);
                count = 0;
            }
            GyroSensorData gyro = { .x=g.x, .y=g.y, .z=g.z };
            AccelSensorData accel = { .x=f[1], .y=f[2], .z=f[3] };
            GyroSensorSet(&gyro);
            AccelSensorSet(&accel);
            if (count % 8 == 0) {
                BaroSensorData baro = { .Altitude=f[4] };
                BaroSensorSet(&baro);
            }
            stateEstimation sample = { .gyro={gyro.x,gyro.y,gyro.z},
                .accel={accel.x,accel.y,accel.z}, .updated=SENSORUPDATES_gyro | SENSORUPDATES_accel };
            cf.filter(&cf, &sample);
            if (!(sample.updated & SENSORUPDATES_attitude)) continue;
            memcpy(&a.q1, sample.attitude, sizeof(sample.attitude));
            Quaternion2RPY(sample.attitude, &a.Roll);
            a.NavYaw = a.Yaw;
            AccelStateData acc = { .x=accel.x, .y=accel.y, .z=accel.z };
            AccelStateSet(&acc);
        }
        if (count++ % (live ? 4 : 10) == 0) {
            if (live) {
                FlightModeSettingsArmingOptions mode = f[22] > 0.5f ?
                    FLIGHTMODESETTINGS_ARMING_ALWAYSARMED : FLIGHTMODESETTINGS_ARMING_ALWAYSDISARMED;
                if (mode != simArm) {
                    simArm = mode;
                    FlightModeSettingsArmingSet(&simArm);
                }
            }
            ManualControlCommandData cmd = { .Connected=MANUALCONTROLCOMMAND_CONNECTED_TRUE,
                .Roll=f[17], .Pitch=f[18], .Yaw=f[20], .Throttle=live ? f[21] : f[19], .Thrust=f[19], .Collective=f[19] };
            ManualControlCommandSet(&cmd);
            PositionStateData p = { .North=f[11], .East=f[12], .Down=f[13] };
            VelocityStateData v = { .North=f[14], .East=f[15], .Down=f[16] };
            PositionStateSet(&p);
            VelocityStateSet(&v);
        }
        AttitudeStateSet(&a);
        GyroStateSet(&g);
        heliSimOuterStep();
        heliSimInnerStep();
        FlightTelemetryStatsData stats;
        FlightTelemetryStatsGet(&stats);
        ActuatorDesiredData out;
        FlightStatusData status;
        StabilizationDesiredData set;
        RateDesiredData rate;
        ActuatorDesiredGet(&out);
        FlightStatusGet(&status);
        StabilizationDesiredGet(&set);
        RateDesiredGet(&rate);
        float reply[] = {f[0], out.Roll, out.Pitch, out.Yaw, out.UpdateTime,
            status.Armed, status.ControlChain.Stabilization, set.Roll, set.Pitch, rate.Roll, rate.Pitch,
            stats.Status, stats.RxDataRate, out.Thrust, set.Yaw};
        if (live) {
            reply[12] = a.Roll;
            reply[14] = a.Pitch;
            memcpy(previous, reply, sizeof(previous));
        }
        sendto(fd, reply, live ? sizeof(reply) : 13*sizeof(float), MSG_DONTWAIT, (struct sockaddr *)&addr, len);
    }
}

int32_t HeliSimInitialize(void) { return 0; }
int32_t HeliSimStart(void)
{
    if (heliSimEnabled())
        xTaskCreate(heliTask, "HeliSim", 2048, NULL, tskIDLE_PRIORITY + 1, NULL);
    return 0;
}
MODULE_INITCALL(HeliSimInitialize, HeliSimStart);
