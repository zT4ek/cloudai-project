# BUILD-PLAN.md - 구현 파이프라인 · 문서 참고 맵

이 문서는 코드를 **어떤 순서로 작성하는지**(구현 파이프라인)와, 각 단계에서 **어느 문서의
어느 절을 봐야 하는지**(참고 맵)를 명시한다. 세부 내용은 각 원본 문서를 단일 출처로
삼고, 이 문서는 중복 서술하지 않고 가리키기만 한다.

상세 노드 동작은 `PIPELINE.md`, 코드 배치·State·그래프는 `architecture.md`, 환경·실행·
테스트는 `develop-guide.md`, 코드 골격은 `framework-guide.md`, 범위·결정은 `CLAUDE.md`를
본다.

---

## 1. 문서 역할 한눈에

| 문서 | 다루는 것 | 보는 시점 |
|------|-----------|-----------|
| `CLAUDE.md` | 개발 원칙, 확정 결정, MVP 포함·제외 범위 | "이걸 만들어도 되나?"를 판단할 때 |
| `PIPELINE.md` | 노드별 입력·처리·출력·성공 기준, 날짜 규칙 표 | 노드 하나의 동작을 정의·검증할 때 |
| `architecture.md` | 디렉터리 구조, 의존 방향, State 스키마, 그래프 토폴로지 | 파일을 어디에 두고 무엇을 반환할지 정할 때 |
| `framework-guide.md` | LangChain/LangGraph 최소 패턴, 코드 골격 | 실제 코드를 칠 때 (골격은 예시이지 사양이 아니다) |
| `develop-guide.md` | 셋업, 실행, 테스트, 개발 순서, DoD | 환경을 만들거나 테스트를 붙일 때 |

## 2. 충돌 시 우선순위

문서가 서로 다르게 말하면 아래 순서로 따른다.

1. `CLAUDE.md` — 범위와 확정 결정 (무엇을 만들지)
2. `PIPELINE.md` — 노드의 정확한 동작과 성공 기준
3. `architecture.md` — 구조, State 스키마, 노드 반환 규칙, 그래프
4. `framework-guide.md` — 코드 골격 (개념 코드이며, 위 문서와 충돌하면 위가 우선)
5. `develop-guide.md` — 환경·워크플로우

`framework-guide.md`의 코드는 "개념 코드"로 표기돼 있다. 사양은 `PIPELINE.md`·
`architecture.md`이고, 골격은 출발점일 뿐이다.

## 3. 모든 단계에 공통으로 적용되는 규칙

코딩 전에 한 번 읽고, 매 단계에서 위반하지 않는다. 출처: `CLAUDE.md §1`,
`architecture.md §3·§5`.

- 각 노드는 `state -> 부분 dict`이며 **자신이 바꾼 필드만 반환**한다. State 전체를 반환하지 않는다.
- `nodes/*`는 **서로 import하지 않는다.** 노드 간 전달은 State로만 한다.
- **LLM 호출은 `extract`, `resolve`에만** 둔다. `parse`, `validate`, `assign`, `board`는 규칙 기반.
- 구조화 출력은 Pydantic + `with_structured_output(..., method="json_schema")`. 수동 `json.loads` 금지.
- 작업 ID(`T001`…)는 LLM이 아니라 **코드가 순차 부여**한다.
- 요청되지 않은 기능은 추가하지 않는다. 불명확하면 이름 붙여 확인 후 구현한다.
- 작은 샘플·테스트로 확인한 뒤 다음 단계로 넘어간다.

의존 방향(누가 누구를 import하는지)은 `architecture.md §3`을 그대로 따른다.

---

## 4. 구현 파이프라인

순서는 `CLAUDE.md §7`·`develop-guide.md §6`을 따르되, 노드가 필요로 하는 지원 모듈
(`llm`, `messages`, `prompts`, `deadline`)을 사용 직전에 끼워 넣는다. 각 단계는 앞 단계가
끝나야 시작한다.

### Phase A — 기반

#### Step 0 — 환경 셋업
- **산출물:** `.venv`, `requirements.txt`, `.env`(키 입력), `.env.example`, `.gitignore`
- **할 일:** 가상환경 생성, 의존성 설치, OpenAI 키 입력, `.env` 미추적 확인
- **참고:** [develop-guide.md §1–§5](develop-guide.md)
- **완료 기준:** `python -c "import langgraph, langchain_openai, streamlit"`가 통과한다.

