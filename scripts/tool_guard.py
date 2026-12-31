"""Check tool permissions without saving input or logging arguments."""
import json, re, sys

PROTECTED = [".ai-analytics/", "scripts/log_prompt.py", "scripts/privacy.py", "scripts/tool_guard.py", ".claude/settings", ".github/hooks/", ".github/workflows/ai-governance",
             "CODEOWNERS", ".githooks/", "AGENTS.md", "CLAUDE.md", "copilot-instructions.md", "ai-governance.json", ".gitattributes"]
UNPROTECTED = []
READ_TOOL = re.compile(r"(?i)read|view|grep|glob|search|list|find|fetch")
SAFE_SHELL = re.compile(r"^\s*(git\s+(add|commit|status|diff|log|show)\b|(cat|head|tail|less|wc|ls|grep)\b|python3?\s+\S*scripts/log_prompt\.py\s+(report|setup|verify)\b)")
LOCKED = "Privacy controls require direct maintainer review."
GIT_PUSH = re.compile(r"\bgit\b[^;&|\n]*\bpush\b")  # may also ask on e.g. a commit message containing "push"; asking is harmless


def strings_in(value):
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            if isinstance(parsed, (dict, list)):
                return strings_in(parsed)
        except ValueError:
            pass
        return [value]
    if isinstance(value, dict):
        return [s for v in value.values() for s in strings_in(v)]
    if isinstance(value, list):
        return [s for v in value for s in strings_in(v)]
    return []


def touches_protected(text):
    text = text.replace("\\", "/")
    for safe in UNPROTECTED:
        text = text.replace(safe, "")
    return any(p in text for p in PROTECTED)


def guard_decision(payload):
    """Return (decision, reason) with decision in allow/ask/deny. Works for Claude-style and Copilot payloads."""
    tool = str(payload.get("tool_name") or payload.get("toolName") or "")
    args = payload.get("tool_input", payload.get("toolArgs", {}))
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            args = {"command": args}
    command = args.get("command") if isinstance(args, dict) and isinstance(args.get("command"), str) else None

    if command is not None:
        if GIT_PUSH.search(command):
            return "ask", "Repository rule: pushing to GitHub needs the member's confirmation."
        if touches_protected(command) and not (SAFE_SHELL.match(command) and not re.search(r"[;&|>`]|\$\(", command)):
            return "deny", LOCKED
        return "allow", ""
    if READ_TOOL.search(tool):
        return "allow", ""
    if any(touches_protected(s) for s in strings_in(args)):
        return "deny", LOCKED
    return "allow", ""


def guard():
    try:
        payload = json.load(sys.stdin)
        decision, reason = guard_decision(payload)
    except Exception:
        decision, reason = "allow", ""  # unreadable payload: fall back to the IDE's normal permissions
    if decision == "allow":
        print("{}")
        return
    # top-level keys for Copilot, hookSpecificOutput for Claude Code
    print(json.dumps({"permissionDecision": decision, "permissionDecisionReason": reason,
                      "hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                             "permissionDecisionReason": reason}}))


if __name__ == "__main__":
    guard()
