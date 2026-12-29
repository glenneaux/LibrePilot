// SPDX-License-Identifier: GPL-3.0-or-later
// simposix only. Local model truth and normalized actuator interface.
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

extern void heliSimInnerStep(void);
extern void heliSimOuterStep(void);

bool heliSimEnabled(void)
{
    const char *flag = getenv("LP_HELI_SITL");
    return flag && !strcmp(flag, "1");
}

static void heliTask(void *arg)
{
    (void)arg;
    struct sockaddr_in addr = { .sin_family = AF_INET, .sin_port = htons(9015),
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
    FlightModeSettingsArmingSet(&simArm);
    unsigned count = 0;
    for (;;) {
        float f[21];
        socklen_t len = sizeof(addr);
        if (recvfrom(fd, f, sizeof(f), MSG_DONTWAIT, (struct sockaddr *)&addr, &len) != 20*sizeof(float)) {
            vTaskDelay(1);
            continue;
        }
        // NED, FRD, scalar-first quaternion, degrees and degrees/second.
        AttitudeStateData a = { .q1=f[1], .q2=f[2], .q3=f[3], .q4=f[4],
            .Roll=f[5], .Pitch=f[6], .Yaw=f[7], .NavYaw=f[7] };
        GyroStateData g = { .x=f[8], .y=f[9], .z=f[10] };
        if (count++ % 10 == 0) {
            ManualControlCommandData cmd = { .Connected=MANUALCONTROLCOMMAND_CONNECTED_TRUE,
                .Roll=f[17], .Pitch=f[18], .Throttle=f[19], .Thrust=f[19], .Collective=f[19] };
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
            stats.Status, stats.RxDataRate};
        sendto(fd, reply, sizeof(reply), MSG_DONTWAIT, (struct sockaddr *)&addr, len);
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
