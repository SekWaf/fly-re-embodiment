# 18-DOF host robot: proposal and simulated hardware boundary

> **2026-10-12 update:** The current physical work item is the
> [SL0-R1 single-leg prototype](../hardware/single_leg_v0/README.md), with actual
> STEP/STL exports, XC330-T288 selection, restricted load calculations, bench
> design and a staged procurement list. The whole-body proposal below remains
> historical; its XL330 choice and nominal calibration are not a manufacturing
> release and have not been silently replaced in the simulator configuration.

**Status: software simulation and preliminary engineering proposal.** No robot
has been purchased, assembled, connected, or actuated. The joint calibration is
nominal (`calibration_measured = false`), not measured. This is sufficient for
software interface testing, not a build release or hardware safety acceptance.
The Mac runs the current prototype; the future Ubuntu/RTX 5090 host stays off
the robot. Nothing in this module opens a device, network socket, or servo SDK.

## Mechanical proposal

Use a 120 × 75 × 35 mm central body (within the requested 10–15 cm body length),
six identical three-axis leg modules, and a tethered first prototype. Legs make
the complete footprint substantially larger than the body: roughly 25–32 cm
depending on pose. The 18-DOF reduction is a robot control abstraction, not an
anatomically complete fly model.

| Element | Proposed value |
|---|---|
| Leg order | LF, LM, LH, RF, RM, RH |
| Per-leg order | coxa yaw, femur pitch, tibia pitch |
| Joint-center link lengths | coxa 25 mm, femur 45 mm, tibia 65 mm |
| Body frame | x forward, y left, z up; SI units and radians |
| Hip positions, mm | left: (45, 30, 0), (0, 37.5, 0), (-45, 30, 0); right mirrored in y |
| Nominal outward leg yaw | left 45°, 90°, 135°; right -45°, -90°, -135° |
| Nominal joint pose | (0, 0.35, -1.55) rad per leg |
| Software limits | coxa [-0.65, 0.65], femur [-0.65, 1.10], tibia [-2.10, -0.10] rad |
| Tethered mass target | ≤650 g, including 324 g of servos |

Manufacturing concept: two 2 mm aluminum or CNC-cut composite body plates,
spacers, and printed PA12/PETG leg brackets; replaceable elastomer feet and cable
strain relief. Design double-supported femur/tibia pivots where packaging allows,
using the servo drawing and proper horns rather than a cantilevered printed shaft.
Use mechanical stops outside the measured software limits, with cable and body
clearance checked through the full range. Hole patterns, fasteners, fits, servo
envelopes, and bracket stress still require CAD and a one-leg prototype. No STL,
STEP, fabrication drawing, or structural validation is claimed here.

For implementation of inverse kinematics, first rotate a desired body-frame foot
point into its hip's outward leg frame. Let `c=0.025`, `f=0.045`, `t=0.065` m,
`rho=hypot(x,y)-c`, and `D=(rho²+z²-f²-t²)/(2*f*t)`. Reject unreachable points
with `abs(D)>1` rather than clipping them. For the negative-knee branch:

```text
q_coxa  = atan2(y, x)
q_tibia = -acos(D)
q_femur = atan2(z, rho) - atan2(t*sin(q_tibia), f+t*cos(q_tibia))
```

Reject `rho<=0`, singular/near-singular poses, joint-limit violations, and
self-collisions. Forward kinematics is
`r=c+f*cos(q_femur)+t*cos(q_femur+q_tibia)`,
`p_leg=(r*cos(q_coxa), r*sin(q_coxa), f*sin(q_femur)+t*sin(q_femur+q_tibia))`.
The proposed neutral gives about 91 mm outward reach and 45 mm height below
the hip. These equations are a specification; IK and collision checking are not
implemented by `hardware.py`.

## Actuator, torque, and power estimate

