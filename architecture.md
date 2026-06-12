# ARCHITECTURE.md - 시스템·코드 구조

이 문서는 모듈 경계, 디렉터리 구조, State 표현, 그래프 조립 규칙을 정의한다.
노드별 상세 동작은 `PIPELINE.md`를 참고한다.

---

## 1. 기술 스택

| 영역 | 선택 | 이유 |
|------|------|------|
| 언어 | Python 3.11+ | 타입힌트와 라이브러리 호환성 |
| 그래프 | LangGraph | 조건 분기와 자기검증 루프 표현 |
| LLM | OpenAI `gpt-5` | 추출 품질 우선, 구조화 출력 지원 (reasoning 모델이라 temperature 미지정) |
| LLM 래퍼 | LangChain `langchain-openai` | 프롬프트와 구조화 출력 연결 |
| 검증 | Pydantic | LLM 응답 스키마 검증 |
| UI | Streamlit | Python 코드만으로 데모 UI 구현 |
| 환경 변수 | `python-dotenv` | API 키 분리 |

## 2. 디렉터리 구조

```text
team-task-agent/
├── README.md
├── CLAUDE.md
├── PIPELINE.md
├── docs/
│   ├── architecture.md
│   ├── develop-guide.md
│   └── framework-guide.md
├── requirements.txt
├── .env.example
├── .gitignore
├── app.py
├── run.py
├── src/
│   ├── __init__.py
│   ├── state.py
│   ├── llm.py
│   ├── graph.py
│   ├── deadline.py          # 한국어 기한 정규화, 우선순위 계산
│   ├── messages.py          # LLM 입력용 메시지 문자열 변환
│   ├── nodes/
│   │   ├── __init__.py
│   │   ├── parse.py
│   │   ├── extract.py
│   │   ├── validate.py
│   │   ├── resolve.py
│   │   ├── assign.py
│   │   └── board.py
│   └── prompts/
│       ├── extract_prompt.py
│       └── resolve_prompt.py
├── data/
│   └── samples/
│       ├── sample_chat_complete.txt
│       ├── sample_chat_resolvable.txt
│       └── sample_chat_review.txt
└── tests/
    ├── test_parse.py
    ├── test_extract.py
    ├── test_validate.py
    ├── test_resolve.py
    ├── test_assign.py
    └── test_board.py
```

## 3. 의존 방향

```text
app.py / run.py
       |
       v
   graph.py ------> nodes/*.py ------> state.py
                        |
                        +-----------> llm.py       (extract, resolve만)
                        +-----------> prompts/*.py (extract, resolve만)
                        +-----------> deadline.py  (assign만)
                        +-----------> messages.py  (extract, resolve만)
```

- `nodes/*`는 서로 import하지 않는다.
- 노드 간 데이터 전달은 State만 사용한다.
- OpenAI 관련 코드는 `llm.py`에 모은다.
- `parse`, `validate`, `assign`, `board`에서는 LLM을 호출하지 않는다.

## 4. State 표현

LangGraph State는 `TypedDict`, LLM 응답은 Pydantic 모델로 분리한다.

```python
from typing import Literal, Optional, TypedDict


class Message(TypedDict):
    speaker: str
    time: str
    text: str


class Task(TypedDict):
    id: str
    content: str
    assignee: Optional[str]
    deadline_raw: Optional[str]
    deadline: Optional[str]
    priority: Optional[Literal["high", "medium", "low"]]
    status: Literal["confirmed", "needs_review"]
    source_quote: str
    resolution_quotes: list[str]


class Gap(TypedDict):
    task_id: str
    type: Literal["assignee", "deadline"]


class ReviewItem(TypedDict):
    task_id: str
    type: Literal["assignee", "deadline", "deadline_normalization"]
    reason: str


class BoardGroup(TypedDict):
    assignee: str
    tasks: list[Task]


class BoardData(TypedDict):
    groups: list[BoardGroup]
    needs_review: list[ReviewItem]


class TeamTaskState(TypedDict):
    raw_text: str
    reference_date: str
    messages: list[Message]
    members: list[str]
    tasks: list[Task]
    gaps: list[Gap]
    needs_review: list[ReviewItem]
    iteration: int
    board: Optional[BoardData]
```

### 날짜 필드가 두 개인 이유

- `deadline_raw`: LLM이 대화에서 추출한 원문 표현. 예: `"수욜까지"`
- `deadline`: `assign`이 가능한 경우 `YYYY-MM-DD`로 바꾼 값
- `source_quote`: task를 처음 추출한 근거
- `resolution_quotes`: `resolve`가 누락 필드를 보완할 때 사용한 추가 근거

정규화하지 못하면 원문을 유지하고 `needs_review`에
`deadline_normalization` 항목을 추가한다. 보드에서는 ISO 날짜가 없을 때 원문을 표시한다.

`priority`는 `extract` 단계에서 `None`으로 시작한다. `assign`이 날짜 정규화 후
`"high"`, `"medium"`, `"low"` 중 하나로 채운다.

`status`도 같은 수명주기를 따른다. `extract`가 `"needs_review"`로 시작시키고,
`assign`이 마지막에 한 번 확정한다. 연결된 검토 항목이 없고 필수 필드가 모두 채워진
task만 `"confirmed"`가 되며, 그 외에는 `"needs_review"`로 남는다. 다른 노드는 이 값을
바꾸지 않는다. 이 규칙이 없으면 모든 task가 `extract`의 초기값 `"needs_review"`에
머물러 보드가 자동 확정값과 검토 필요값을 구분하지 못한다.

`board`는 담당자별 그룹과 전체 검토 항목을 함께 담는다. 담당자가 없는 task는
`assignee="담당자 미정"` 그룹에 포함한다.

## 5. 노드 반환 규칙

노드는 자신이 바꾼 필드만 반환한다.

```python
def validate(state: TeamTaskState) -> dict:
    gaps = find_gaps(state["tasks"], state["needs_review"])
    return {"gaps": gaps}
```

State 전체를 반환하지 않는다. 리스트 필드도 reducer 없이 갱신본을 통째로 반환한다.

## 6. 그래프 토폴로지

```text
START -> parse -> extract -> validate -> gap_check -----> assign -> board -> END
                                ^             |
                                |             |
                                +-- resolve <-+
```

```python
MAX_ITERATIONS = 2


def gap_check(state: TeamTaskState) -> str:
    if not state["gaps"]:
        return "assign"
    if state["iteration"] >= MAX_ITERATIONS:
        return "assign"
    return "resolve"
```

`resolve`가 해결하지 못한 gap은 `needs_review`에 기록한다. `validate`는 이미
`needs_review`에 있는 `(task_id, type)`을 다시 gap으로 만들지 않는다. 따라서 동일한
LLM 호출과 검토 항목 중복을 피할 수 있다.

LangGraph의 `recursion_limit`도 별도 안전망으로 설정한다.

## 7. 초기 State

```python
init_state = {
    "raw_text": text,
    "reference_date": "2026-06-02",
    "messages": [],
    "members": [],
    "tasks": [],
    "gaps": [],
    "needs_review": [],
    "iteration": 0,
    "board": None,
}

result = graph.invoke(init_state, {"recursion_limit": 20})
```

## 8. 의도적으로 미룬 기능

작업 의존성은 MVP State에 넣지 않는다. LLM이 작업 ID 생성 전에 `depends_on` ID를
반환할 수 없고, 내용 기반 매핑 후처리까지 추가하면 데모의 핵심보다 구현 부담이 커진다.

확장할 때는 LLM이 `depends_on_content`를 반환하고, 후처리 노드가 작업 ID로 매핑하도록
별도 설계한다.
