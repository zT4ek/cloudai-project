# FRAMEWORK-GUIDE.md - LangGraph / LangChain 사용법

이 문서는 이 프로젝트 구현에 필요한 최소 패턴만 정리한다.

공식 문서:

- OpenAI 모델: https://platform.openai.com/docs/models/gpt-4o-mini
- LangChain `ChatOpenAI`: https://docs.langchain.com/oss/python/integrations/chat/openai
- LangGraph: https://docs.langchain.com/oss/python/langgraph/overview

---

## 1. LangChain과 LangGraph

- LangChain은 OpenAI 호출, 프롬프트, 구조화 출력을 연결한다.
- LangGraph는 노드가 공유 State를 갱신하도록 연결하고 조건 분기와 루프를 만든다.

이 프로젝트에서 LangGraph를 쓰는 핵심 이유는 `validate -> resolve -> validate` 루프다.

## 2. LLM 팩토리

```python
# src/llm.py
from langchain_openai import ChatOpenAI


def get_llm() -> ChatOpenAI:
    return ChatOpenAI(model="gpt-4o-mini", temperature=0)
```

모델 변경은 이 파일에서만 한다.

## 3. 구조화 출력 스키마

```python
# src/state.py 일부
from typing import Literal, Optional
from pydantic import BaseModel, Field


class ExtractedTask(BaseModel):
    content: str = Field(description="할 일 내용")
    assignee: Optional[str] = Field(default=None, description="담당자")
    deadline_raw: Optional[str] = Field(default=None, description="기한 원문")
    source_quote: str = Field(description="근거가 된 실제 대화 한 줄")


class ExtractResult(BaseModel):
    tasks: list[ExtractedTask]


class ResolveDecision(BaseModel):
    task_id: str
    field: Literal["assignee", "deadline"]
    value: Optional[str] = None
    confident: bool
    reason: str
    source_quote: Optional[str] = None


class ResolveResult(BaseModel):
    decisions: list[ResolveDecision]
```

OpenAI의 네이티브 JSON Schema 구조화 출력을 명시한다.

```python
structured_llm = get_llm().with_structured_output(
    ExtractResult,
    method="json_schema",
)
```

수동 `json.loads`는 사용하지 않는다.

## 4. extract 패턴

```python
# src/messages.py
def format_messages(messages: list[dict]) -> str:
    return "\n".join(
        f"[{message['time']}] {message['speaker']} : {message['text']}"
        for message in messages
    )
```

```python
# src/nodes/extract.py 개념 코드
from src.llm import get_llm
from src.messages import format_messages
from src.prompts.extract_prompt import extract_prompt
from src.state import ExtractResult, TeamTaskState


def build_extract_chain():
    return extract_prompt | get_llm().with_structured_output(
        ExtractResult,
        method="json_schema",
    )


def extract(state: TeamTaskState) -> dict:
    chain = build_extract_chain()
    result = chain.invoke({
        "conversation": format_messages(state["messages"]),
        "members": ", ".join(state["members"]),
    })

    tasks = []
    for index, item in enumerate(result.tasks, start=1):
        tasks.append({
            "id": f"T{index:03d}",
            "content": item.content,
            "assignee": item.assignee,
            "deadline_raw": item.deadline_raw,
            "deadline": None,
            "priority": None,  # assign이 날짜 정규화 후 채운다.
            "status": "needs_review",
            "source_quote": item.source_quote,
            "resolution_quotes": [],
        })
    return {"tasks": tasks}
```

작업 ID는 LLM이 아니라 코드가 만든다.

## 5. validate 패턴

```python
# src/nodes/validate.py 개념 코드
def validate(state: TeamTaskState) -> dict:
    reviewed = {
        (item["task_id"], item["type"])
        for item in state["needs_review"]
    }
    gaps = []

    for task in state["tasks"]:
        if task["assignee"] is None and (task["id"], "assignee") not in reviewed:
            gaps.append({"task_id": task["id"], "type": "assignee"})
        if task["deadline_raw"] is None and (task["id"], "deadline") not in reviewed:
            gaps.append({"task_id": task["id"], "type": "deadline"})

    return {"gaps": gaps}
```

검토 대상으로 확정된 gap은 다시 LLM에 보내지 않는다.

## 6. resolve 패턴

