# CLAUDE.md

이 문서는 이 프로젝트를 혼자 구현할 때 지킬 개발 원칙과 확정된 프로젝트 범위를 정리한다.
상세 데이터 흐름은 `PIPELINE.md`, 코드 배치는 `architecture.md`, 실행 방법은
`develop-guide.md`, 프레임워크 예시는 `framework-guide.md`를 참고한다.

---

## 1. 개발 원칙

- 요청되지 않은 기능은 추가하지 않는다.
- 불명확한 요구는 구현 전에 이름 붙여 확인한다.
- 각 노드는 `state -> 부분 dict` 형태로 만들고, 자신이 변경한 필드만 반환한다.
- LLM 추론은 `extract`, `resolve`에만 둔다. 나머지는 가능한 한 규칙 기반으로 작성한다.
- 작은 샘플과 테스트로 확인한 뒤 다음 노드로 넘어간다.

## 2. 프로젝트 개요

**과제:** LangChain/LangGraph와 LLM을 활용한 AI 에이전트  
**개발 방식:** 팀 프로젝트 발표 형식이지만 구현은 1인이 진행  
**입력:** 카카오톡 대화 내보내기 `.txt` 파일 1개  
**출력:** 할 일, 담당자, 기한, 검토 필요 항목을 보여주는 Streamlit 체크리스트 보드

한 줄 설명:

> 지저분한 단톡방 대화에서 실행할 일을 추출하고, 빠진 담당자나 기한을 대화 근거로
> 보완한 뒤, 확인이 필요한 항목까지 구분해 보드로 보여주는 에이전트.

## 3. 핵심 차별점

일반적인 대화 요약이 아니라 실행 가능한 업무 목록을 만든다.

- `extract`: 대화에서 할 일 후보를 추출한다.
- `validate`: 담당자와 기한 누락을 검사한다.
- `resolve`: 대화 근거가 충분한 누락만 보완한다.
- 근거가 부족하면 값을 지어내지 않고 `needs_review`로 보낸다.
- `validate -> resolve -> validate` 루프를 통해 자기검증 과정을 보여준다.

## 4. 확정된 결정

| 항목 | 결정 |
|------|------|
| 언어 | Python 3.11+ |
| 그래프 | LangGraph |
| LLM 래퍼 | LangChain + `langchain-openai` |
| 모델 | OpenAI `gpt-5` (reasoning 모델이라 `temperature` 미지정) |
| 구조화 출력 | Pydantic + `with_structured_output(..., method="json_schema")` |
| UI | Streamlit |
| resolve 정책 | 근거가 충분하면 보완, 부족하면 `needs_review` |
| 날짜 기준 | 업로드 시 입력받는 `reference_date` |

## 5. MVP 범위

### 포함

- 데모용 카카오톡 export 포맷 1종 파싱
- 할 일, 담당자, 기한 원문, 근거 문장 추출
- 담당자 또는 기한 누락 검사
- 대화 근거 기반 누락 보완
- 해결 불가 항목 검토 표시
- 제한적인 날짜 정규화
- 기한까지 남은 일수에 따른 단순 우선순위 계산
- Streamlit before/after 보드

### 제외

- 실시간 카카오톡 연동
- 여러 OS와 버전의 카카오톡 export 포맷 범용 지원
- 작업 간 의존성 자동 계산
- 복잡한 우선순위 공식
- 인터랙티브 보드 편집
- GitHub PR 기반 협업 절차

작업 의존성과 복잡한 우선순위는 확장 아이디어로만 남긴다. MVP가 안정적으로 동작한 뒤
시간이 남을 때 별도 기능으로 검토한다.

날짜 정규화는 Python 표준 라이브러리로 처리 가능한 표현만 지원한다. 범위 밖 표현은
억지로 해석하지 않고 원문을 보존한 채 검토 대상으로 표시한다.

### 확장: Slack 실시간 봇 (MVP 이후 추가)

MVP가 안정화된 뒤 입력·출력 채널을 Slack으로 확장했다. 추론 파이프라인
(`parse`~`board`)은 그대로 두고, 채널 어댑터만 추가하는 방식이다.

- `slack_bot.py`: Bolt + Socket Mode 진입점. `/taskmate` 커맨드나 봇 멘션이 트리거.
- `src/channel/slack_adapter.py`: Slack 대화 기록을 기존 카카오톡 포맷 `raw_text`로
  재조립해 `parse`에 그대로 넣는다. 그래프·노드·State는 수정하지 않는다.
- `src/channel/format_board.py`: `board`를 Slack Block Kit 메시지로 변환.
- 트리거 시 `conversations.history`로 최근 메시지를 조회하므로 별도 버퍼를 두지 않는다.

실시간 **카카오톡** 연동은 여전히 제외한다. 카카오톡은 단톡방 메시지를 실시간으로
읽는 공식 API가 없어, 합법적·안정적으로 구현할 수 있는 채널은 Slack(또는 Telegram,
Discord)이다.

## 6. 데모 전략

데모에서는 복잡한 기능 수보다 변화가 선명해야 한다.

1. 잡담, 줄임말, 번복이 섞인 대화 파일을 업로드한다.
2. 구조화된 메시지와 추출된 업무를 보여준다.
3. 자동 보완된 값과 사람이 확인해야 하는 값을 구분한다.
4. 최종 체크리스트 보드를 보여준다.

## 7. 구현 순서

1. `state.py`와 샘플 대화 파일
2. `parse`
3. `extract`
4. `validate`
5. `resolve`
6. `assign`
7. `board`
8. CLI 통합
9. Streamlit UI

## 8. 역할 분담 표기

보고서에는 역할을 아래처럼 설명할 수 있다. 실제 코드는 1인이 순서대로 구현한다.

|     역할     |   담당 영역   |
|-------------|-----------|
| 입력·추출 | `parse`, `extract` |
| 자기검증 | `validate`, `resolve` |
| 결과 정리·시각화 | `assign`, `board`, Streamlit UI |
