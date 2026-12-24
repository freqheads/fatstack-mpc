# Rejected initial activity-gate routing

Apply reconstruct.patch to LimiterIsland.h at commit 63734e9 to reconstruct the
initial rejected header and its source hash in build.json. It lets interpolator
pre-ringing bypass the soft clip while the base-rate activity gate is asleep.
The retained initial-screen.json includes the resulting large startup errors.
The corrected prototype always applies the memoryless transfer, which remains
identity below its knee. No failed build was installed on an MPC.
