import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import configure_routing as routing


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'state.json'
        self.sessions = {'telemetry': {'ip': '10.61.0.1', 'interface': 'car01tun0'}}
        for name, value in [('state_file', self.path), ('discover', self.sessions)]:
            p = patch.object(routing, name, return_value=value)
            p.start(); self.addCleanup(p.stop)

    def test_conflict(self):
        for rule in [{'priority': 100, 'src': 'all', 'table': 'main'},
                     {'priority': 100, 'src': '10.61.0.0/16', 'table': 'main'}]:
            with patch.object(routing, 'read_ip', return_value=[rule]), patch.object(routing.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, '', '')), patch.object(routing, 'ip') as apply:
                with self.assertRaises(RuntimeError):
                    routing.configure('CAR-01', 'baseline')
                apply.assert_not_called()
                self.assertFalse(self.path.exists())

    def test_rollback_failure_and_recovery(self):
        def apply(*args):
            self.assertTrue(json.loads(self.path.read_text()))
            raise subprocess.CalledProcessError(1, args)
        with patch.object(routing, 'preflight'), patch.object(routing, 'ip', side_effect=apply), patch.object(routing, 'remove', side_effect=RuntimeError('injected failure')):
            with self.assertRaisesRegex(RuntimeError, 'Rollback incomplet'):
                routing.configure('CAR-01', 'baseline')
        self.assertEqual(len(json.loads(self.path.read_text())), 1)
        with patch.object(routing, 'remove') as remove:
            routing.cleanup('CAR-01')
            remove.assert_called_once()
        self.assertFalse(self.path.exists())

    def test_pending_operation_recovery(self):
        routing.save(self.path, [['-4', 'rule', 'del', 'priority', 201, 'from', '10.61.0.1/32', 'prohibit']])
        with patch.object(routing.subprocess, 'run', return_value=subprocess.CompletedProcess([], 2, '', 'RTNETLINK answers: No such process')):
            routing.cleanup('CAR-01')
        self.assertFalse(self.path.exists())

    def test_disjoint_source(self):
        self.assertFalse(routing.may_match({'src': '10.61.0.2'}, '10.61.0.1'))
        self.assertTrue(routing.may_match({'src': '10.61.0.0/16'}, '10.61.0.1'))


if __name__ == '__main__':
    unittest.main()
