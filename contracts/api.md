# HTTP API contract v1.0

JSON over HTTP; no base path prefix; Content-Type: application/json. Local mock base URL http://127.0.0.1:8000; actual N6 URL in network.md. All endpoints mandatory except WebSocket. Isolated lab only; vehicle ID matching is not authentication. Do not expose publicly.

| Method / path | Response (200) | Traffic |
|---|---|---|
| GET /health | {"status":"ok"} | Management or UE test |
| POST /telemetry | {"accepted":true} | Telemetry |
| POST /safety/position | {"accepted":true} | Safety |
| GET /vehicles/{id}/commands | {"commands":[...]} | Safety |
| POST /commands/{id}/ack | {"accepted":true} | Safety |
| GET /vehicles | {"vehicles":[...]} | Dashboard/management |
| GET /events | {"events":[...]} | Dashboard/management |
| WS /ws/vehicles (optional) | Same snapshot as GET /vehicles | Dashboard/management |

## Position request (both POST streams)
```json
{"vehicle_id":"CAR-01","sequence":12,"timestamp":"2026-12-01T10:00:00Z","x":45.0,"y":100.0,"speed_mps":10.0,"direction":"EAST","battery":85,"status":"MOVING"}
```
All fields required. vehicle_id preconfigured CAR-01 or CAR-02; additional IDs explicitly provisioned. sequence nonnegative integer, increasing per stream; timestamp UTC ISO 8601; x/y numeric in [0,200]; speed finite nonnegative numeric; battery numeric in [0,100]; enums per simulation.md. Duplicate/out-of-order valid samples return accepted=true without overwriting newer state. Track freshness by server receipt of new samples separately for each stream.

## Commands response
```json
{"commands":[{"command_id":"CMD-001","vehicle_id":"CAR-01","action":"SLOW_DOWN","target_speed_mps":3.0,"status":"SENT","created_at":"2026-12-01T10:00:01Z"}]}
```
Empty list if none. command_id unique within a run. action STOP, SLOW_DOWN or RESUME; target speed respectively 0, 3 or 10 m/s by default. Return commands only to assigned vehicle. Mark SENT on dispatch; retain/re-deliver same ID until RECEIVED or expiry. Vehicle deduplicates and retries ACKs when necessary.

## ACK request
```json
{"vehicle_id":"CAR-01","status":"COMPLETED","speed_mps":3.0,"timestamp":"2026-12-01T10:00:03Z"}
```
Required fields shown; optional reason string for FAILED. ACK status RECEIVED, COMPLETED or FAILED. Lifecycle PENDING → SENT → RECEIVED → COMPLETED; FAILED on timeout or error. Terminal states cannot regress. Exact duplicate valid ACKs are idempotent, including retries after later transitions. Wrong vehicle cannot acknowledge. Record creation, first dispatch and first receipt/completion ACK times on Edge clock. Timeout rules in simulation.md.

## Dashboard snapshot
```json
{"vehicles":[{"vehicle_id":"CAR-01","x":45.0,"y":100.0,"speed_mps":3.0,"direction":"EAST","battery":85,"status":"MOVING","safety_active":true,"telemetry_active":true,"last_update":"2026-12-01T10:00:03Z","last_command":{"command_id":"CMD-001","action":"SLOW_DOWN","status":"COMPLETED"}}]}
```
Return only vehicles with observed valid samples; empty list before first sample. last_command null before first command. last_update is server receipt time of newest valid sample used for display. Activity booleans mean recent received stream traffic (2 s threshold), not verified radio/session connectivity. Dashboard marks stale data; interpolation is visual only.

## Events snapshot
```json
{"events":[{"event_id":"EV-001","timestamp":"2026-12-01T10:00:01Z","type":"COLLISION_RISK","vehicle_id":"CAR-01","command_id":"CMD-001","message":"Conflict predicted"}]}
```
Types COLLISION_RISK, COMMAND_CREATED, COMMAND_RECEIVED, COMMAND_COMPLETED, COMMAND_FAILED. command_id nullable. Event timestamps from Edge clock. Return recent events in chronological order, max 100; empty list initially. State in memory, reset on restart.

## Errors and testing
200 successful; 422 malformed/invalid payload; 404 unknown vehicle or command (including command not assigned to requesting vehicle); 409 invalid lifecycle transition. Clients must handle timeouts and non-200 responses. Use FastAPI default validation responses; clients must not depend on error detail wording.

Dashboard: plain HTML/CSS/JS, SVG or Canvas; poll GET /vehicles and GET /events every 500 ms; optional WebSocket. Serve static files via FastAPI (Docker build context repository root to include dashboard/). Avoid inventing latency or connection status. No extra database/frontend container initially; one FastAPI worker.

Acceptance: valid/invalid payloads, out-of-order sequences, non-conflict/conflict, wrong vehicle ACK, duplicates, timeout, stale status, real speed change. Member 3 adds backend integration tests under edge/tests/; Member 2 tests motion against mocks. Integrate ordinary HTTP first, then repeat with actual UE-bound traffic. Mock and real responses must conform to same schemas.
