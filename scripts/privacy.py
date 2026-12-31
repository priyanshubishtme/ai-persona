"""Check the Git index for transcript paths. Never print filenames or contents."""
import subprocess
import sys
from pathlib import PurePosixPath


def sensitive(path):
    name = PurePosixPath(path.lower())
    return (
        ".ai-analytics" in name.parts
        or name.suffix in {".jsonl", ".transcript"}
        or name.name.startswith(("prompt-log", "prompt_log"))
        or name.name in {"log_prompt.py", "ai-governance.json"} and len(name.parts) == 1
        or name.as_posix() == "scripts/log_prompt.py"
        or any(p in "/" + name.as_posix() for p in ("/.codex/sessions/", "/.claude/projects/"))
    )


if __name__ == "__main__":
    paths = subprocess.check_output(["git", "ls-files", "-z"]).split(b"\0")
    if any(sensitive(p.decode("utf-8", "replace")) for p in paths if p):
        sys.exit("Private transcript path detected. Unstage it and review locally.")
