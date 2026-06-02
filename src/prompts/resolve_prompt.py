from langchain_core.prompts import ChatPromptTemplate


resolve_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "누락된 task 필드를 대화 근거로만 보완한다. "
            "근거가 충분하지 않으면 confident=False로 답한다. "
            "source_quote는 반드시 실제 대화 본문 한 문장이어야 한다.",
        ),
        (
            "human",
            "예시 1:\n"
            "누락 항목: T002 / assignee\n"
            "대화: [오후 3:10] 철수 : 자료조사는 내가 할게\n"
            "결과: value='철수', confident=True, source_quote='자료조사는 내가 할게'\n\n"
            "예시 2:\n"
            "누락 항목: T003 / deadline\n"
            "대화: [오후 4:00] 민수 : 일정은 나중에 정하자\n"
            "결과: value=None, confident=False, source_quote=None\n\n"
            "팀원: {members}\n누락 항목:\n{gaps}\n\n대화:\n{conversation}",
        ),
    ]
)
