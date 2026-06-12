from langchain_core.prompts import ChatPromptTemplate


resolve_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "누락된 task 필드를 대화 근거로만 보완한다. "
            "각 누락 항목에는 그 '할 일' 내용이 함께 주어진다. "
            "근거(source_quote)는 반드시 그 할 일을 직접 가리키는 문장이어야 한다. "
            "다른 할 일에 대한 문장을 그 할 일의 근거로 가져오지 않는다. "
            "해당 할 일을 직접 가리키는 근거가 없으면 confident=False로 답한다. "
            "source_quote는 반드시 실제 대화 본문 한 문장이어야 한다. "
            "deadline의 value에는 '금요일', '내일 오후까지'처럼 기한 표현만 짧게 담는다. "
            "문장 전체를 넣지 않는다.",
        ),
        (
            "human",
            "예시 1:\n"
            "누락 항목: T002 / assignee / 할 일: \"자료조사\"\n"
            "대화: [오후 3:10] 철수 : 자료조사는 내가 할게\n"
            "결과: value='철수', confident=True, source_quote='자료조사는 내가 할게'\n\n"
            "예시 2:\n"
            "누락 항목: T003 / deadline / 할 일: \"일정 공유\"\n"
            "대화: [오후 4:00] 민수 : 일정은 나중에 정하자\n"
            "결과: value=None, confident=False, source_quote=None\n\n"
            "예시 3 (다른 할 일에 대한 문장뿐 → 보완하지 않음):\n"
            "누락 항목: T004 / assignee / 할 일: \"Q&A 예상질문 정리\"\n"
            "대화: [오후 4:05] 민수 : 대본은 지민이가 월요일까지 써줘\n"
            "결과: value=None, confident=False, source_quote=None "
            "(이 문장은 대본 담당자일 뿐 Q&A와 무관하므로 지어내지 않는다)\n\n"
            "팀원: {members}\n누락 항목:\n{gaps}\n\n대화:\n{conversation}",
        ),
    ]
)
