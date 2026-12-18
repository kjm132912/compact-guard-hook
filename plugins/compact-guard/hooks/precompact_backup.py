import json
import os
import re
import shutil
import sys
import traceback
from datetime import datetime
from pathlib import Path

BACKUP_DIR = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()) / ".claude" / "compact-backups"
KEEP = 5
MAX_PROMPTS = 5
PROMPT_CHARS = 150
MAX_FILES = 10


def extract_state(transcript):
    prompts, files = [], []
    with open(transcript, encoding="utf-8") as f:
        for line in f:
            try:
                o = json.loads(line)
            except ValueError:
                continue
            msg = o.get("message") or {}
            content = msg.get("content")
            if o.get("type") == "user" and not o.get("isMeta") and isinstance(content, str):
                text = content.strip()
                cmd = re.search(r"<command-name>(.*?)</command-name>", text, re.S)
                if cmd:
                    args = re.search(r"<command-args>(.*?)</command-args>", text, re.S)
                    text = f"{cmd.group(1).strip()} {args.group(1).strip() if args else ''}".strip()
                if text and not text.startswith("<"):
                    prompts.append(" / ".join(text.split("\n"))[:PROMPT_CHARS])
            elif o.get("type") == "assistant" and isinstance(content, list):
                for c in content:
                    if c.get("type") == "tool_use" and c.get("name") in ("Edit", "Write"):
                        p = (c.get("input") or {}).get("file_path")
                        if p:
                            if p in files:
                                files.remove(p)
                            files.append(p)
    files.reverse()
    plans = [p for p in files if "\\.claude\\plans\\" in p.replace("/", "\\") and p.endswith(".md")]
    return {
        "prompts": prompts[-MAX_PROMPTS:],
        "files": files[:MAX_FILES],
        "plan": plans[0] if plans else None,
    }


def cleanup():
    backups = sorted(BACKUP_DIR.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in backups[KEEP:]:
        old.unlink()
    kept = {p.stem.split("_")[-1] for p in backups[:KEEP]}
    for state in BACKUP_DIR.glob("state_*.json"):
        if state.stem[len("state_"):][:8] not in kept:
            state.unlink()


def main():
    data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    transcript = Path(data["transcript_path"])
    session_id = data["session_id"]
    trigger = data.get("trigger", "unknown")

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    backup = BACKUP_DIR / f"{now:%Y%m%d-%H%M%S}_{trigger}_{session_id[:8]}.jsonl"
    shutil.copy2(transcript, backup)

    state = extract_state(transcript)
    state.update({"backup": str(backup), "trigger": trigger, "time": now.isoformat(timespec="seconds")})
    (BACKUP_DIR / f"state_{session_id}.json").write_text(
        json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    cleanup()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        with open(BACKUP_DIR / "hook-error.log", "a", encoding="utf-8") as log:
            log.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] precompact_backup\n{traceback.format_exc()}\n")
    sys.exit(0)
