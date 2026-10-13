# Single-leg CAD and bench design implementation plan

**Goal:** Deliver an inspectable three-axis leg CAD package, actuator decision,
load calculations, bench design and staged procurement list for a first physical
Fly re-embodiment prototype. The user has approved this direction and requested
the artifacts; execute in this session without purchasing or energizing hardware.

**Architecture:** Keep mechanical design and its reproducible CAD environment in
`hardware/single_leg_v0/`, separate from the existing biological simulator. Use
vendor dimensions/models for proprietary interfaces and explicit design targets
for custom parts. Export STEP/STL plus human-readable drawings and previews.

**Scope:** Three independent axes, external power/computation, fixed single-leg
bench, measured position/current/temperature and external foot force. Preserve
the existing 18-joint configuration as a historical proposal rather than silently
changing its calibration. No claim of physical fit, fatigue life or acceptance.

- [x] Verify actuator specs and proprietary mounting geometry from official sources.
- [x] Select geometry and calculate neutral/extended static torques with assumptions.
- [x] Build parameterized leg and bench CAD; export parts, assembly and previews.
- [x] Check solid validity, dimensions, mounting interfaces and modeled collisions.
- [x] Write Chinese assembly, test, wiring and staged procurement documents.
- [x] Independently review dimensions/BOM/claims and run CAD plus repository checks.

Review focus: servo axis datum and connector clearance; screw engagement and
idler support; static load versus continuous torque and leg self-weight; gravity
load direction on a fixed bench; power isolation and manually reset actuator
enable. CAD collision checks cover modeled rigid geometry only, not wires,
deflection, friction or actual fits.
