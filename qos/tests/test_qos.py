"""Tests de non-régression des outils QoS (données synthétiques, aucune 5G).

Lancer depuis la racine du dépôt :  python3 -m unittest discover -s qos/tests -v
"""
import csv
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, os.path.join(HERE, "..", "analysis"))

import analyse  # noqa: E402
from commands import build_commands  # noqa: E402
from iperf_test import parse_iperf_json  # noqa: E402
from ping_rtt import loss_after_warmup  # noqa: E402

FIELDS = ["run_id", "scenario", "git_revision", "ue_count", "slice",
          "load_mbps", "metric", "value", "unit", "timestamp_utc"]
T0 = datetime(2026, 12, 1, 10, 0, 0, tzinfo=timezone.utc)


def iso(dt):
    return dt.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def make_run(root, run_id, scenario="SL0", revision="abc1234", rep=1, ue=2, load=0):
    run_dir = os.path.join(root, run_id)
    os.makedirs(run_dir)
    run = {"run_id": run_id, "scenario": scenario, "git_revision": revision,
           "repetition": rep, "ue_count": ue, "load_mbps": load,
           "start_utc": iso(T0), "duration_s": 120, "warmup_s": 30, "notes": "synthetic"}
    with open(os.path.join(run_dir, "run.json"), "w") as f:
        json.dump(run, f)
    return run_dir, run


