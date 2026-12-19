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
import time
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, os.path.join(HERE, "..", "analysis"))

import analyse  # noqa: E402
from commands import EventCollector, build_commands, timestamp_resolution  # noqa: E402
from http_rtt import Prober  # noqa: E402
from http_rtt import loss_after_warmup as http_loss_after_warmup  # noqa: E402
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


class ScriptRunBase(unittest.TestCase):
    """Prépare un essai court (5 s, chauffe 1 s) pour lancer les vrais scripts."""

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


class ScriptRunTests(ScriptRunBase):
    """Lance les vrais scripts sur un essai court."""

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


class ReviewTwoTests(unittest.TestCase):
    """Corrections demandées par la deuxième review (Q11, Q12, Q13)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    # ---------- Q12 : un indice par charge et par identité de sonde ----------
    def _probe_run(self, run_id, scenario, load, rtt, ue="car01", vm="vm2", rev="abc1234"):
        d, r = make_run(self.root, run_id, scenario=scenario, load=load, revision=rev)
        add_stream(d, r, f"probe-icmp-{vm}-{ue}", icmp(vm=vm, ue=ue),
                   [("rtt_ms", rtt, "ms", s) for s in range(40, 60)], slice_="safety")

    def test_isolation_index_per_offered_load(self):
        """Cas du relecteur : sans charge 10 ms, 20 Mbit/s -> 20 ms (2.0), 40 Mbit/s -> 40 ms (4.0)."""
        self._probe_run("SL3-NL-R1", "SL3-NL", 0, 10)
        self._probe_run("SL3-20M-R1", "SL3", 20, 20)
        self._probe_run("SL3-40M-R1", "SL3", 40, 40)
        data, _, _ = analyse.load_results(self.root)
        tab = row(analyse.isolation_index(data), loaded="SL3")
        self.assertEqual(dict(zip(tab["load_mbps"], tab["isolation_index"])), {20.0: 2.0, 40.0: 4.0})

    def test_isolation_index_requires_same_ue_identity(self):
        self._probe_run("SL3-NL-R1", "SL3-NL", 0, 10, ue="car01")
        self._probe_run("SL3-20M-R1", "SL3", 20, 20, ue="car02")
        data, _, _ = analyse.load_results(self.root)
        self.assertEqual(row(analyse.isolation_index(data), loaded="SL3").iloc[0]["isolation_index"], "N/A")

    def test_isolation_index_requires_same_source_vm(self):
        self._probe_run("SL3-NL-R1", "SL3-NL", 0, 10, vm="vm2")
        self._probe_run("SL3-20M-R1", "SL3", 20, 20, vm="local")
        data, _, _ = analyse.load_results(self.root)
        self.assertEqual(row(analyse.isolation_index(data), loaded="SL3").iloc[0]["isolation_index"], "N/A")

    def test_isolation_index_requires_same_git_revision(self):
        self._probe_run("SL3-NL-R1", "SL3-NL", 0, 10, rev="aaa1111")
        self._probe_run("SL3-20M-R1", "SL3", 20, 20, rev="bbb2222")
        data, _, _ = analyse.load_results(self.root)
        self.assertEqual(row(analyse.isolation_index(data), loaded="SL3").iloc[0]["isolation_index"], "N/A")

    def test_isolation_index_one_row_per_ue(self):
        for ue, base in (("car01", 10), ("car02", 5)):
            self._probe_run(f"SL3-NL-{ue}", "SL3-NL", 0, base, ue=ue)
            self._probe_run(f"SL3-20M-{ue}", "SL3", 20, base * 3, ue=ue)
        data, _, _ = analyse.load_results(self.root)
        tab = row(analyse.isolation_index(data), loaded="SL3")
        self.assertEqual(dict(zip(tab["ue_id"], tab["isolation_index"])), {"car01": 3.0, "car02": 3.0})

    # ---------- Q13 : complétude de la collecte des événements ----------
    @staticmethod
    def _events(ids, start_s=0):
        return [{"event_id": f"EV-{i}", "timestamp": iso(T0 + timedelta(seconds=start_s + i)),
                 "type": "COMMAND_CREATED", "command_id": f"C{i}", "vehicle_id": "CAR-01"}
                for i in ids]

    def test_collection_complete_when_responses_overlap(self):
        c = EventCollector(cap=5)
        c.add_response(self._events(range(1, 6)), T0)
        c.add_response(self._events(range(3, 8)), T0 + timedelta(seconds=1))   # recoupe 3..5
        self.assertEqual(c.reasons, [])
        self.assertEqual(len(c.events), 7)

    def test_full_response_without_overlap_is_incomplete(self):
        c = EventCollector(cap=5)
        c.add_response(self._events(range(1, 6)), T0)
        c.add_response(self._events(range(20, 25)), T0 + timedelta(seconds=5))  # trou de 6 à 19
        self.assertEqual(len(c.reasons), 1)

    def test_history_reset_is_incomplete(self):
        c = EventCollector(cap=100)
        c.add_response(self._events(range(1, 4)), T0)
        c.add_response(self._events(range(1, 2), start_s=50), T0 + timedelta(seconds=60))
        self.assertEqual(len(c.reasons), 1)

    def test_first_poll_after_window_start_is_incomplete(self):
        c = EventCollector(cap=100)
        c.add_response([], T0 + timedelta(seconds=40))
        c.check_coverage(T0 + timedelta(seconds=30), T0 + timedelta(seconds=140), max_gap=4)
        self.assertTrue(any("première" in r for r in c.reasons))

    def test_failed_poll_with_proven_continuity_is_complete(self):
        """Une lecture ratée n'est pas une perte si la suivante recoupe la précédente."""
        c = EventCollector(cap=5)
        c.add_response(self._events(range(1, 6)), T0)
        c.add_response(self._events(range(4, 9)), T0 + timedelta(seconds=3))   # après un échec
        c.check_coverage(T0 + timedelta(seconds=1), T0 + timedelta(seconds=4), max_gap=4)
        self.assertEqual(c.reasons, [])

    def _commands_run(self, complete):
        d, r = make_run(self.root, "SL0-R1")
        add_stream(d, r, "probe-icmp", icmp(), [("rtt_ms", 10, "ms", 60)])
        with open(os.path.join(d, "commands.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["run_id", "command_id", "vehicle_id", "created_at",
                        "received_ack_at", "completed_ack_at", "status"])
            w.writerow(["SL0-R1", "CMD-1", "CAR-01", iso(T0 + timedelta(seconds=40)),
                        iso(T0 + timedelta(seconds=40.2)), "", "RECEIVED"])
        with open(os.path.join(d, "commands-edge.meta.json"), "w") as f:
            json.dump({"stream_id": "commands-edge", "status": "ok" if complete else "incomplete",
                       "collection_complete": complete, "incomplete_reasons": [] if complete else ["gap"],
                       "protocol": "http", "role": "commands", "source_vm": "vm1", "ue_id": "none"}, f)
        with open(os.path.join(d, "commands-edge.csv"), "w", newline="") as f:
            csv.DictWriter(f, fieldnames=FIELDS).writeheader()

    def test_incomplete_commands_flagged_in_analysis(self):
        self._commands_run(complete=False)
        data, cmds, rejected = analyse.load_results(self.root)
        out = analyse.command_stats(cmds).iloc[0]
        self.assertTrue(out["reliability"].startswith("INCOMPLETE"))
        self.assertTrue(rejected["reason"].str.contains("INCOMPLÈTES").any())

    def test_complete_commands_reported_complete(self):
        self._commands_run(complete=True)
        _, cmds, _ = analyse.load_results(self.root)
        self.assertEqual(analyse.command_stats(cmds).iloc[0]["reliability"], "complete")


