# DEVELOP-GUIDE.md - 개발 환경·워크플로우

이 문서는 혼자 구현할 때 필요한 셋업, 실행, 테스트 순서를 정리한다.

---

## 1. 사전 요구사항

- Python 3.11+
- Git
- OpenAI API 키

## 2. 최초 셋업

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

`.env`에 API 키를 입력한다.

```text
OPENAI_API_KEY=sk-...
```

## 3. 의존성

`requirements.txt`는 직접 사용하는 패키지의 버전을 명시해 관리한다.

```text
langgraph
langchain
langchain-openai
pydantic
python-dotenv
streamlit
slack-bolt
pytest
```

`slack-bolt`는 Slack 실시간 봇(`slack_bot.py`)에만 쓰인다. 봇을 사용하지 않으면
설치하지 않아도 파일 업로드 데모(Streamlit)와 테스트는 동작한다.

처음 설치 후 실제 동작을 확인하고 호환되는 버전으로 고정한다. `pip freeze` 전체 결과를
그대로 덮어쓰면 사용하지 않는 전이 의존성까지 섞이므로, 이 프로젝트가 직접 사용하는
패키지를 중심으로 정리한다.

## 4. 비밀 관리

`.env.example`:

```text
OPENAI_API_KEY=

# Slack 실시간 봇(slack_bot.py)용. 봇을 쓰지 않으면 비워둬도 된다.
SLACK_BOT_TOKEN=
SLACK_APP_TOKEN=
```

`.gitignore`:

```text
.venv/
.env
__pycache__/
*.pyc
.pytest_cache/
.DS_Store
```

API 키는 코드, 문서, 커밋 메시지, 발표 화면에 넣지 않는다. 노출된 키는 즉시 폐기하고
재발급한다.

## 5. 실행

CLI:

```bash
python run.py data/samples/sample_chat_review.txt --reference-date 2026-06-02
```

Streamlit:

```bash
streamlit run app.py
```

UI에서는 파일과 기준일을 함께 입력받는다.

Slack 실시간 봇 (MVP 이후 확장):

```bash
python slack_bot.py
```

`SLACK_BOT_TOKEN`, `SLACK_APP_TOKEN`, `OPENAI_API_KEY`가 `.env`에 있어야 한다.
채널에서 `/taskmate` 슬래시 커맨드나 봇 멘션(`@봇`)이 들어오면 최근 대화를 조회해
보드를 게시한다. Socket Mode라 공개 URL은 필요 없고, Streamlit 데모와 별개 진입점으로
공존한다. 봇 구동 전 Slack 앱 설정이 필요하다.

| 단계 | 내용 |
|------|------|
| Socket Mode | 켜고 App-Level Token(`xapp-`, scope `connections:write`) 발급 |
| Bot Token Scopes | `app_mentions:read`, `channels:history`, `chat:write`, `commands` |
| Slash Commands | `/taskmate` 생성 |
| Event Subscriptions | bot event `app_mention` 구독 |
| Install | 워크스페이스 설치 후 Bot Token(`xoxb-`) 획득, 채널에 `/invite @봇` |

`run.py`는 최소한 아래 인터페이스로 시작한다.

```python
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("chat_file")
parser.add_argument("--reference-date", required=True)
args = parser.parse_args()
```

## 6. 개발 순서

한 노드씩 구현하고 단독 테스트를 붙인다.

1. `state.py`: TypedDict와 Pydantic 스키마 작성
2. `parse`: 샘플 export 파싱
3. `extract`: 구조화 출력 연결
4. `validate`: 누락 검사와 검토 항목 제외
5. `resolve`: 보완과 중복 없는 검토 항목 기록
6. `assign`: 제한적 날짜 정규화와 상태 계산
7. `board`: 표시용 데이터 구성
8. `graph.py`, `run.py`: end-to-end 통합
9. `app.py`: 데모 UI

## 7. 테스트

```bash
pytest
```

최소 테스트:

| 테스트 | 확인 내용 |
|--------|-----------|
| `test_parse.py` | 화자, 시각, 본문, 멤버 추출, 날짜 헤더·빈 줄 skip |
| `test_extract.py` | mock 응답을 task로 매핑 |
| `test_validate.py` | 누락 탐지, 기존 검토 항목 제외 |
| `test_resolve.py` | 근거 유무에 따른 보완 또는 검토 처리, decision 누락, 중복 방지 |
| `test_assign.py` | 기준일 기반 날짜 변환, 실패·필수 필드 누락 시 검토 항목 생성 |
| `test_board.py` | 담당자별 그룹, `"담당자 미정"` 그룹, 반환 구조 |

`extract`, `resolve` 테스트에서는 실제 API를 반복 호출하지 않는다. LLM 응답을 mock으로
고정해 노드 로직을 검증하고, 별도로 샘플 3개를 실제 모델로 수동 점검한다.

`resolve`도 `build_resolve_chain()`을 분리하고 같은 방식으로 patch한다. 특히 LLM 응답이
입력 gap 일부를 빠뜨렸을 때 해당 항목이 `needs_review`에 남는지 테스트한다.

노드 내부에서 체인 생성 함수를 분리하면 테스트가 단순해진다.

```python
# src/nodes/extract.py
def build_extract_chain():
    return extract_prompt | get_llm().with_structured_output(
        ExtractResult,
        method="json_schema",
    )
```

```python
# tests/test_extract.py
from unittest.mock import patch

from src.nodes.extract import extract
from src.state import ExtractResult, ExtractedTask


def test_extract_maps_llm_output(fake_state):
    mock_result = ExtractResult(tasks=[
        ExtractedTask(
            content="PPT 만들기",
            assignee="영희",
            deadline_raw="수욜까지",
            source_quote="내가 PPT 할게 수욜까지",
        )
    ])
    with patch("src.nodes.extract.build_extract_chain") as build_chain:
        build_chain.return_value.invoke.return_value = mock_result
        out = extract(fake_state)
    assert out["tasks"][0]["content"] == "PPT 만들기"
```

## 8. Git 사용

혼자 구현하므로 PR 규칙과 파일별 담당자 규칙은 두지 않는다.

- `main`이 실행 가능한 상태를 유지하도록 작은 단위로 커밋한다.
- 큰 변경은 필요하면 `feat/<topic>` 브랜치에서 진행한다.
- `.env`가 추적되지 않는지 커밋 전에 확인한다.

## 9. Definition of Done

| 단계 | 완료 조건 |
|------|-----------|
| 파싱 | 데모 파일의 메시지가 순서대로 분리된다 |
| 추출 | 명백한 task와 `source_quote`가 생성된다 |
| 검증 | 누락 필드와 검토 완료 gap이 구분된다 |
| 보완 | 근거 있는 값만 채우고, 나머지는 검토 표시된다 |
| 정리 | 날짜와 상태가 일관된 형식으로 표시된다 |
| UI | 업로드부터 보드 출력까지 한 화면에서 시연된다 |