Candidate: ROBOTIS DYNAMIXEL **XL330-M288-T**. Official specifications list
18 g, 20 × 34 × 26 mm, a 4096-count encoder, TTL half-duplex communication,
3.7–6 V input, and at 5 V: 0.52 N·m stall torque, 1.47 A stall current, and
103 rpm no-load speed. It exposes position/current/voltage/temperature feedback.
Its gears are plastic. These are catalog limits, not a continuous load rating.
[ROBOTIS specification](https://emanual.robotis.com/docs/en/dxl/x/xl330-m288/)

Engineering estimate for a 0.65 kg robot supported by three feet:
`F=0.65*9.81/3=2.13 N`. With a 70 mm pitch-joint lever arm, static torque is
`0.149 N·m`; a provisional 2× dynamic allowance is `0.298 N·m`. The resulting
stall-torque ratios are 3.5 and 1.7, respectively, **not continuous-duty safety
factors**. At full 110 mm pitch-link extension static torque rises to 0.234 N·m,
and the 2× estimate nearly reaches stall. Restrict the working posture and
measure temperature/current and touchdown loads before accepting this servo.
Body collision, lateral loads, gear fatigue, and impact are not in this estimate.

All 18 motors stalled simultaneously imply `18*1.47=26.46 A` or 132 W at 5 V.
Do not route this through the MCU board or USB. Start with an offboard regulated
5 V supply and a separately designed distribution board: main electronic current
limit, fuse, default-off load switch, and six individually protected leg branches.
An initial 12 A system current ceiling and approximately 4 A branch protection
are design targets, to be coordinated against actual connector/wire ratings and
inrush tests. A supply's overload must produce a latched stop, not repeated
brownout/reboot/automatic re-arm. Servo per-axis current and motion profiles must
also be limited in future firmware; the Python simulator does not enforce motor
current or velocity.

For budgeting only, 6–10 A average at 5 V suggests 30–50 W; this is **not a measured
walking load**. A future 2S 1 Ah battery stores about 7.4 Wh; 80% usable energy and
85% conversion efficiency would give roughly 6–10 minutes at that assumed load.
The pack, protected regulator, and connectors add mass, so re-do the torque and
thermal analysis before adding a battery. Never connect 2S directly to a 6 V-max
servo rail. The tethered prototype avoids making battery packaging a first-stage
dependency.

## MCU, sensing, and wiring

Proposed controller: **OpenRB-150**, using its SAMD21 MCU and native DYNAMIXEL
interface. Its documentation gives a 25 × 66 mm board, a maximum 1 Mbps TTL
interface, and a 3 A DYNAMIXEL port power limit. Its USB supply is unsuitable
for dynamic motor power. Therefore the six-leg power distribution bypasses the
board's motor power path; connect the appropriate data and common ground only
through a deliberately designed harness, preventing backfeed.
[OpenRB-150 manual](https://emanual.robotis.com/docs/en/parts/controller/openrb-150/)

Proposed sensors: a 6-axis IMU (e.g. ICM-42688-P breakout), six foot contacts or
force sensors, a regulated-rail current/voltage monitor, and optional front ToF
(e.g. VL53L1X breakout). Servo telemetry supplies joint feedback. These are
component candidates, not a validated sensor stack. The simulator reports
commanded targets, not measured encoder positions or contact forces.
[TDK IMU](https://www.invensense.tdk.com/en-us/products/6-axis/icm-42688-p),
[ST ToF sensor](https://www.st.com/en/imaging-and-photonics-solutions/vl53l1x)

```text
Host USB data -> MCU protocol / local watchdog -> TTL data -> 18 servo IDs
                         |                         |
                         +-> IMU / contacts         +-> shared signal ground

5 V supply -> main fuse/current limit -> independent default-off cutoff
                                         -> fused leg branches -> servo VDD
Physical E-stop -> cutoff latch (independent of host and MCU software)
               -> separate MCU status input
```

A software torque-disable packet is insufficient if the bus, MCU, or host fails.
The physical E-stop must remove actuator energy through an appropriately rated
hardware circuit, and require a deliberate local reset. A separate hardware
watchdog should drop the cutoff enable on MCU failure. Disable-on-reset pins,
logic/actuator power separation, fusing, brownout behavior, and suppression of
back-power paths require circuit review and bench measurement. Removing torque
can collapse the robot; initial tests need a support stand and clear work area.

## Protocol v1 and simulator

`hardware.py` contains `Command`, `HardwareConfig`, `JointCalibration`,
`SimulatedHardware`, command encode/decode, and status encode/decode. It uses
only the Python standard library. `configs/hardware.toml` lists all 18 unique
servo IDs, nominal zeros/signs, ranges, geometry, and a 200 ms watchdog.

Host-to-MCU is exactly one UTF-8 JSON object plus newline, maximum 4096 bytes:

```json
{"sequence":1,"kind":"arm","positions":null,"host_time_s":0.0,"reset_confirmed":false,"version":1}
```

All six fields are mandatory. Kinds: `arm`, `position`, `disarm`, `reset`,
`estop`, `shutdown`. A position frame contains exactly 18 finite radians in
configuration order. Other kinds require `positions:null`. Booleans cannot
stand in for numbers. Unknown fields, duplicate JSON keys, NaN/infinity,
out-of-range joints, unsupported versions, oversized/partial frames, and
duplicate/out-of-order sequences are rejected. A rejected command changes
neither targets nor the accepted sequence and **never refreshes the watchdog**.

Sequences are increasing unsigned 63-bit values for one simulator/MCU lifetime;
resetting a fault does not reset sequence history. `host_time_s` is diagnostic
only. Expiry uses local monotonic receive time, with watchdog checks occurring
before command parsing. Only successful arm and position commands establish or
refresh the deadline. A timeout or broken local clock latches failsafe. E-stop
is also latched. Reset requires a released E-stop input and `reset_confirmed:true`,
and returns to disarmed; a separate arm is then required. Disarm cannot clear a
fault. Shutdown is terminal for the instance. Fault/disarm/shutdown removes the
simulated enable without commanding a new posture.

Status returns `version`, `state`, `positions`, `outputs_enabled`,
`last_sequence`, `local_time_s`, `estop_input`, `fault`, and
`physical_actuation:false`. `positions` are **last commanded targets**. No
measured motion is implied. Rejected frames raise `CommandError`; a future
transport must map that to a bounded error response without retrying motion.
The decoder consumes complete frames; a real serial transport still needs a
bounded incremental receiver that discards oversized records through newline.

```python
from fly_reembodiment.hardware import (
    Command,
    SimulatedHardware,
    encode_command,
    load_hardware_config,
)

config = load_hardware_config("configs/hardware.toml")
mcu = SimulatedHardware(config)  # always starts disarmed
try:
    mcu.receive(encode_command(Command(sequence=1, kind="arm"), config))
    status = mcu.receive(
        encode_command(Command(sequence=2, kind="position", positions=config.neutral), config)
    )
    assert status.physical_actuation is False
finally:
    mcu.shutdown()
```

The simulation is passive: call `tick()` in the control loop to evaluate expiry;
`receive()` and `snapshot()` also evaluate it. It cannot respond while the Python
process is stopped. Real firmware must run the watchdog independently of host
traffic and parser execution. Before physical transport exists, add a boot
session nonce/challenge and a local arm gate so recorded frames from a prior
boot cannot arm a device; the current sequence rule does not prevent replay
across simulator/MCU restarts. This protocol has no cryptographic authentication.

Calibration converts `tick=round(zero_tick+direction*q*4096/(2*pi))`, refusing
wrap/clamp. Nominal zero is 2048, left direction +1 and right -1. Those signs
depend on the actual bracket orientation and must be measured. Feedback can
decode outside the allowed command range for diagnosis.

## Approximate BOM and acceptance stages

Prices checked 2026-10-12 where a source is given; other amounts are engineering
allowances, not vendor quotes. Tax, shipping, tools, host computer, spare parts,
and fabrication iteration are additional.

| Item | Quantity | Estimated USD |
|---|---:|---:|
| XL330-M288-T | 18 | 494.82 at $27.49 each |
| MCU/interface board | 1 | 35–65 allowance |
| Body, leg brackets, horns/bearings, feet, fasteners | set | 80–150 allowance |
| IMU, contacts, rail sensing, optional ToF | set | 40–100 allowance |
| Independent cutoff/E-stop, fuses, distribution, harness | set | 70–140 allowance |
| Current-limited bench motor supply | 1 | 50–100 allowance |
| **Tethered prototype total** | | **about $770–1,050** |

The official US category page listed $27.49 per XL330-M288-T at retrieval;
regional prices, stock, and final checkout can differ.
[ROBOTIS US catalog](https://robotis.us/x-series/)

1. Finish CAD and electrical review. Check every bracket against official
   actuator drawings, cable bend/clearance, frame mass, and protective circuit
   ratings. Do not order eighteen units based solely on this proposal.
2. Build one supported leg. With actuator power disconnected, identify mounting
   geometry and safe clearances. Later, under a separate physical test
   authorization, measure each ID, zero, sign, encoder range, and end-stop
   margin; record dated calibration and only then mark it measured.
3. Validate the real cutoff and firmware on a stand: boot, unplug USB, hang host,
   hang MCU, corrupt/reorder frames, voltage sag, E-stop press/release, reset,
   and shutdown. Measure reaction times, current, temperature, and resulting
   physical state. A Python test result does not satisfy this stage.
4. Calibrate six legs, verify kinematics/limits, and measure a supported neutral
   pose. Progress to low-speed stance and single steps on a clear surface with
   an operator at the E-stop. Accept thermal/load duty cycles and locomotion
   only from measured runs. Neural controller deployment comes after these
   motor and mechanical acceptance stages.