class ReviewTwoScriptTests(ScriptRunBase):
    """Q11 et Q13 avec les vrais scripts."""

    def test_iperf_nonzero_exit_with_readable_json_is_failure(self):
        """Q11 : JSON lisible mais code de sortie 1 => échec, pas de mesure acceptée."""
        fake_dir = os.path.join(self.tmp.name, "bin")
        os.makedirs(fake_dir)
        fake = os.path.join(fake_dir, "iperf3")
        payload = json.dumps({"end": {"sum_received": {"bits_per_second": 5e6, "jitter_ms": 0.1,
                                                       "lost_percent": 0.0}}})
        with open(fake, "w") as f:
            f.write("#!/bin/sh\necho '" + payload + "'\nexit 1\n")
        os.chmod(fake, 0o755)
        env = {**os.environ, "PATH": fake_dir + os.pathsep + os.environ["PATH"]}
        res = subprocess.run([sys.executable, os.path.join(SCRIPTS, "iperf_test.py"),
                              "--run-dir", self.run_dir, "--server", "127.0.0.1", "--mode", "udp",
                              "--role", "probe", "--slice", "baseline", "--source-vm", "local"],
                             capture_output=True, text=True, timeout=60, env=env)
        self.assertNotEqual(res.returncode, 0)
        meta = self.meta("probe-udp-local-none-baseline-p5201")
        self.assertEqual(meta["status"], "failed")
        with open(os.path.join(self.run_dir, "probe-udp-local-none-baseline-p5201.csv")) as f:
            self.assertTrue(all(r["value"] == "" for r in csv.DictReader(f)))

    def test_commands_ignores_proxy_environment(self):
        """Un proxy défini dans l'environnement ne doit pas détourner les lectures de /events."""
        start = datetime.now(timezone.utc) + timedelta(seconds=1)
        with open(os.path.join(self.run_dir, "run.json")) as f:
            run = json.load(f)
        run["start_utc"] = iso(start)
        with open(os.path.join(self.run_dir, "run.json"), "w") as f:
            json.dump(run, f)

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                body = json.dumps({"events": []}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        env = {k: v for k, v in os.environ.items() if k.lower() != "no_proxy"}
        env.update(HTTP_PROXY="http://127.0.0.1:9", http_proxy="http://127.0.0.1:9")   # proxy mort
        try:
            res = subprocess.run([sys.executable, os.path.join(SCRIPTS, "commands.py"),
                                  "--run-dir", self.run_dir, "--edge-url",
                                  f"http://127.0.0.1:{server.server_port}", "--source-vm", "local",
                                  "--grace", "1", "--poll", "0.5"],
                                 capture_output=True, text=True, timeout=60, env=env)
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.meta("commands-edge")["polls_failed"], 0)

    def test_commands_api_gap_marks_incomplete(self):
        """Q13 : réponses pleines qui ne se recoupent pas => statut incomplete, code 2."""
        start = datetime.now(timezone.utc) + timedelta(seconds=1)
        with open(os.path.join(self.run_dir, "run.json")) as f:
            run = json.load(f)
        run["start_utc"] = iso(start)
        with open(os.path.join(self.run_dir, "run.json"), "w") as f:
            json.dump(run, f)
        counter = {"n": 0}

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                counter["n"] += 1
                if counter["n"] % 2 == 0:                       # coupure de l'API
                    self.send_response(503)
                    self.end_headers()
                    return
                base = counter["n"] * 10                        # 3 nouveaux événements, sans recouvrement
                events = [{"event_id": f"EV-{base + i}", "type": "COLLISION_RISK",
                           "vehicle_id": "CAR-01", "command_id": None, "message": "",
                           "timestamp": iso(start + timedelta(seconds=i))} for i in range(3)]
                body = json.dumps({"events": events}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            res = self.run_script("commands.py", "--edge-url", f"http://127.0.0.1:{server.server_port}",
                                  "--source-vm", "local", "--grace", "1", "--poll", "0.5",
                                  "--event-cap", "3")
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
        meta = self.meta("commands-edge")
        self.assertEqual(meta["status"], "incomplete")
        self.assertFalse(meta["collection_complete"])
        self.assertTrue(meta["incomplete_reasons"])


class TimestampResolutionTests(unittest.TestCase):
    """Horodatages de l'Edge à la seconde (format de edge/app/services/store.py)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_resolution_detection(self):
        ms = [{"timestamp": "2026-12-15T10:00:05.123Z"}]
        sec = [{"timestamp": "2026-12-15T10:00:05Z"}, {"timestamp": "2026-12-15T10:00:06Z"}]
        self.assertEqual(timestamp_resolution(ms), "ms")
        self.assertEqual(timestamp_resolution(sec), "s")
        self.assertEqual(timestamp_resolution(sec + ms), "ms")
        self.assertIsNone(timestamp_resolution([]))

    def _run(self, resolution):
        d, r = make_run(self.root, "SL0-R1")
        add_stream(d, r, "probe-icmp", icmp(), [("rtt_ms", 10, "ms", 60)])
        with open(os.path.join(d, "commands.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["run_id", "command_id", "vehicle_id", "created_at",
                        "received_ack_at", "completed_ack_at", "status"])
            w.writerow(["SL0-R1", "CMD-1", "CAR-01", "2026-12-01T10:00:40Z",
                        "2026-12-01T10:00:41Z", "", "RECEIVED"])
        meta = {"stream_id": "commands-edge", "status": "ok", "collection_complete": True,
                "incomplete_reasons": [], "timestamp_resolution": resolution,
                "protocol": "http", "role": "commands", "source_vm": "vm1", "ue_id": "none"}
        with open(os.path.join(d, "commands-edge.meta.json"), "w") as f:
            json.dump(meta, f)
        with open(os.path.join(d, "commands-edge.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerow({"run_id": "SL0-R1", "scenario": "SL0", "git_revision": "abc1234",
                        "ue_count": 2, "slice": "safety", "load_mbps": 0,
                        "metric": "command_ack_ms", "value": "1000.0", "unit": "ms",
                        "timestamp_utc": "2026-12-01T10:00:40Z"})

    def test_low_resolution_flagged_and_deadline_not_computed(self):
        self._run("s")
        data, cmds, rejected = analyse.load_results(self.root)
        out = analyse.command_stats(cmds).iloc[0]
        self.assertIn("LOW_RESOLUTION", out["reliability"])
        self.assertTrue(pd_isnan(out["deadline_success_pct"]))
        self.assertEqual(out["delivery_rate_pct"], 100.0)       # la livraison reste mesurable
        self.assertFalse((data["metric"] == "command_ack_ms").any())
        self.assertTrue(rejected["reason"].str.contains("seconde").any())

    def test_millisecond_resolution_kept(self):
        self._run("ms")
        data, cmds, _ = analyse.load_results(self.root)
        out = analyse.command_stats(cmds).iloc[0]
        self.assertEqual(out["reliability"], "complete")
        self.assertEqual(out["deadline_success_pct"], 100.0)     # reçu en 1000 ms pile : <= échéance
        self.assertTrue((data["metric"] == "command_ack_ms").any())


def pd_isnan(x):
    return x != x


class TimestampResolutionScriptTests(ScriptRunBase):
    def test_commands_with_second_resolution_edge_warns(self):
        """Même format que edge/app/services/store.py : '%Y-%m-%dT%H:%M:%SZ'."""
        start = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(seconds=2)
        with open(os.path.join(self.run_dir, "run.json")) as f:
            run = json.load(f)
        run["start_utc"] = iso(start)
        with open(os.path.join(self.run_dir, "run.json"), "w") as f:
            json.dump(run, f)
        sec = lambda s: (start + timedelta(seconds=s)).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        events = {"events": [
            {"event_id": "EV-001", "timestamp": sec(2), "type": "COMMAND_CREATED",
             "vehicle_id": "CAR-01", "command_id": "CMD-001", "message": "SLOW_DOWN created"},
            {"event_id": "EV-002", "timestamp": sec(3), "type": "COMMAND_RECEIVED",
             "vehicle_id": "CAR-01", "command_id": "CMD-001", "message": "received"}]}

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
            res = self.run_script("commands.py", "--edge-url", f"http://127.0.0.1:{server.server_port}",
                                  "--source-vm", "local", "--grace", "1", "--poll", "0.5")
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
        self.assertIn("SECONDE", res.stdout)
        meta = self.meta("commands-edge")
        self.assertEqual(meta["timestamp_resolution"], "s")
        self.assertTrue(meta["collection_complete"])


class HttpRttTests(ScriptRunBase):
    """RTT HTTP vers l'Edge (http_rtt.py)."""

    def _server(self, statuses=None):
        """Faux Edge : renvoie 200, ou la suite de codes donnée puis le dernier en boucle."""
        calls = {"n": 0}
        codes = statuses or [200]

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"          # keep-alive, comme uvicorn

            def do_GET(self):
                code = codes[min(calls["n"], len(codes) - 1)]
                calls["n"] += 1
                body = b'{"vehicles": []}'
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_port}"

    def _rows(self, stream_id):
        with open(os.path.join(self.run_dir, f"{stream_id}.csv")) as f:
            return list(csv.DictReader(f))

    def test_http_rtt_success(self):
        url = self._server()
        res = self.run_script("http_rtt.py", "--url", url, "--bind", "127.0.0.1",
                              "--slice", "baseline", "--source-vm", "local", "--ue-id", "car01")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        sid = "probe-http-local-car01-baseline"
        meta = self.meta(sid)
        self.assertEqual((meta["status"], meta["protocol"], meta["role"]), ("ok", "http", "probe"))
        rows = self._rows(sid)
        self.assertGreater(sum(r["metric"] == "rtt_ms" for r in rows), 10)
        self.assertEqual([r["value"] for r in rows if r["metric"] == "loss_pct"], ["0.00"])

    def test_http_missing_source_address_is_failure(self):
        """Adresse de l'UE absente : erreur de configuration, pas une perte."""
        url = self._server()
        res = self.run_script("http_rtt.py", "--url", url, "--bind", "10.99.99.99",
                              "--slice", "baseline", "--source-vm", "local")
        self.assertEqual(res.returncode, 1)
        meta = self.meta("probe-http-local-none-baseline")
        self.assertEqual(meta["status"], "failed")
        self.assertIn("10.99.99.99", meta["error"])
        self.assertEqual(self._rows("probe-http-local-none-baseline")[0]["value"], "")

    def test_http_edge_unreachable_before_start_is_failure(self):
        res = self.run_script("http_rtt.py", "--url", "http://127.0.0.1:5999",
                              "--slice", "baseline", "--source-vm", "local")
        self.assertEqual(res.returncode, 1)
        self.assertEqual(self.meta("probe-http-local-none-baseline")["status"], "failed")

    def test_http_error_status_counts_as_loss(self):
        """Edge joignable au départ puis réponses 500 : mesure valide avec 100 % d'échecs."""
        url = self._server(statuses=[200, 500])
        res = self.run_script("http_rtt.py", "--url", url, "--slice", "baseline",
                              "--source-vm", "local")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        sid = "probe-http-local-none-baseline"
        rows = self._rows(sid)
        self.assertFalse(any(r["metric"] == "rtt_ms" for r in rows))
        self.assertEqual([r["value"] for r in rows if r["metric"] == "loss_pct"], ["100.00"])
        self.assertIn("HTTP 500", self.meta(sid)["errors"])

    def test_http_invalid_url_is_failure(self):
        res = self.run_script("http_rtt.py", "--url", "https://edge:8000",
                              "--slice", "baseline", "--source-vm", "local")
        self.assertEqual(res.returncode, 1)