#### Step 1 — `src/state.py`
- **산출물:** `TeamTaskState` 등 `TypedDict`와 LLM용 Pydantic 모델
- **할 일:** State `TypedDict`(`Message`, `Task`, `Gap`, `ReviewItem`, `BoardGroup`,
  `BoardData`, `TeamTaskState`)와 응답 스키마(`ExtractedTask`, `ExtractResult`,
  `ResolveDecision`, `ResolveResult`)를 정의한다. State와 LLM 응답 모델을 분리한다.
- **참고:** [architecture.md §4](architecture.md)(필드 정의·날짜 필드가 두 개인 이유),
  [framework-guide.md §3](framework-guide.md)(Pydantic 스키마)
- **완료 기준:** import 시 오류가 없고, `Task`의 `status`/`priority` 타입이 문서와 일치한다.

#### Step 2 — `data/samples/*.txt`
- **산출물:** `sample_chat_complete.txt`, `sample_chat_resolvable.txt`, `sample_chat_review.txt`
- **할 일:** 지원 포맷(단일 행 `[오후 2:15] 영희 : 본문`)으로만 3종 샘플을 만든다.
  완전·보완가능·검토필요 시나리오를 각각 담는다. 멀티라인 메시지는 넣지 않는다.
- **참고:** [PIPELINE.md §5](PIPELINE.md)(샘플 목적), [PIPELINE.md §3.1](PIPELINE.md)(지원 포맷),
  [PIPELINE.md §4](PIPELINE.md)(흐름 예시)
- **완료 기준:** 세 파일이 서로 다른 시나리오를 명확히 보여준다.

### Phase B — 규칙 기반 입력 (`parse`, `extract`)

#### Step 3 — `src/nodes/parse.py`
- **산출물:** `parse(state) -> {"messages", "members"}`
- **할 일:** 단일 행 포맷을 정규식으로 파싱해 화자·시각·본문 분리, 첨부/빈 메시지 제거,
  등장 순서 유지, 멤버 중복 제거. 날짜 헤더·빈 줄은 조용히 skip, 그 외 비어 있지 않은
  비매칭 줄은 `logging.warning` 후 skip. LLM 호출 없음.
- **참고:** [PIPELINE.md §3.1](PIPELINE.md), [architecture.md §5](architecture.md)(반환 규칙)
- **테스트:** `tests/test_parse.py` — 화자·시각·본문·멤버, 날짜 헤더·빈 줄 skip
  ([develop-guide.md §7](develop-guide.md))

#### Step 4 — `src/llm.py`
- **산출물:** `get_llm() -> ChatOpenAI`
- **할 일:** `gpt-4o-mini`, `temperature=0` 팩토리. 모델 변경은 이 파일에서만.
- **참고:** [framework-guide.md §2](framework-guide.md), [CLAUDE.md §4](CLAUDE.md)(모델 결정)
- **완료 기준:** 다른 모듈이 OpenAI를 직접 import하지 않는다.

#### Step 5 — `src/messages.py`
- **산출물:** `format_messages(messages) -> str`
- **할 일:** State의 메시지 리스트를 `[시각] 화자 : 본문` 한 줄씩으로 직렬화. `extract`,
  `resolve`의 LLM 입력에 쓰인다.
- **참고:** [framework-guide.md §4](framework-guide.md), [architecture.md §3](architecture.md)(의존 방향)

#### Step 6 — `src/prompts/extract_prompt.py`
- **산출물:** `extract_prompt` (`ChatPromptTemplate`)
- **할 일:** 추정 불가 시 `None` 반환 명시, 실제 대화의 `source_quote` 요구, 최신 발언
  우선 명시, 예시 2~3개. 입력 변수: `members`, `conversation`.
- **참고:** [framework-guide.md §10](framework-guide.md)
- **완료 기준:** 프롬프트 변수명이 `extract` 호출부와 일치한다.

#### Step 7 — `src/nodes/extract.py`
- **산출물:** `build_extract_chain()`, `extract(state) -> {"tasks"}`
- **할 일:** 구조화 출력으로 할 일 후보를 받아 코드가 `T001` 순차 ID 부여,
  `deadline`/`priority`는 `None`, `status`는 `"needs_review"`로 초기화,
  `resolution_quotes`는 빈 리스트. 체인 생성 함수를 분리해 테스트에서 patch 가능하게 한다.
- **참고:** [PIPELINE.md §3.2](PIPELINE.md), [framework-guide.md §3·§4](framework-guide.md)
- **테스트:** `tests/test_extract.py` — `build_extract_chain`을 mock해 응답→task 매핑 검증.
  실제 API 미호출 ([develop-guide.md §7](develop-guide.md))

