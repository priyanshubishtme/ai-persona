import json
from pathlib import Path
import subprocess
import sys
import unittest

from scripts.privacy import sensitive
from scripts.tool_guard import guard_decision


class Privacy(unittest.TestCase):
    def test_paths(self):
        for p in [".ai-analytics/report.md", "logs/session.jsonl", "x/.codex/sessions/draft", "PROMPT-LOG.txt", "scripts/log_prompt.py"]:
            self.assertTrue(sensitive(p))
        self.assertFalse(sensitive("src/lib/prompt.ts"))

    def test_hooks_are_guard_only(self):
        for name in [".claude/settings.json", ".github/hooks/ai-governance.json"]:
            cfg = json.loads(Path(name).read_text(encoding="utf8"))
            self.assertEqual([s.lower() for s in cfg["hooks"]], ["pretooluse"])
            self.assertNotIn("log_prompt.py", str(cfg))

    def test_no_transcript(self):
        data = {"tool_name":"Edit","tool_input":{"file_path":"AGENTS.md","content":"SYNTHETIC_MARKER"}}
        out = subprocess.run([sys.executable,"scripts/tool_guard.py"],input=json.dumps(data),text=True,capture_output=True,check=True)
        self.assertEqual(json.loads(out.stdout)["permissionDecision"],"deny")
        self.assertNotIn("SYNTHETIC_MARKER",out.stdout + out.stderr)
        self.assertFalse(Path(".ai-analytics").exists())

    def test_push_requires_confirmation(self):
        self.assertEqual(guard_decision({"toolName":"bash","toolArgs":{"command":"git push"}})[0],"ask")
