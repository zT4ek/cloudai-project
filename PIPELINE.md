# PIPELINE.md - 팀플 할 일 추출 에이전트

이 문서는 노드별 입력, 처리, 출력, 성공 기준을 정의한다.

---

## 1. 전체 흐름

```text
START -> parse -> extract -> validate -> gap_check -----> assign -> board -> END
                                ^             |
                                |             |
                                +-- resolve <-+
```

입력은 카카오톡 대화 내보내기 `.txt` 파일과 기준일 `reference_date`다.
출력은 Streamlit 체크리스트 보드다.

## 2. State 소유권

| State 필드 | 최초 작성 또는 갱신 노드 |
|------------|--------------------------|
| `messages`, `members` | `parse` |
| `tasks` 초기값 | `extract` |
| `gaps` | `validate` |
| `tasks` 빈칸 보완, `needs_review`, `iteration` | `resolve` |
| `deadline`, `priority`, `status`, 날짜 검토 항목 | `assign` |
| `board` | `board` |

## 3. 노드 명세

### 3.1 `parse`

**입력:** `raw_text`  
**출력:** `messages`, `members`

처리:

- 데모용 카카오톡 export 포맷 1종을 파싱한다.
- 화자, 시각, 본문을 분리한다.
- `"사진"`, `"이모티콘"` 같은 첨부 표시와 내용 없는 메시지만 제거한다.
- 잡담은 맥락이 될 수 있으므로 과하게 제거하지 않는다.

지원 포맷:

```text
[오후 2:15] 영희 : 내가 PPT 할게 수욜까지
```

MVP에서는 위와 같은 단일 행 메시지만 처리한다. 날짜 구분선과 빈 줄은 조용히 건너뛴다.
그 외 정규식에 맞지 않는 비어 있지 않은 줄은 `logging.warning`을 남기고 건너뛴다.
여러 줄 메시지, 다른 OS 또는 버전의 export 형식은 지원 범위 밖이다.

성공 기준:

- 샘플 파일의 화자, 시각, 본문이 정확히 분리된다.
- 메시지 등장 순서를 유지한다.
- 등장 화자 목록이 `members`에 중복 없이 저장된다.

### 3.2 `extract`

**입력:** `messages`, `members`  
**출력:** `tasks`

처리:

- LLM이 할 일 후보를 구조화 출력으로 반환한다.
- `content`, `assignee`, `deadline_raw`, `source_quote`를 추출한다.
- `resolution_quotes`는 빈 리스트로 초기화한다.
- 담당자나 기한이 불명확하면 `None`으로 둔다.
- 최신 발언을 기준으로 명확한 번복을 반영한다.
- LLM 응답을 받은 뒤 코드가 `T001`, `T002` 형식 ID를 순서대로 부여한다.

성공 기준:

- 명백한 할 일이 누락되지 않는다.
- 각 task에 실제 대화의 근거 문장 `source_quote`가 있다.
- 근거 없는 담당자와 기한을 지어내지 않는다.

### 3.3 `validate`

**입력:** `tasks`, `needs_review`  
**출력:** `gaps`

처리:

- `assignee is None`이면 `{task_id, type: "assignee"}`를 만든다.
- `deadline_raw is None`이면 `{task_id, type: "deadline"}`를 만든다.
- 이미 `needs_review`에 같은 `(task_id, type)`이 있으면 다시 gap으로 만들지 않는다.

성공 기준:

- 누락 필드를 정확히 찾는다.
- 검토 대상으로 확정된 gap을 반복 생성하지 않는다.

### 3.4 `resolve`

**입력:** `tasks`, `gaps`, `messages`, `needs_review`, `iteration`  
**출력:** 보완된 `tasks`, 갱신된 `needs_review`, 증가한 `iteration`

처리:

- gap마다 대화 근거를 바탕으로 보완값을 요청한다.
- LLM 응답은 `value`, `confident`, `reason`, `source_quote`를 포함한다.
- `confident=True`이고 실제 대화에 존재하는 근거 문장이 있으면 task를 보완하고
  `resolution_quotes`에 근거를 추가한다.
- 그렇지 않으면 `(task_id, type)`을 기준으로 중복 없이 `needs_review`에 추가한다.
- LLM이 입력 gap 중 일부에 대한 결정을 반환하지 않으면 해당 gap을 `needs_review`에
  추가하고 이유를 `"LLM이 보완 결정을 반환하지 않음"`으로 기록한다.
- 마지막에 `iteration += 1` 한다.

성공 기준:

- 근거가 충분한 누락은 보완된다.
- 근거가 부족한 누락은 값을 지어내지 않고 검토 항목으로 남는다.
- 같은 검토 항목이 중복 저장되지 않는다.

