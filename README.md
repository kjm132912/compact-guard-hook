# compact-guard

Claude Code가 대화를 압축(`/compact` 또는 자동 압축)하면 세부 맥락이 요약으로 바뀌어 사라집니다. compact-guard는 압축 직전에 대화 기록을 백업하고, 압축 직후 "무슨 작업을 하고 있었는지"를 Claude에게 다시 알려 줍니다.

> Windows 전용입니다. hook이 `python` 명령으로 실행됩니다.

## 동작 방식

1. **PreCompact** (압축 직전)
   - 대화 기록(`.jsonl`)을 `<프로젝트>/.claude/compact-backups/`에 그대로 복사합니다.
   - 대화 기록에서 작업 상태를 뽑아 `state_<세션ID>.json`으로 저장합니다.
     - 최근 사용자 요청 5개(각 150자)
     - 수정하거나 만든 파일(최근 순, 최대 10개)
     - 마지막 계획 파일
   - 백업은 최근 5개만 남기고, 짝이 없는 상태 파일도 함께 지웁니다.
2. **SessionStart** (`compact` matcher, 압축 직후)
   - 상태 파일을 읽어 Claude의 맥락에 다시 넣습니다(최대 1,200자).
   - 화면에 `📦 작업 상태 복원됨 (백업: ...)` 한 줄을 표시합니다.

## 요구사항

- Windows
- Python 3.8 이상. `python` 명령이 PATH에 있어야 합니다.
- 추가 패키지는 필요 없습니다(표준 라이브러리만 사용).

## 설치

### GitHub에서 설치

```
/plugin marketplace add kjm132912/compact-guard-hook
/plugin install compact-guard@compact-guard-marketplace
```

### 로컬 폴더에서 설치 (개발·테스트용)

```
git clone https://github.com/kjm132912/compact-guard-hook.git
```

```
/plugin marketplace add <clone한 폴더의 전체 경로>
/plugin install compact-guard@compact-guard-marketplace
```

설치한 뒤 Claude Code를 다시 시작하세요. `/hooks`에서 `PreCompact`와 `SessionStart`가 등록됐는지 확인할 수 있습니다.

## 사용 예시

따로 명령할 것은 없습니다. 압축이 일어나면 자동으로 동작합니다.

**1. 압축 실행**

```
/compact
```

**2. 화면 표시**

```
PreCompact [python ".../hooks/precompact_backup.py"] completed successfully
📦 작업 상태 복원됨 (백업: 20261218-102538_manual_5ff0cd7f.jsonl)
```

**3. Claude에게 다시 들어가는 내용 (예시)**

```
[압축 전 작업 상태 - PreCompact hook 자동 추출, 2026-12-18T10:25:38, manual]
전체 대화 백업: C:\work\my-app\.claude\compact-backups\20261218-102538_manual_5ff0cd7f.jsonl
계획 파일: C:\Users\me\.claude\plans\login-refactor.md
최근 사용자 요청:
- 로그인 폼에 비밀번호 표시 토글 추가해줘
- 테스트도 같이 고쳐줘
수정/생성한 파일 (최근 순):
- C:\work\my-app\src\LoginForm.tsx
- C:\work\my-app\src\LoginForm.test.tsx
```

**4. 확인 질문**

압축 뒤에 "지금 무슨 작업 중이었지?"라고 물으면, Claude가 위 내용을 바탕으로 답합니다.

**5. 백업 폴더**

```
<프로젝트>/.claude/compact-backups/
├── 20261218-102538_manual_5ff0cd7f.jsonl   # 대화 기록 원본
├── state_5ff0cd7f-....json                 # 추출한 작업 상태
└── hook-error.log                          # 오류가 났을 때만 생김
```

## ⚠️ 보안 주의

- 백업 `.jsonl`은 대화 기록을 **수정 없이 그대로** 복사한 것입니다. 대화 중에 읽은 API 키, 비밀번호, 토큰도 원문으로 들어갑니다.
- Claude에게 다시 넣는 텍스트에서만 `key=`, `token=`, `password=`, `secret=` 같은 형태를 `***`로 가립니다.
- 프로젝트의 `.gitignore`에 아래 줄을 추가하세요. 백업 폴더는 공유하지 마세요.

```
.claude/compact-backups/
```

## 한계

- 작업 상태는 규칙으로 뽑습니다(LLM 호출 없음). 요청의 의도나 진행 정도까지는 요약하지 못합니다.
- 다시 넣는 내용은 1,200자에서 잘립니다.
- 스크립트에 오류가 나도 압축은 막지 않습니다(항상 exit 0). 오류는 `compact-backups/hook-error.log`에 남습니다.
- 같은 hook을 `settings.json`이나 `settings.local.json`에도 직접 등록해 두었다면 두 번 실행됩니다. 둘 중 하나만 사용하세요.

## 설정 바꾸기

`plugins/compact-guard/hooks/` 안 스크립트 맨 위의 상수를 고치면 됩니다.

| 파일 | 상수 | 기본값 | 의미 |
|---|---|---|---|
| `precompact_backup.py` | `KEEP` | 5 | 남길 백업 수 |
| `precompact_backup.py` | `MAX_PROMPTS` | 5 | 저장할 최근 요청 수 |
| `precompact_backup.py` | `PROMPT_CHARS` | 150 | 요청 하나당 글자 수 |
| `precompact_backup.py` | `MAX_FILES` | 10 | 저장할 파일 수 |
| `sessionstart_restore.py` | `LIMIT` | 1200 | 다시 넣는 글자 수 상한 |

## 구조

```
compact-guard-hook/
├── .claude-plugin/
│   └── marketplace.json
├── LICENSE
├── README.md
└── plugins/
    └── compact-guard/
        ├── .claude-plugin/
        │   └── plugin.json
        └── hooks/
            ├── hooks.json
            ├── precompact_backup.py
            └── sessionstart_restore.py
```

## 라이선스

[MIT](LICENSE)