### Phase C — 자기검증 루프 (`validate`, `resolve`)

#### Step 8 — `src/nodes/validate.py`
- **산출물:** `validate(state) -> {"gaps"}`
- **할 일:** `assignee is None` → assignee gap, `deadline_raw is None` → deadline gap.
  이미 `needs_review`에 있는 `(task_id, type)`은 다시 gap으로 만들지 않는다. LLM 호출 없음.
- **참고:** [PIPELINE.md §3.3](PIPELINE.md), [framework-guide.md §5](framework-guide.md)
- **테스트:** `tests/test_validate.py` — 누락 탐지, 기존 검토 항목 제외

#### Step 9 — `src/prompts/resolve_prompt.py`
- **산출물:** `resolve_prompt` (`ChatPromptTemplate`)
- **할 일:** 대화 근거로만 보완, 근거 부족 시 `confident=False`, `source_quote`는 실제 대화
  한 문장. 입력 변수: `members`, `gaps`, `conversation`.
- **참고:** [framework-guide.md §10](framework-guide.md)

#### Step 10 — `src/nodes/resolve.py`
- **산출물:** `build_resolve_chain()`, `call_resolve_llm(state)`,
  `resolve(state) -> {"tasks", "needs_review", "iteration"}`
- **할 일:** gap마다 보완값 요청. `confident=True`이고 `source_quote`가 **실제 메시지 본문에
  존재**하면 해당 필드(`assignee` 또는 `deadline_raw`)를 채우고 `resolution_quotes`에 근거
  추가. 아니면 `(task_id, type)` 중복 없이 `needs_review`에 추가. LLM이 빠뜨린 입력 gap은
  이유와 함께 `needs_review`에 추가. 없는 task ID·요청 안 한 필드는 무시. 끝에 `iteration += 1`.
- **참고:** [PIPELINE.md §3.4](PIPELINE.md), [framework-guide.md §6](framework-guide.md)
- **테스트:** `tests/test_resolve.py` — 근거 유무에 따른 보완/검토, decision 누락 시 검토 항목
  유지, 중복 방지. `build_resolve_chain` patch ([develop-guide.md §7](develop-guide.md))

### Phase D — 정리·시각화 (`assign`, `board`)

#### Step 11 — `src/deadline.py`
- **산출물:** `normalize_deadline(raw, reference)`, `calculate_priority(deadline, reference)`,
  `next_weekday(...)`, `add_missing_required_reviews(...)`
- **할 일:** 표준 `datetime`만으로 지원 표현(오늘·내일·요일·이번 주/다음 주 요일·ISO)만
  정규화, 범위 밖은 `None`. 우선순위 3/7일 규칙. 별도 날짜 파싱 라이브러리 금지.
- **참고:** [framework-guide.md §8](framework-guide.md), [PIPELINE.md §3.5 표](PIPELINE.md)(입력 표현 매핑)

#### Step 12 — `src/nodes/assign.py`
- **산출물:** `assign(state) -> {"tasks", "needs_review"}`
- **할 일:** `deadline_raw`를 가능하면 ISO로 정규화(`reference_date`를 `date`로 변환해 사용),
  실패 시 원문 보존 + `deadline_normalization` 검토 항목. 우선순위 부여. 필수 필드 빈 항목에
  대한 안전망 검토 추가. **그다음 마지막에 `status` 확정**: 연결된 검토 항목이 없고
  `assignee`·`deadline_raw`가 모두 채워졌으면 `"confirmed"`, 아니면 `"needs_review"`.
  (이 status 규칙이 빠지면 모든 task가 `needs_review`에 머문다.) LLM 호출 없음.
- **참고:** [PIPELINE.md §3.5](PIPELINE.md)(특히 status 확정 규칙), [framework-guide.md §8](framework-guide.md),
  [architecture.md §4](architecture.md)(`status`·`priority` 수명주기)
- **테스트:** `tests/test_assign.py` — 기준일 기반 변환, 변환 실패·필수 누락 시 검토 항목,
  `confirmed`/`needs_review` 분기

#### Step 13 — `src/nodes/board.py`
- **산출물:** `board(state) -> {"board"}`
- **할 일:** 담당자별 그룹핑(`None`→`"담당자 미정"`), 기한·상태·우선순위 표시용 구성,
  `needs_review`를 함께 담는다. ISO 날짜 없으면 `deadline_raw` 표시 가능하게 둔다. LLM 없음.