def add_stream(run_dir, run, stream_id, meta, rows, slice_="baseline", status="ok", revision=None):
    """rows = [(métrique, valeur, unité, secondes depuis le début)]"""
    with open(os.path.join(run_dir, f"{stream_id}.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for metric, value, unit, sec in rows:
            w.writerow({"run_id": run["run_id"], "scenario": run["scenario"],
                        "git_revision": revision or run["git_revision"],
                        "ue_count": run["ue_count"], "slice": slice_,
                        "load_mbps": run["load_mbps"], "metric": metric,
                        "value": "" if value is None else value, "unit": unit,
                        "timestamp_utc": iso(T0 + timedelta(seconds=sec))})
    with open(os.path.join(run_dir, f"{stream_id}.meta.json"), "w") as f:
        json.dump({"stream_id": stream_id, "status": status, "error": None,
                   "slice": slice_, **meta}, f)


def icmp(vm="vm2", ue="car01"):
    return {"protocol": "icmp", "role": "probe", "source_vm": vm, "ue_id": ue}


def row(table, **cond):
    sel = table
    for k, v in cond.items():
        sel = sel[sel[k] == v]
    return sel


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_warmup_uses_recorded_start(self):
        """Q01 : les mesures des 30 premières secondes sont retirées (heure de run.json)."""
        d, r = make_run(self.root, "SL0-R1")
        rows = [("rtt_ms", 100 if s < 30 else 10, "ms", s) for s in range(120)]
        add_stream(d, r, "probe-icmp", icmp(), rows)
        data, _, _ = analyse.load_results(self.root)
        stats = analyse.per_run_stats(data)
        rtt = row(stats, metric="rtt_ms").iloc[0]
        self.assertEqual(rtt["n"], 90)
        self.assertEqual(rtt["max"], 10)

    def test_samples_after_run_end_are_excluded(self):
        d, r = make_run(self.root, "SL0-R1")
        add_stream(d, r, "probe-icmp", icmp(), [("rtt_ms", 10, "ms", 60), ("rtt_ms", 999, "ms", 130)])
        data, _, _ = analyse.load_results(self.root)
        self.assertEqual(row(analyse.per_run_stats(data), metric="rtt_ms").iloc[0]["max"], 10)

    def test_vm_cpu_not_merged(self):
        """Q02/Q03 : CPU 15 % sur VM1 et 85 % sur VM2 restent séparés (pas 50 %)."""
        d, r = make_run(self.root, "SL0-R1")
        host = {"protocol": "host", "role": "monitor", "ue_id": "none"}
        add_stream(d, r, "monitor-host-vm1", {**host, "source_vm": "vm1"},
                   [("cpu_pct", 15, "%", s) for s in range(40, 50)])
        add_stream(d, r, "monitor-host-vm2", {**host, "source_vm": "vm2"},
                   [("cpu_pct", 85, "%", s) for s in range(40, 50)])
        data, _, _ = analyse.load_results(self.root)
        cpu = row(analyse.per_condition_stats(data), metric="cpu_pct")
        self.assertEqual(sorted(cpu["mean"]), [15, 85])

    def test_icmp_and_udp_loss_not_merged(self):
        """Q02/Q03 : pertes ICMP 0 % et UDP 20 % restent séparées (pas 10 %)."""
        d, r = make_run(self.root, "SL0-R1")
        add_stream(d, r, "probe-icmp", icmp(), [("loss_pct", 0, "%", 120)])
        add_stream(d, r, "probe-udp", {**icmp(), "protocol": "udp"}, [("loss_pct", 20, "%", 120)])
        data, _, _ = analyse.load_results(self.root)
        loss = row(analyse.per_condition_stats(data), metric="loss_pct")
        self.assertEqual(dict(zip(loss["protocol"], loss["mean"])), {"icmp": 0, "udp": 20})

    def test_tcp_udp_and_roles_not_merged(self):
        """Débit TCP / UDP et sonde / charge restent séparés."""
        d, r = make_run(self.root, "SL1-R1", scenario="SL1", load=30)
        base = {"source_vm": "vm2", "ue_id": "car01"}
        add_stream(d, r, "probe-udp", {**base, "protocol": "udp", "role": "probe"},
                   [("throughput_mbps", 1, "Mbit/s", 120)])
        add_stream(d, r, "load-udp", {**base, "protocol": "udp", "role": "load"},
                   [("throughput_mbps", 30, "Mbit/s", 120)])
        add_stream(d, r, "probe-tcp", {**base, "protocol": "tcp", "role": "probe"},
                   [("throughput_mbps", 80, "Mbit/s", 120)])
        data, _, _ = analyse.load_results(self.root)
        thr = row(analyse.per_condition_stats(data), metric="throughput_mbps")
        self.assertEqual(sorted(thr["mean"]), [1, 30, 80])

    def test_inconsistent_git_revision_rejects_run(self):
        """Q10 : une révision différente de run.json écarte l'essai."""
        d, r = make_run(self.root, "SL0-R1")
        add_stream(d, r, "probe-icmp", icmp(), [("rtt_ms", 10, "ms", 60)])
        add_stream(d, r, "probe-udp", {**icmp(), "protocol": "udp"},
                   [("loss_pct", 0, "%", 120)], revision="other99")
        data, _, rejected = analyse.load_results(self.root)
        self.assertTrue(data.empty)
        self.assertIn("SL0-R1", set(rejected["run_id"]))

    def test_git_revision_kept_and_separates_conditions(self):
        for i, rev in enumerate(["aaa1111", "bbb2222"], start=1):
            d, r = make_run(self.root, f"SL0-R{i}", revision=rev, rep=i)
            add_stream(d, r, "probe-icmp", icmp(), [("rtt_ms", 10 * i, "ms", 60)])
        data, _, _ = analyse.load_results(self.root)
        cond = analyse.per_condition_stats(data)
        self.assertEqual(sorted(cond["git_revision"]), ["aaa1111", "bbb2222"])

    def test_failed_stream_is_rejected_not_zero(self):
        d, r = make_run(self.root, "SL0-R1")
        add_stream(d, r, "probe-icmp", icmp(), [("loss_pct", None, "%", 120)], status="failed")
        data, _, rejected = analyse.load_results(self.root)
        self.assertTrue(data.empty)
        self.assertEqual(len(rejected), 1)

    def test_repetition_count(self):
        for rep in (1, 2, 3):
            d, r = make_run(self.root, f"SL0-R{rep}", rep=rep)
            add_stream(d, r, "probe-icmp", icmp(), [("rtt_ms", 10 + rep, "ms", 60)])
        data, _, _ = analyse.load_results(self.root)
        cond = row(analyse.per_condition_stats(data), metric="rtt_ms").iloc[0]
        self.assertEqual(cond["repetitions"], 3)
        self.assertEqual(cond["n"], 3)

    def test_isolation_index(self):
        d, r = make_run(self.root, "SL3-R1", scenario="SL3", load=30)
        add_stream(d, r, "probe-icmp", icmp(), [("rtt_ms", 20, "ms", s) for s in range(40, 60)],
                   slice_="safety")
        d, r = make_run(self.root, "SL3-NL-R1", scenario="SL3-NL")
        add_stream(d, r, "probe-icmp", icmp(), [("rtt_ms", 10, "ms", s) for s in range(40, 60)],
                   slice_="safety")
        data, _, _ = analyse.load_results(self.root)
        iso_tab = analyse.isolation_index(data)
        sl3 = row(iso_tab, loaded="SL3").iloc[0]
        self.assertEqual(sl3["isolation_index"], 2.0)

    def test_isolation_index_missing_reference_is_na(self):
        d, r = make_run(self.root, "SL3-R1", scenario="SL3", load=30)
        add_stream(d, r, "probe-icmp", icmp(), [("rtt_ms", 20, "ms", 60)], slice_="safety")
        data, _, _ = analyse.load_results(self.root)
        self.assertEqual(row(analyse.isolation_index(data), loaded="SL3").iloc[0]["isolation_index"], "N/A")

    def test_command_rates_use_all_generated_commands(self):
        d, r = make_run(self.root, "SL0-R1")
        add_stream(d, r, "probe-icmp", icmp(), [("rtt_ms", 10, "ms", 60)])
        c = lambda s: iso(T0 + timedelta(seconds=s))  # noqa: E731
        with open(os.path.join(d, "commands.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["run_id", "command_id", "vehicle_id", "created_at",
                        "received_ack_at", "completed_ack_at", "status"])
            w.writerow(["SL0-R1", "CMD-1", "CAR-01", c(40), c(40.5), c(43), "COMPLETED"])
            w.writerow(["SL0-R1", "CMD-2", "CAR-01", c(50), c(51.5), "", "RECEIVED"])
            w.writerow(["SL0-R1", "CMD-3", "CAR-01", c(60), "", "", "NO_ACK"])
            w.writerow(["SL0-R1", "CMD-4", "CAR-01", c(70), "", "", "FAILED"])
        _, cmds, _ = analyse.load_results(self.root)
        out = analyse.command_stats(cmds).iloc[0]
        self.assertEqual(out["generated"], 4)
        self.assertEqual(out["delivery_rate_pct"], 50.0)
        self.assertEqual(out["deadline_success_pct"], 25.0)


class ScriptUnitTests(unittest.TestCase):
    def test_ping_loss_counts_only_after_warmup(self):
        replies = [(0, k, 1.0) for k in range(1, 11) if k not in (2, 9)]   # seq 2 et 9 perdus
        loss = loss_after_warmup(replies, 10, T0, 1.0,
                                 T0 + timedelta(seconds=5), T0 + timedelta(seconds=10))
        self.assertEqual(loss, 20.0)     # 1 perte (seq 9) sur 5 envoyés après la chauffe

    def test_iperf_invalid_json(self):
        with self.assertRaises(ValueError):
            parse_iperf_json("not json", "udp")

    def test_iperf_error_field(self):
        with self.assertRaises(ValueError):
            parse_iperf_json(json.dumps({"error": "unable to connect"}), "tcp")

    def test_iperf_missing_field(self):
        with self.assertRaises(ValueError):
            parse_iperf_json(json.dumps({"end": {"sum": {"bits_per_second": 1e6}}}), "udp")

    def test_iperf_valid(self):
        out = {"end": {"sum_received": {"bits_per_second": 2e6, "jitter_ms": 0.5,
                                        "lost_percent": 1.25}}}
        self.assertEqual(parse_iperf_json(json.dumps(out), "udp"),
                         {"throughput_mbps": "2.000", "jitter_ms": "0.500", "loss_pct": "1.25"})

    def test_build_commands_window_and_status(self):
        e = lambda i, t, cid, s: {"event_id": i, "type": t, "command_id": cid,  # noqa: E731
                                  "vehicle_id": "CAR-01", "timestamp": iso(T0 + timedelta(seconds=s))}
        events = [e(1, "COMMAND_CREATED", "A", 40), e(2, "COMMAND_RECEIVED", "A", 40.2),
                  e(3, "COMMAND_COMPLETED", "A", 42), e(4, "COMMAND_CREATED", "B", 10),
                  e(5, "COMMAND_CREATED", "C", 50), e(6, "COMMAND_FAILED", "C", 65)]
        cmds = build_commands(events, T0 + timedelta(seconds=30), T0 + timedelta(seconds=120))
        self.assertEqual({c["command_id"]: c["status"] for c in cmds},
                         {"A": "COMPLETED", "C": "FAILED"})    # B créé pendant la chauffe


class ScriptRunTests(unittest.TestCase):
    """Lance les vrais scripts sur un essai court (5 s, chauffe 1 s)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run_dir = os.path.join(self.tmp.name, "LOCAL-T1")
        os.makedirs(self.run_dir)
        start = datetime.now(timezone.utc) + timedelta(seconds=1)
        with open(os.path.join(self.run_dir, "run.json"), "w") as f:
            json.dump({"run_id": "LOCAL-T1", "scenario": "LOCAL", "git_revision": "test",
                       "repetition": 1, "ue_count": 1, "load_mbps": 0,
                       "start_utc": iso(start), "duration_s": 5, "warmup_s": 1, "notes": ""}, f)

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, name, *args):
        return subprocess.run([sys.executable, os.path.join(SCRIPTS, name),
                               "--run-dir", self.run_dir, *args],
                              capture_output=True, text=True, timeout=60)

    def meta(self, stream_id):
        with open(os.path.join(self.run_dir, f"{stream_id}.meta.json")) as f:
            return json.load(f)

    def test_ping_missing_interface_is_failure_not_loss(self):
        """Q04 : interface absente => échec signalé, pas 100 % de pertes."""
        res = self.run_script("ping_rtt.py", "--target", "127.0.0.1", "--interface",
                              "uesimtun9", "--slice", "baseline", "--source-vm", "local")
        self.assertNotEqual(res.returncode, 0)
        m = self.meta("probe-icmp-local-none-baseline")
        self.assertEqual(m["status"], "failed")
        with open(os.path.join(self.run_dir, "probe-icmp-local-none-baseline.csv")) as f:
            loss = [r for r in csv.DictReader(f) if r["metric"] == "loss_pct"]
        self.assertEqual(loss[0]["value"], "")

    def test_iperf_unreachable_server_is_failure(self):
        """Q05 : serveur injoignable => valeurs vides et code de sortie non nul."""
        res = self.run_script("iperf_test.py", "--server", "127.0.0.1", "--port", "5999",
                              "--mode", "udp", "--role", "probe", "--slice", "baseline",
                              "--source-vm", "local")
        self.assertNotEqual(res.returncode, 0)
        m = self.meta("probe-udp-local-none-baseline-p5999")
        self.assertEqual(m["status"], "failed")

    def test_stream_cannot_overwrite(self):
        args = ("--target", "127.0.0.1", "--interface", "uesimtun9",
                "--slice", "baseline", "--source-vm", "local")
        self.run_script("ping_rtt.py", *args)
        res = self.run_script("ping_rtt.py", *args)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("FileExistsError", res.stderr)

    def test_commands_with_mock_edge(self):
        start = datetime.now(timezone.utc) + timedelta(seconds=1)
        with open(os.path.join(self.run_dir, "run.json")) as f:
            run = json.load(f)
        run["start_utc"] = iso(start)
        with open(os.path.join(self.run_dir, "run.json"), "w") as f:
            json.dump(run, f)
        ts = lambda s: iso(start + timedelta(seconds=s))  # noqa: E731
        events = {"events": [
            {"event_id": "EV-1", "timestamp": ts(2), "type": "COMMAND_CREATED",
             "vehicle_id": "CAR-01", "command_id": "CMD-1", "message": ""},
            {"event_id": "EV-2", "timestamp": ts(2.3), "type": "COMMAND_RECEIVED",
             "vehicle_id": "CAR-01", "command_id": "CMD-1", "message": ""}]}

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                body = json.dumps(events).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            res = self.run_script("commands.py", "--edge-url",
                                  f"http://127.0.0.1:{server.server_port}",
                                  "--source-vm", "local", "--grace", "1", "--poll", "0.5")
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(res.returncode, 0, res.stderr)
        with open(os.path.join(self.run_dir, "commands-edge.csv")) as f:
            ack = [r for r in csv.DictReader(f) if r["metric"] == "command_ack_ms"]
        self.assertEqual(ack[0]["value"], "300.0")


if __name__ == "__main__":
    unittest.main()