```python
# src/nodes/resolve.py 개념 코드
from src.llm import get_llm
from src.messages import format_messages
from src.prompts.resolve_prompt import resolve_prompt
from src.state import ResolveResult, TeamTaskState


def build_resolve_chain():
    return resolve_prompt | get_llm().with_structured_output(
        ResolveResult,
        method="json_schema",
    )


def call_resolve_llm(state: TeamTaskState) -> ResolveResult:
    return build_resolve_chain().invoke({
        "members": ", ".join(state["members"]),
        "gaps": "\n".join(
            f"{gap['task_id']} / {gap['type']}"
            for gap in state["gaps"]
        ),
        "conversation": format_messages(state["messages"]),
    })


def resolve(state: TeamTaskState) -> dict:
    tasks = [dict(task) for task in state["tasks"]]
    reviews = list(state["needs_review"])
    review_keys = {(item["task_id"], item["type"]) for item in reviews}
    by_id = {task["id"]: task for task in tasks}
    expected = {(gap["task_id"], gap["type"]) for gap in state["gaps"]}
    returned = set()
    message_texts = {message["text"] for message in state["messages"]}

    def add_review_once(key: tuple[str, str], reason: str) -> None:
        if key not in review_keys:
            reviews.append({
                "task_id": key[0],
                "type": key[1],
                "reason": reason,
            })
            review_keys.add(key)

    result = call_resolve_llm(state)
    for decision in result.decisions:
        key = (decision.task_id, decision.field)
        if key not in expected or decision.task_id not in by_id:
            continue
        returned.add(key)

        if (
            decision.confident
            and decision.value
            and decision.source_quote in message_texts
        ):
            task = by_id[decision.task_id]
            if decision.field == "assignee":
                task["assignee"] = decision.value
            elif decision.field == "deadline":
                task["deadline_raw"] = decision.value
            task["resolution_quotes"].append(decision.source_quote)
        else:
            add_review_once(key, decision.reason)

    for key in expected - returned:
        add_review_once(key, "LLM이 보완 결정을 반환하지 않음")

    return {
        "tasks": tasks,
        "needs_review": reviews,
        "iteration": state["iteration"] + 1,
    }
```

존재하지 않는 task ID와 요청하지 않은 필드는 무시한다. `source_quote`가 실제 메시지에
포함되지 않거나 입력 gap에 대한 decision이 빠졌으면 값을 채우지 않고 검토 항목으로 남긴다.

## 7. 그래프 조립

```python
# src/graph.py
from langgraph.graph import END, START, StateGraph
from src.state import TeamTaskState
from src.nodes.assign import assign
from src.nodes.board import board
from src.nodes.extract import extract
from src.nodes.parse import parse
from src.nodes.resolve import resolve
from src.nodes.validate import validate

MAX_ITERATIONS = 2


def gap_check(state: TeamTaskState) -> str:
    if not state["gaps"] or state["iteration"] >= MAX_ITERATIONS:
        return "assign"
    return "resolve"


def build_graph():
    graph = StateGraph(TeamTaskState)
    graph.add_node("parse", parse)
    graph.add_node("extract", extract)
    graph.add_node("validate", validate)
    graph.add_node("resolve", resolve)
    graph.add_node("assign", assign)
    graph.add_node("board", board)

    graph.add_edge(START, "parse")
    graph.add_edge("parse", "extract")
    graph.add_edge("extract", "validate")
    graph.add_conditional_edges(
        "validate",
        gap_check,
        {"resolve": "resolve", "assign": "assign"},
    )
    graph.add_edge("resolve", "validate")
    graph.add_edge("assign", "board")
    graph.add_edge("board", END)
    return graph.compile()
```

호출부에서도 안전망을 둔다.

```python
result = build_graph().invoke(init_state, {"recursion_limit": 20})
```

## 8. 날짜 정규화와 우선순위

`assign`은 `src/deadline.py`의 작은 규칙 함수만 사용한다. 범위 밖 표현은 억지로
해석하지 않고 `deadline_normalization` 검토 항목으로 보낸다.

```python
# src/deadline.py 개념 코드
from datetime import date, timedelta
import re

WEEKDAY_ALIASES = {
    "월": 0, "월요일": 0, "월욜": 0,
    "화": 1, "화요일": 1, "화욜": 1,
    "수": 2, "수요일": 2, "수욜": 2,
    "목": 3, "목요일": 3, "목욜": 3,
    "금": 4, "금요일": 4, "금욜": 4,
    "토": 5, "토요일": 5, "토욜": 5,
    "일": 6, "일요일": 6, "일욜": 6,
}


def next_weekday(reference: date, weekday: int) -> date:
    days = (weekday - reference.weekday()) % 7
    return reference + timedelta(days=days)


def normalize_deadline(raw: str, reference: date) -> date | None:
    text = raw.strip().removesuffix("까지").strip()
    if text == "오늘":
        return reference
    if text == "내일":
        return reference + timedelta(days=1)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return date.fromisoformat(text)

    if text in WEEKDAY_ALIASES:
        return next_weekday(reference, WEEKDAY_ALIASES[text])

    for prefix, week_offset in (("이번 주 ", 0), ("다음 주 ", 1)):
        if text.startswith(prefix):
            weekday_text = text.removeprefix(prefix)
            if weekday_text not in WEEKDAY_ALIASES:
                return None
            monday = reference - timedelta(days=reference.weekday())
            candidate = monday + timedelta(
                days=week_offset * 7 + WEEKDAY_ALIASES[weekday_text]
            )
            if week_offset == 0 and candidate < reference:
                return None
            return candidate
    return None


def calculate_priority(deadline: date | None, reference: date) -> str:
    if deadline is None:
        return "low"
    days_left = (deadline - reference).days
    if days_left <= 3:
        return "high"
    if days_left <= 7:
        return "medium"
    return "low"
```

