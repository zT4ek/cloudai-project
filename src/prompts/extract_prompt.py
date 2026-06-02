from langchain_core.prompts import ChatPromptTemplate


extract_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "팀 단톡 대화에서 실행 가능한 할 일을 추출한다. "
            "팀원: {members}. 담당자나 기한을 알 수 없으면 None으로 둔다. "
            "source_quote는 반드시 실제 대화 본문 한 문장이어야 한다. "
            "명확한 번복이 있으면 최신 발언을 따른다.",
        ),
        (
            "human",
            "예시 1:\n"
            "[오후 2:15] 영희 : 내가 PPT 할게 수욜까지\n"
            "결과: PPT 만들기 / 영희 / 수욜까지 / 내가 PPT 할게 수욜까지\n\n"
            "예시 2:\n"
            "[오후 3:00] 민수 : 자료조사도 해야 해\n"
            "결과: 자료조사 / None / None / 자료조사도 해야 해\n\n"
            "예시 3:\n"
            "[오후 4:00] 민수 : 회의록은 철수가 하자\n"
            "[오후 4:02] 지민 : 아니 회의록은 내가 할게 내일까지\n"
            "결과: 회의록 작성 / 지민 / 내일까지 / 아니 회의록은 내가 할게 내일까지\n\n"
            "대화:\n{conversation}",
        ),
    ]
)
