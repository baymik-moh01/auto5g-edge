# Edge Server

FastAPI service that receives vehicle positions, detects collision risk
between CAR-01 and CAR-02, and sends them commands. It also serves the
dashboard snapshots. It follows `contracts/api.md` and `contracts/simulation.md`.

State is kept in memory and resets on restart. Run a single worker.

## Run locally

From the repository root:

```
python3 -m venv .venv && source .venv/bin/activate
pip install fastapi uvicorn
uvicorn edge.app.main:app --host 0.0.0.0 --port 8000
```

Interactive API docs: http://127.0.0.1:8000/docs

## Layout

```
edge/app/
  main.py          app setup, CORS, routers, static dashboard
  models.py        request models (invalid payload -> 422)
  routers/         HTTP endpoints
    positions.py   POST /telemetry, POST /safety/position
    commands.py    GET /vehicles/{id}/commands, POST /commands/{id}/ack
    dashboard.py   GET /vehicles, GET /events
  services/        logic
    store.py       in-memory state and constants
    vehicles.py    position ingestion and dashboard snapshot
    risk.py        collision rule
    commands.py    command lifecycle and timeouts
edge/helm/         Helm chart (to do)
edge/tests/        backend integration tests (to do)
```

## Endpoints

| Method / path | Used by | Purpose |
|---|---|---|
| GET /health | management | liveness check |
| POST /telemetry | vehicle | position, telemetry stream |
| POST /safety/position | vehicle | position, safety stream (drives decisions) |
| GET /vehicles/{id}/commands | vehicle | poll pending commands |
| POST /commands/{id}/ack | vehicle | RECEIVED / COMPLETED / FAILED |
| GET /vehicles | dashboard | current state of all vehicles |
| GET /events | dashboard | last 100 events |

The optional WebSocket endpoint is not implemented.

## Behaviour

- Duplicate or out-of-order samples return `accepted: true` without
  overwriting newer state. Sequence is tracked per vehicle and per stream.
- Collision rule: both cars approaching (100,100), both arrival times
  <= 5 s and less than 2 s apart -> `SLOW_DOWN` (3 m/s) for CAR-01.
  `RESUME` (10 m/s) once CAR-02 has passed the conflict point.
  Stale positions (> 2 s since receipt) are ignored.
- Command lifecycle: PENDING -> SENT -> RECEIVED -> COMPLETED. A command is
  re-delivered until RECEIVED. FAILED after 5 s without receipt or 15 s
  without completion. Terminal states cannot regress (409).
- Errors: 422 invalid payload, 404 unknown vehicle or command (or command
  not assigned to the ACKing vehicle), 409 invalid transition.
- Timestamps for events, commands and freshness use the Edge clock.

## Notes

- `STOP` is supported as a command but no rule triggers it yet.
- The risk logic only covers the CAR-01 / CAR-02 pair.
- CORS is open and there is no authentication: isolated lab only.
- Laboratory rules, not a certified automotive safety controller.
