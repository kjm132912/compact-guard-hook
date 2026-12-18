import json
import os
import re
import sys
import traceback
from datetime import datetime
from pathlib import Path

BACKUP_DIR = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()) / ".claude" / "compact-backups"
LIMIT = 1200
SECRET = re.compile(r"(api[_-]?key|key|token|password|secret)\s*[=:]\s*[\"']?[^\"'\s&]+", re.IGNORECASE)


def find_state(session_id):
    exact = BACKUP_DIR / f"state_{session_id}.json"
    if exact.exists():
        return exact
    states = sorted(BACKUP_DIR.glob("state_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    return states[0] if states else None


def build_text(s):
    lines = [
        f"[압축 전 작업 상태 - PreCompact hook 자동 추출, {s['time']}, {s['trigger']}]",
        f"전체 대화 백업: {s['backup']}",
    ]
    if s.get("plan"):
        lines.append(f"계획 파일: {s['plan']}")
    if s["prompts"]:
        lines.append("최근 사용자 요청:")
        lines += [f"- {p}" for p in s["prompts"]]
    if s["files"]:
        lines.append("수정/생성한 파일 (최근 순):")
        lines += [f"- {f}" for f in s["files"]]
    text = SECRET.sub(r"\1=***", "\n".join(lines))
    if len(text) > LIMIT:
        text = text[: LIMIT - 8] + "\n…(생략)"
    return text


def main():
    data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    state_file = find_state(data.get("session_id", ""))
    if not state_file:
        return
    s = json.loads(state_file.read_text(encoding="utf-8"))
    print(json.dumps({
        "systemMessage": f"📦 작업 상태 복원됨 (백업: {Path(s['backup']).name})",
        "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": build_text(s)},
    }))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)
        with open(BACKUP_DIR / "hook-error.log", "a", encoding="utf-8") as log:
            log.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] sessionstart_restore\n{traceback.format_exc()}\n")
    sys.exit(0)