MVP에서는 과거 날짜도 `high`로 표시한다. 마감 초과 여부를 따로 보여주는 기능은 확장
범위로 남긴다.

`assign`은 필수 필드에 대한 마지막 안전망도 둔다.

```python
def add_missing_required_reviews(tasks: list[dict], reviews: list[dict]) -> list[dict]:
    review_keys = {(item["task_id"], item["type"]) for item in reviews}
    for task in tasks:
        for field, value in (
            ("assignee", task["assignee"]),
            ("deadline", task["deadline_raw"]),
        ):
            key = (task["id"], field)
            if value is None and key not in review_keys:
                reviews.append({
                    "task_id": task["id"],
                    "type": field,
                    "reason": "필수 필드가 비어 있음",
                })
                review_keys.add(key)
    return reviews
```

## 9. board 반환 구조

```python
# src/nodes/board.py 개념 코드
def board(state: TeamTaskState) -> dict:
    groups_by_assignee = {}
    for task in state["tasks"]:
        assignee = task["assignee"] or "담당자 미정"
        groups_by_assignee.setdefault(assignee, []).append(task)

    groups = [
        {"assignee": assignee, "tasks": tasks}
        for assignee, tasks in groups_by_assignee.items()
    ]
    return {
        "board": {
            "groups": groups,
            "needs_review": state["needs_review"],
        }
    }
```

`app.py`는 `board["groups"]`를 담당자별 섹션으로 렌더링하고,
`board["needs_review"]`를 별도 확인 필요 목록으로 표시한다.

## 10. 프롬프트 골격

- 추정할 수 없으면 `None`을 반환하도록 명시한다.
- 실제 대화의 `source_quote`를 요구한다.
- 최신 발언이 이전 발언을 번복하면 최신 발언을 우선하도록 명시한다.
- 예시는 2~3개만 둔다.

```python
# src/prompts/extract_prompt.py 개념 코드
from langchain_core.prompts import ChatPromptTemplate

extract_prompt = ChatPromptTemplate.from_messages([
    ("system",
     "팀 단톡 대화에서 실행할 일을 추출한다. 팀원: {members}. "
     "담당자나 기한을 알 수 없으면 None으로 둔다. "
     "source_quote는 반드시 실제 대화의 한 문장이어야 한다. "
     "명확한 번복이 있으면 최신 발언을 따른다."),
    ("human",
     "예시 1:\n[오후 2:15] 영희 : 내가 PPT 할게 수욜까지\n"
     "결과: PPT 만들기 / 영희 / 수욜까지\n\n"
     "예시 2:\n[오후 3:00] 민수 : 자료조사도 해야 해\n"
     "결과: 자료조사 / None / None\n\n"
     "대화:\n{conversation}"),
])
```

```python
# src/prompts/resolve_prompt.py 개념 코드
resolve_prompt = ChatPromptTemplate.from_messages([
    ("system",
     "누락된 task 필드를 대화 근거로만 보완한다. "
     "근거가 충분하지 않으면 confident=False로 답한다. "
     "source_quote는 반드시 실제 대화의 한 문장이어야 한다."),
    ("human",
     "예시:\n"
     "누락 항목: T002 / assignee\n"
     "대화: [오후 3:10] 철수 : 자료조사는 내가 할게\n"
     "결과: value='철수', confident=True, "
     "source_quote='자료조사는 내가 할게'\n\n"
     "팀원: {members}\n누락 항목:\n{gaps}\n\n대화:\n{conversation}"),
])
```

## 11. 흔한 실수

| 증상 | 원인 | 해결 |
|------|------|------|
| 같은 gap을 반복 호출 | 검토 항목을 validate가 다시 gap으로 만듦 | `(task_id, type)` 제외 |
| 일부 gap이 사라짐 | resolve 응답에 decision이 누락됨 | 누락 gap을 `needs_review`에 추가 |
| 날짜 변환 결과가 이상함 | 기준일이 없음 | `reference_date` 입력 |
| LLM이 없는 task ID를 참조 | LLM이 ID 생성과 연결을 함께 담당 | 코드에서 순차 ID 부여 |
| 다른 State 값이 사라짐 | 노드가 State 전체 반환 | 변경한 필드만 반환 |
| 출력 파싱이 깨짐 | 수동 JSON 파싱 | Pydantic 구조화 출력 사용 |
