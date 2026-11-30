# Simulation contract v1.0

## Coordinate system and initial conditions
- Map: 200 × 200 meters; conflict point (100,100).
- x increases east; y increases north. Browser screen y is inverted. Units: meters, m/s, UTC ISO 8601 timestamps. Dashboard may display km/h = m/s × 3.6.

| Vehicle | Start (x,y) | Direction | Normal speed |
|---|---|---|---|
| CAR-01 | (20,100) | EAST | 10 m/s |
| CAR-02 | (100,20) | NORTH | 10 m/s |

Direction enum: NORTH, SOUTH, EAST, WEST. Vehicle status: MOVING, SLOWING, STOPPED. Battery: 0–100 percent. Coordinates finite and inside map; speed finite and nonnegative. At boundary, stop; do not teleport. Reset between test runs (restart/reset Edge and vehicles together to clear sequence tracking). Additional vehicles have separately documented trajectories.

## Timings
| Parameter | Default |
|---|---|
| Movement step | 100 ms |
| Telemetry updates | 500 ms |
| Safety updates | 500 ms |
| Command polling | 200 ms |
| Stale state threshold | 2 s since server receipt |
| Receipt timeout | 5 s from creation |
| Completion timeout | 15 s from creation |

Use elapsed time for movement; do not block motion on HTTP. Keep frequencies fixed during performance comparisons. Sequence increases per vehicle per stream; duplicate/out-of-order samples cannot overwrite newer ones.

## Shared payload
Both position streams use the identical schema defined in api.md. Safety positions drive collision decisions; newest valid sample supplies display state. Python simulator owns motion; Edge owns decisions; dashboard only renders observed state.

## Risk logic
For vehicles approaching on intersecting trajectories, estimate time to conflict = remaining distance along route / positive speed. If both arrival times are within 5 s and differ by less than 2 s, issue SLOW_DOWN to CAR-01 (target 3 m/s). STOP target 0 m/s if needed by the scenario; RESUME target 10 m/s after the other vehicle clears the conflict point. Ignore stale positions, handle zero speed safely and avoid repeated active commands. These are laboratory rules, not certified automotive safety controls.

## Command execution
- STOP: progressively reduce speed to zero.
- SLOW_DOWN: reduce speed to target.
- RESUME: return toward normal speed.
- Send RECEIVED ACK on reception, COMPLETED only when target reached; FAILED on execution error. Deduplicate command_id; do not re-execute retries.
- Member 2 documents acceleration/deceleration implementation before testing; use identical settings in comparative runs.

Independent acceptance: mock API receives valid payloads; both vehicles move along specified paths; commands change actual speed and ACKs reflect execution. Dashboard mock uses exact GET /vehicles and GET /events schemas, not a separate motion model.
