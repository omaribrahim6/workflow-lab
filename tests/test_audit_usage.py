import datetime
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "skills" / "audit-my-ai" / "scripts" / "audit_usage.py"


class AuditUsage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = pathlib.Path(tmp.name)
        (self.home / ".claude").mkdir()

    def run_audit(self, *args):
        cmd = [sys.executable, str(SCRIPT), "--home", str(self.home), *args]
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=True).stdout

    def claude_code(self, *args):
        return json.loads(self.run_audit("--json", *args))["claude_code"]

    def write_history(self, *entries):
        lines = "\n".join(json.dumps(e) for e in entries)
        (self.home / ".claude" / "history.jsonl").write_text(lines, encoding="utf-8")

    def test_mcp_servers_come_from_claude_json_and_settings(self):
        (self.home / ".claude.json").write_text(json.dumps({
            "mcpServers": {"github": {"env": {"TOKEN": "do-not-print"}}},
            "projects": {
                "/work/demo": {"mcpServers": {"postgres": {}}},
                "/work/empty": {"mcpServers": None},
                "/work/odd": None,
            },
        }), encoding="utf-8")
        (self.home / ".claude" / "settings.json").write_text('{"mcpServers": {"legacy": {}}}', encoding="utf-8")
        self.assertEqual(self.claude_code()["mcp_servers"], ["github", "legacy", "postgres"])
        self.assertNotIn("do-not-print", self.run_audit("--json") + self.run_audit())

    def test_utc_timestamps_are_counted_in_local_time(self):
        now = datetime.datetime.now(datetime.timezone.utc)
        far_east = datetime.timezone(datetime.timedelta(hours=14))
        far_west = datetime.timezone(datetime.timedelta(hours=-12))
        self.write_history(
            {"display": "recent", "timestamp": (now - datetime.timedelta(hours=23)).astimezone(far_west).isoformat()},
            {"display": "old", "timestamp": (now - datetime.timedelta(hours=25)).astimezone(far_east).isoformat()},
        )
        found = self.claude_code("--days", "1")
        self.assertEqual(found["history_prompts"], 1)
        local_hour = (now - datetime.timedelta(hours=23)).astimezone().hour
        self.assertEqual(found["peak_hours"], [[local_hour, 1]])

    def test_odd_lines_and_empty_history(self):
        self.write_history([], None, "text", 3)
        report = self.run_audit()
        self.assertIn("**Claude Code:** 0 history prompts, 0 project folders", report)
        self.assertNotIn("None", report)


if __name__ == "__main__":
    unittest.main()
