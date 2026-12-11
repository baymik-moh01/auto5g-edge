import math

import pytest

from simulator import DEFAULT_VEHICLES, Vehicle, VehicleConfig


def run(v: Vehicle, seconds: float, dt: float = 0.1):
    results = []
    for _ in range(round(seconds / dt)):
        results += v.step(dt)
    return results


def car(name="CAR-01") -> Vehicle:
    return Vehicle(DEFAULT_VEHICLES[name])


def test_initial_states_match_contract():
    c1, c2 = car("CAR-01"), car("CAR-02")
    assert (c1.x, c1.y, c1.speed, c1.direction) == (20.0, 100.0, 10.0, "EAST")
    assert (c2.x, c2.y, c2.speed, c2.direction) == (100.0, 20.0, 10.0, "NORTH")


def test_car01_reaches_conflict_point_in_8s():
    v = car("CAR-01")
    run(v, 8.0)
    assert v.x == pytest.approx(100.0, abs=1e-6)
    assert v.y == pytest.approx(100.0)


def test_car02_reaches_conflict_point_in_8s():
    v = car("CAR-02")
    run(v, 8.0)
    assert v.x == pytest.approx(100.0)
    assert v.y == pytest.approx(100.0, abs=1e-6)


def test_movement_uses_elapsed_time_not_step_count():
    a, b = car(), car()
    run(a, 2.0, dt=0.1)
    run(b, 2.0, dt=0.05)
    assert a.x == pytest.approx(b.x)


def test_stops_at_boundary_without_teleport():
    v = car("CAR-01")
    run(v, 30.0)
    assert v.x == 200.0 and v.y == 100.0
    assert v.speed == 0.0 and v.status == "STOPPED" and v.at_boundary
    run(v, 5.0)
    assert v.x == 200.0                      # ne bouge plus, ne reapparait pas


def test_position_never_leaves_map():
    for name in DEFAULT_VEHICLES:
        v = car(name)
        for _ in range(400):
            v.step(0.1)
            assert 0.0 <= v.x <= 200.0 and 0.0 <= v.y <= 200.0


def test_slow_down_ramps_to_target_and_completes_once():
    v = car()
    assert v.apply_command("CMD-001", "SLOW_DOWN") is None
    assert v.status == "SLOWING"
    results = run(v, 3.0)
    assert [r.command_id for r in results] == ["CMD-001"]
    assert results[0].status == "COMPLETED"
    assert v.speed == pytest.approx(3.0)
    assert v.status == "MOVING"
    # 10 -> 3 m/s a 5 m/s2 = 1,4 s ; la vitesse ne descend jamais sous la cible
    assert run(v, 2.0) == []


def test_stop_then_resume():
    v = car()
    v.apply_command("CMD-001", "STOP")
    r = run(v, 3.0)
    assert r[0].status == "COMPLETED" and v.speed == 0.0 and v.status == "STOPPED"
    x_stopped = v.x
    run(v, 1.0)
    assert v.x == x_stopped                  # immobile
    v.apply_command("CMD-002", "RESUME")
    r = run(v, 6.0)
    assert r[0].command_id == "CMD-002" and r[0].status == "COMPLETED"
    assert v.speed == pytest.approx(10.0) and v.x > x_stopped


def test_new_command_supersedes_active_one():
    v = car()
    v.apply_command("CMD-001", "SLOW_DOWN")
    v.step(0.1)                              # en cours, pas fini
    superseded = v.apply_command("CMD-002", "STOP")
    assert superseded.command_id == "CMD-001"
    assert superseded.status == "FAILED" and superseded.reason == "superseded"


def test_command_target_already_reached_completes_immediately():
    v = car()
    v.apply_command("CMD-001", "RESUME")     # deja a 10 m/s
    assert [r.status for r in v.step(0.1)] == ["COMPLETED"]


def test_resume_into_boundary_fails():
    v = car()
    run(v, 30.0)                              # bloque au bord
    v.apply_command("CMD-001", "RESUME")
    results = run(v, 1.0)
    assert results and results[0].status == "FAILED"
    assert results[0].reason == "boundary_reached"


def test_invalid_commands_rejected():
    v = car()
    with pytest.raises(ValueError):
        v.apply_command("CMD-001", "TELEPORT")
    with pytest.raises(ValueError):
        v.apply_command("CMD-001", "SLOW_DOWN", target_speed_mps := -1.0)
    with pytest.raises(ValueError):
        v.apply_command("CMD-001", "SLOW_DOWN", math.nan)


def test_reset_restores_initial_state():
    v = car()
    v.apply_command("CMD-001", "STOP")
    run(v, 5.0)
    v.reset()
    assert (v.x, v.y, v.speed) == (20.0, 100.0, 10.0)
    assert v.active is None and not v.at_boundary


def test_battery_drains_but_stays_in_range():
    v = Vehicle(VehicleConfig("CAR-01", 20, 100, "EAST", battery=0.05,
                              battery_drain_pct_s=0.1))
    run(v, 2.0)
    assert v.battery == 0.0


def test_snapshot_schema():
    s = car().snapshot()
    assert set(s) == {"vehicle_id", "x", "y", "speed_mps", "direction", "battery", "status"}
    assert s["status"] in {"MOVING", "SLOWING", "STOPPED"}
