# Slack 봇 백엔드 설정 (보고서용)

본 문서는 할 일 추출 에이전트를 **Slack 실시간 봇**으로 구동하기 위한 Slack 측(백엔드)
설정 절차를 정리한다. 추론 파이프라인은 그대로 두고 채널 어댑터만 추가하는 방식이므로,
아래 설정은 전적으로 Slack 앱 구성과 토큰·권한에 관한 것이다.

---

## 1. 구성 개요

- **연결 방식: Socket Mode** — 봇이 Slack에 WebSocket으로 연결한다. 외부에서 들어오는
  요청을 받는 **공개 URL(서버)이 필요 없다.** 로컬/사내에서 그대로 구동 가능.
- **트리거:** 슬래시 커맨드 `/taskmate` 또는 봇 멘션 `@TaskMate`.
- **동작:** 트리거 시점에 해당 채널의 최근 대화를 `conversations.history`로 조회해
  파이프라인에 넣고, 결과 보드를 같은 채널에 게시한다(별도 메시지 버퍼 없음).

---

## 2. Slack 앱 설정 절차

[api.slack.com/apps](https://api.slack.com/apps)에서 아래 순서로 진행한다.

### 2.1 앱 생성
**Create New App → From scratch** → 앱 이름 `TaskMate` 입력 → 설치할 워크스페이스 선택.
> 회사 워크스페이스가 앱 설치를 제한하면 별도 테스트 워크스페이스를 생성해 진행한다.

### 2.2 Socket Mode 활성화 + App-Level Token
**Settings → Socket Mode → 토글 ON.**
App-Level Token을 생성하고 scope `connections:write`를 부여한다.
→ 발급된 **`xapp-...`** 토큰 = `SLACK_APP_TOKEN`.

### 2.3 Bot Token Scopes(권한) 추가
**Features → OAuth & Permissions → Bot Token Scopes**에 다음을 추가한다.

| Scope | 용도 |
|-------|------|
| `commands` | `/taskmate` 슬래시 커맨드 수신 |
| `app_mentions:read` | 봇 멘션(`@TaskMate`) 이벤트 수신 |
| `channels:history` | 채널 최근 대화 조회(`conversations.history`) |
| `chat:write` | 결과 보드 메시지 게시 |
| `users:read` | 작성자 ID → 표시 이름 변환(미설정 시 이름이 `U…` ID로 표시됨) |

### 2.4 슬래시 커맨드 등록
**Features → Slash Commands → Create New Command.**

| 항목 | 값 |
|------|----|
| Command | `/taskmate` |
| Short Description | 이 채널의 최근 대화에서 할 일·담당자·기한을 정리해 보여줍니다 |
| Usage Hint | 비움 (선택 인자: `오늘`, `2h`, 담당자 이름) |
| Request URL | 비움 (Socket Mode가 처리) |

> 커맨드 이름은 코드의 `@app.command("/taskmate")`와 정확히 일치해야 한다.

### 2.5 이벤트 구독
**Features → Event Subscriptions → Enable Events → Subscribe to bot events**에
`app_mention`을 추가한다. (Socket Mode이므로 Request URL은 불필요.)

### 2.6 워크스페이스 설치 + Bot Token
**OAuth & Permissions → Install to Workspace** → 승인.
→ 발급된 **Bot User OAuth Token `xoxb-...`** = `SLACK_BOT_TOKEN`.
> 스코프를 추가/변경할 때마다 **Reinstall**해야 반영된다.

### 2.7 채널에 봇 초대
사용할 채널에서 `/invite @TaskMate`로 봇을 초대한다.
초대하지 않으면 대화 조회·게시가 `not_in_channel` 오류로 실패한다.

---

## 3. 환경 변수 (.env)

설정에서 얻은 토큰과 OpenAI 키를 프로젝트 루트 `.env`에 둔다.

```text
OPENAI_API_KEY=sk-...      # 파이프라인(LLM)용
SLACK_BOT_TOKEN=xoxb-...   # Bot User OAuth Token (2.6)
SLACK_APP_TOKEN=xapp-...   # App-Level Token, Socket Mode (2.2)
```

토큰은 코드·커밋·발표 화면에 노출하지 않으며 `.env`는 추적에서 제외한다.

---

## 4. 실행 및 사용

```bash
conda activate cloudai      # 또는 해당 가상환경
python slack_bot.py         # Socket Mode로 Slack에 연결, 대기 상태 유지
```

| 명령 | 동작 |
|------|------|
| `/taskmate` | 최근 대화 전체 정리 |
| `/taskmate 오늘` | 오늘 0시 이후 대화만 |
| `/taskmate 2h` | 최근 2시간 대화만 |
| `/taskmate 영희` | 담당자 '영희' 항목만 |
| `@TaskMate` 멘션 | 전체 정리 |

---

## 5. 백엔드 처리 흐름

```text
/taskmate (또는 멘션)
  → (Socket Mode 수신) handle_command / handle_mention
  → conversations.history 로 최근 메시지 조회
  → slack_adapter: Slack 메시지 → 카카오톡 포맷 raw_text 재조립
  → build_graph().invoke(): parse→extract→validate→resolve→assign→board
  → format_board: board → Block Kit 블록
  → say(): 같은 채널에 보드 게시
```

추론 파이프라인(그래프·노드·State)은 수정하지 않으며, Slack은 입력 어댑터
(`slack_adapter`)와 출력 어댑터(`format_board`)로만 연결된다.

---

## 6. 권한(스코프) ↔ 기능 대응

| 기능 | 필요한 스코프 |
|------|---------------|
| `/taskmate` 커맨드 수신 | `commands` |
| `@멘션` 트리거 | `app_mentions:read` + 이벤트 구독 |
| 채널 대화 읽기 | `channels:history` + 봇이 채널 멤버 |
| 보드 게시 | `chat:write` |
| 작성자 이름 표시 | `users:read` |

---

## 7. 자주 막히는 지점 (트러블슈팅)

| 증상 | 원인 | 해결 |
|------|------|------|
| 커맨드 생성 시 *"already in use"* | 워크스페이스에 같은 커맨드명이 이미 존재 | 다른 이름 사용(예: `/taskmate`) + 코드의 `@app.command` 일치 |
| `not_in_channel` 오류 | 봇이 해당 채널 멤버가 아님 | 채널에서 `/invite @TaskMate` |
| 담당자가 `U0B7…` ID로 표시 | `users:read` 스코프 없음 | `users:read` 추가 후 **Reinstall** |
| `token is invalid` / 시작 시 종료 | `.env`에 토큰 누락 또는 오타 | `SLACK_BOT_TOKEN`·`SLACK_APP_TOKEN` 확인 |
| 코드 수정이 반영 안 됨 | 봇이 이전 코드로 실행 중 | 봇 재시작(Ctrl+C 후 재실행) |
| 옛 대화가 결과에 섞임 | 최근 메시지를 매번 새로 조회 | `/taskmate 오늘`·`/taskmate 2h`로 범위 제한 또는 새 채널 |

---

## 8. 요약

1. **Socket Mode** 기반이라 공개 서버 없이 동작한다.
2. 설정 순서: 앱 생성 → Socket Mode/App Token → Bot Scopes → 슬래시 커맨드 → 이벤트 구독
   → 설치/Bot Token → 채널 초대.
3. 필요한 토큰 3개(`OPENAI_API_KEY`, `SLACK_BOT_TOKEN`, `SLACK_APP_TOKEN`)를 `.env`에 둔다.
4. 트리거 시 최근 대화를 조회해 기존 파이프라인으로 처리하고 보드를 채널에 게시한다.
