"""Slack 실시간 봇 진입점 (Socket Mode).

`/taskmate` 슬래시 커맨드나 봇 멘션(@봇)이 들어오면, 해당 채널의 최근 대화를
가져와 기존 파이프라인으로 할 일 보드를 만들어 채널에 게시한다.

명령/멘션 트리거 방식이라 메시지를 따로 버퍼링하지 않고, 트리거 시점에
`conversations.history`로 최근 메시지를 한 번에 조회한다.

실행:
    python slack_bot.py

필요 환경 변수(.env):
    SLACK_BOT_TOKEN=xoxb-...   # OAuth Bot Token
    SLACK_APP_TOKEN=xapp-...   # App-Level Token (Socket Mode, connections:write)
    OPENAI_API_KEY=...         # 파이프라인용
"""

import os
from datetime import date

from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from run import make_initial_state
from src.channel.format_board import format_board_blocks
from src.channel.slack_adapter import slack_messages_to_raw_text
from src.graph import build_graph

# 트리거 시 조회할 최근 메시지 수
HISTORY_LIMIT = 200

load_dotenv()
app = App(token=os.environ.get("SLACK_BOT_TOKEN"))

# user_id -> 표시 이름 캐시 (users.info 호출 절감)
_name_cache: dict[str, str] = {}


def _make_resolver(client):
    def resolve(user_id: str) -> str:
        if user_id not in _name_cache:
            try:
                user = client.users_info(user=user_id)["user"]
                profile = user.get("profile", {})
                _name_cache[user_id] = (
                    profile.get("display_name") or user.get("real_name") or user_id
                )
            except Exception:
                _name_cache[user_id] = user_id
        return _name_cache[user_id]

    return resolve


def _run_and_post(client, channel_id: str, say) -> None:
    try:
        history = client.conversations_history(channel=channel_id, limit=HISTORY_LIMIT)
        raw_text = slack_messages_to_raw_text(
            history["messages"], _make_resolver(client)
        )
        if not raw_text.strip():
            say("정리할 대화가 없어요.")
            return

        state = make_initial_state(raw_text, date.today().isoformat())
        result = build_graph().invoke(state, {"recursion_limit": 20})
        say(blocks=format_board_blocks(result["board"]), text="팀 할 일 체크리스트")
    except Exception as exc:
        say(f"처리 중 오류가 발생했어요: {exc}")


@app.command("/taskmate")
def handle_command(ack, command, client, say):
    ack()
    _run_and_post(client, command["channel_id"], say)


@app.event("app_mention")
def handle_mention(event, client, say):
    _run_and_post(client, event["channel"], say)


if __name__ == "__main__":
    SocketModeHandler(app, os.environ.get("SLACK_APP_TOKEN")).start()