### 3.5 `assign`

**입력:** `tasks`, `needs_review`, `reference_date`  
**출력:** 갱신된 `tasks`, 필요하면 갱신된 `needs_review`

처리:

- `deadline_raw`를 가능한 경우 ISO 날짜 `YYYY-MM-DD`로 정규화한다.
- Python 표준 라이브러리 `datetime`만 사용한다. 별도 날짜 파싱 라이브러리는 추가하지 않는다.
- 지원 범위는 아래 표로 제한한다.
- 정규화할 수 없으면 원문을 보존하고 `deadline_normalization` 검토 항목을 추가한다.
- 정규화한 기한이 `reference_date` 기준 3일 이내면 `high`, 7일 이내면 `medium`,
  그보다 멀거나 날짜가 미확정이면 `low`를 부여한다.
- 마지막 안전망으로 필수 필드가 비어 있는데 같은 `(task_id, type)` 검토 항목이 없으면
  `needs_review`에 추가한다.
- 모든 task의 `status`를 마지막에 확정한다. 위 안전망까지 끝난 뒤, `task_id`가 일치하는
  검토 항목이 하나도 없고 `assignee`와 `deadline_raw`가 모두 채워져 있으면
  `status="confirmed"`로, 그렇지 않으면 `status="needs_review"`로 둔다.

| 입력 표현 | 처리 |
|-----------|------|
| `오늘`, `내일` | 기준일 + 0일, + 1일 |
| `월요일`~`일요일`, `월욜`~`일욜` | 기준일부터 가장 가까운 미래의 해당 요일. 기준일과 같은 요일이면 당일 |
| `이번 주 수요일` | 기준일이 속한 주의 수요일. 이미 지났으면 정규화하지 않고 검토 항목 추가 |
| `다음 주 수요일` | 다음 주의 해당 요일 |
| `YYYY-MM-DD` | 그대로 사용 |
| 그 외 | 원문 보존 + `deadline_normalization` 검토 항목 |

성공 기준:

- 모든 task에 우선순위와 상태가 있다.
- 날짜 변환 실패가 조용히 사라지지 않는다.
- 보드가 원문 기한을 대체 표시할 수 있다.

### 3.6 `board`

**입력:** `tasks`, `needs_review`  
**출력:** `board`

처리:

- task를 담당자별로 그룹핑한다.
- `assignee is None`인 task는 `"담당자 미정"` 그룹에 넣는다.
- 기한, 상태, 우선순위를 표시한다.
- `needs_review` 항목은 경고 표시와 이유를 함께 보여준다.
- 정규화 날짜가 없으면 `deadline_raw`를 표시한다.

반환 구조:

```python
{
    "groups": [
        {"assignee": "영희", "tasks": [...]},
        {"assignee": "담당자 미정", "tasks": [...]},
    ],
    "needs_review": [...],
}
```

성공 기준:

- 누가 무엇을 언제까지 해야 하는지 한눈에 보인다.
- 자동 확정값과 검토 필요값을 구분할 수 있다.

## 4. 데이터 흐름 예시

입력:

```text
[오후 2:14] 민수 : 우리 발표 자료 누가 만들지
[오후 2:15] 영희 : 내가 PPT 할게 수욜까지
[오후 2:16] 민수 : 자료조사는?
[오후 2:17] 영희 : 철수가 해주라
[오후 2:17] 철수 : 어어 ㅇㅋ
```

흐름:

1. `parse`: 화자와 메시지를 구조화한다.
2. `extract`: PPT와 자료조사를 task로 만든다.
3. `validate`: 자료조사의 기한 누락을 찾는다.
4. `resolve`: 근거가 없으므로 기한을 지어내지 않고 검토 대상으로 둔다.
5. `validate`: 이미 검토 대상인 gap을 다시 만들지 않는다.
6. `assign`: PPT 기한을 기준일에 따라 정규화하고 상태를 계산한다.
7. `board`: PPT는 확정, 자료조사는 기한 확인 필요로 표시한다.

## 5. 샘플 데이터

최소 3개를 준비한다.

| 파일 | 목적 |
|------|------|
| `sample_chat_complete.txt` | 처음부터 담당자와 기한이 모두 있는 경우 |
| `sample_chat_resolvable.txt` | 대화 근거로 누락을 보완할 수 있는 경우 |
| `sample_chat_review.txt` | 근거가 없어 사람이 확인해야 하는 경우 |
| `sample_chat_extended.txt` | 완료 발언·시간대 기한·여러 담당자(개인별 출력)를 보여주는 경우 |