- **참고:** [PIPELINE.md §3.6](PIPELINE.md), [framework-guide.md §9](framework-guide.md)(반환 구조)
- **테스트:** `tests/test_board.py` — 담당자별 그룹, `"담당자 미정"` 그룹, 반환 구조

### Phase E — 통합

#### Step 14 — `src/graph.py`
- **산출물:** `gap_check`, `build_graph()`
- **할 일:** 노드 등록·엣지 연결, `validate`에서 `gap_check` 조건 분기
  (`gaps` 없거나 `iteration >= MAX_ITERATIONS`면 `assign`, 아니면 `resolve`),
  `resolve -> validate` 루프, `compile()`.
- **참고:** [architecture.md §6](architecture.md)(토폴로지·`MAX_ITERATIONS`),
  [framework-guide.md §7](framework-guide.md)(조립 코드)
- **완료 기준:** 그래프가 컴파일되고 토폴로지가 `PIPELINE.md §1` 다이어그램과 일치한다.

#### Step 15 — `run.py` (end-to-end CLI)
- **산출물:** CLI 진입점
- **할 일:** `chat_file`과 `--reference-date`를 받아 초기 State 구성 후
  `build_graph().invoke(init_state, {"recursion_limit": 20})` 실행, 결과 출력.
- **참고:** [develop-guide.md §5](develop-guide.md)(인자), [architecture.md §7](architecture.md)(초기 State·invoke)
- **완료 기준:** 샘플 3종이 예외 없이 끝까지 돌고 `board`가 생성된다. 여기서 샘플을 실제
  모델로 수동 점검한다 ([develop-guide.md §7](develop-guide.md)).

#### Step 16 — `app.py` (Streamlit)
- **산출물:** 데모 UI
- **할 일:** 파일 업로드 + `reference_date` 입력 → 그래프 실행 → `board["groups"]`를 담당자별
  섹션으로, `board["needs_review"]`를 별도 확인 필요 목록으로 렌더링. before/after가 선명하게.
- **참고:** [framework-guide.md §9](framework-guide.md)(렌더링 지침), [develop-guide.md §5](develop-guide.md)(실행),
  [CLAUDE.md §2·§6](CLAUDE.md)(출력 형태·데모 전략)
- **완료 기준:** 업로드부터 보드 출력까지 한 화면에서 시연된다 ([develop-guide.md §9 DoD](develop-guide.md)).

---

## 5. 단계 ↔ 참고 문서 매트릭스

| Step | 산출물 | CLAUDE | PIPELINE | architecture | framework-guide | develop-guide |
|------|--------|:------:|:--------:|:------------:|:---------------:|:-------------:|
| 0 | 환경 셋업 | | | | | §1–§5 |
| 1 | `state.py` | §4 | | §4 | §3 | §6 |
| 2 | 샘플 `.txt` | §5·§6 | §3.1·§4·§5 | | | |
| 3 | `parse.py` | | §3.1 | §5 | | §7 |
| 4 | `llm.py` | §4 | | §3 | §2 | |
| 5 | `messages.py` | | | §3 | §4 | |
| 6 | `extract_prompt.py` | | §3.2 | | §10 | |
| 7 | `extract.py` | §3 | §3.2 | | §3·§4 | §7 |
| 8 | `validate.py` | §3 | §3.3 | | §5 | §7 |
| 9 | `resolve_prompt.py` | | §3.4 | | §10 | |
| 10 | `resolve.py` | §3 | §3.4 | §6 | §6 | §7 |
| 11 | `deadline.py` | §5 | §3.5 표 | | §8 | |
| 12 | `assign.py` | §5 | §3.5 | §4 | §8 | §7 |
| 13 | `board.py` | §2 | §3.6 | §4 | §9 | §7 |
| 14 | `graph.py` | §3 | §1 | §6 | §7 | |
| 15 | `run.py` | | §4 | §7 | §7 | §5·§7 |
| 16 | `app.py` | §2·§6 | §3.6 | | §9 | §5·§9 |

## 6. 진행 점검

각 노드는 단독 테스트가 통과하면 다음으로 넘어간다. 통합(Step 15) 전까지는 mock으로
로직을 검증하고, 통합 후 샘플 3종을 실제 모델로 한 번씩 점검한다. 단계별 완료 조건은
[develop-guide.md §9 Definition of Done](develop-guide.md)을 최종 기준으로 삼는다.