class HttpRttUnitTests(unittest.TestCase):
    def test_http_loss_counts_only_after_warmup(self):
        sent = [(T0 + timedelta(seconds=s), ok) for s, ok in
                [(1, False), (2, False), (5, True), (6, False), (7, True), (8, True)]]
        loss = http_loss_after_warmup(sent, T0 + timedelta(seconds=5), T0 + timedelta(seconds=10))
        self.assertEqual(loss, 25.0)          # 1 échec sur 4 envois après la chauffe

    def test_http_and_icmp_rtt_not_merged(self):
        with tempfile.TemporaryDirectory() as root:
            d, r = make_run(root, "SL0-R1")
            add_stream(d, r, "probe-icmp", icmp(), [("rtt_ms", 5, "ms", s) for s in range(40, 50)])
            add_stream(d, r, "probe-http", {**icmp(), "protocol": "http"},
                       [("rtt_ms", 30, "ms", s) for s in range(40, 50)])
            data, _, _ = analyse.load_results(root)
            rtt = row(analyse.per_condition_stats(data), metric="rtt_ms")
            self.assertEqual(dict(zip(rtt["protocol"], rtt["mean"])), {"icmp": 5, "http": 30})


class HttpRttReviewTests(ScriptRunBase):
    """Corrections de la review de la PR #20 (sonde HTTP)."""

    def _server(self, delay=0.0):
        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def do_GET(self):
                time.sleep(delay)
                body = b"{}"
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_port}"

    def test_bind_required_on_vm2(self):
        """Depuis la VM2, sans --bind : échec de configuration (pas de passage par le management)."""
        res = self.run_script("http_rtt.py", "--url", self._server(), "--slice", "baseline",
                              "--source-vm", "vm2", "--ue-id", "car01")
        self.assertEqual(res.returncode, 1)
        meta = self.meta("probe-http-vm2-car01-baseline")
        self.assertEqual(meta["status"], "failed")
        self.assertIn("--bind", meta["error"])

    def test_bind_optional_locally(self):
        res = self.run_script("http_rtt.py", "--url", self._server(), "--slice", "baseline",
                              "--source-vm", "local")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_rtt_and_loss_use_the_same_send_time(self):
        """Réponses lentes (350 ms) : une requête envoyée pendant la chauffe et reçue après
        ne doit compter ni dans les RTT ni dans les échecs de la fenêtre."""
        res = self.run_script("http_rtt.py", "--url", self._server(delay=0.35),
                              "--slice", "baseline", "--source-vm", "local")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        sid = "probe-http-local-none-baseline"
        meta = self.meta(sid)
        with open(os.path.join(self.run_dir, "run.json")) as f:
            run = json.load(f)
        start = datetime.fromisoformat(run["start_utc"].replace("Z", "+00:00"))
        win_start = start + timedelta(seconds=run["warmup_s"])
        win_end = start + timedelta(seconds=run["duration_s"])
        with open(os.path.join(self.run_dir, f"{sid}.csv")) as f:
            stamps = [datetime.fromisoformat(r["timestamp_utc"].replace("Z", "+00:00"))
                      for r in csv.DictReader(f) if r["metric"] == "rtt_ms"]
        # Horodatage = heure d'ENVOI : la 1re requête part au début de l'essai, sa ligne est
        # datée du début (et non 350 ms plus tard, à la réception) ...
        self.assertLess((stamps[0] - start).total_seconds(), 0.2)
        # ... et aucune ligne n'est datée après la fin, même si la réponse arrive après.
        self.assertTrue(all(t < win_end for t in stamps))
        # Les RTT de la fenêtre sont exactement les réponses comptées dans le calcul des échecs.
        self.assertEqual(sum(win_start <= t < win_end for t in stamps), meta["replies_in_window"])
        self.assertEqual(meta["timestamp"], "send time")

    def test_invalid_parameters_are_failures(self):
        url = self._server()
        cases = {
            "interval": ["--url", url, "--interval", "0"],
            "timeout": ["--url", url, "--timeout", "-1"],
            "port": ["--url", "http://127.0.0.1:99999"],
            "path": ["--url", url, "--path", "vehicles"],
            "url-path": ["--url", url + "/vehicles"],
        }
        for i, (name, extra) in enumerate(cases.items()):
            with self.subTest(name):
                res = self.run_script("http_rtt.py", *extra, "--slice", "baseline",
                                      "--source-vm", "local", "--ue-id", f"case{i}")
                self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
                self.assertEqual(self.meta(f"probe-http-local-case{i}-baseline")["status"], "failed")

    def test_no_request_in_window_is_failure(self):
        """Intervalle plus long que l'essai : aucune requête après la chauffe => échec."""
        started = time.monotonic()
        res = self.run_script("http_rtt.py", "--url", self._server(), "--interval", "100",
                              "--slice", "baseline", "--source-vm", "local")
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        meta = self.meta("probe-http-local-none-baseline")
        self.assertEqual(meta["status"], "failed")
        self.assertEqual(meta["requests_in_window"], 0)
        self.assertLess(time.monotonic() - started, 30)    # l'attente est bornée par la fin


class HttpProberUnitTests(unittest.TestCase):
    def test_tcp_connection_time_not_in_rtt(self):
        """Connexion lente (300 ms), réponse rapide : le RTT ne contient pas la connexion,
        y compris après une reconnexion (serveur qui ferme la connexion)."""

        class FakeResponse:
            status, will_close = 200, True

            def read(self):
                return b"{}"

        class FakeConnection:
            def __init__(self, host, port, timeout=None, source_address=None):
                self.sock = None

            def connect(self):
                time.sleep(0.3)
                self.sock = object()

            def request(self, method, path, headers=None):
                pass

            def getresponse(self):
                return FakeResponse()

            def close(self):
                self.sock = None

        prober = Prober("edge", 8000, "/vehicles", None, 2, conn_factory=FakeConnection)
        for _ in range(2):
            rtt, error = prober.probe()
            self.assertIsNone(error)
            self.assertLess(rtt, 100)
        self.assertEqual(prober.connections, 2)


if __name__ == "__main__":
    unittest.main()
