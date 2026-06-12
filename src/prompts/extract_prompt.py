from langchain_core.prompts import ChatPromptTemplate


extract_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "팀 단톡 대화에서 실행 가능한 할 일을 추출한다. "
            "팀원: {members}. 담당자나 기한을 대화에서 확인할 수 없으면 추측하지 말고 "
            "해당 값을 비워 둔다(JSON null). 'None'이나 '미정' 같은 글자를 값으로 넣지 않는다. "
            "deadline_raw에는 '금요일', '내일 오후까지'처럼 기한 표현만 짧게 담는다. "
            "문장 전체를 넣지 않는다. "
            "source_quote는 반드시 실제 대화 본문 한 문장이어야 한다. "
            "명확한 번복이 있으면 최신 발언을 따른다. "
            "이미 끝냈다고 밝힌 일도 빠뜨리지 말고 task로 추출하되, completed=True로 "
            "표시하고 completion_quote에 그 실제 대화 문장을 담는다. "
            "'하겠습니다', '할게요', '진행하겠습니다' 같은 미래·예정 표현은 완료가 아니다. "
            "완료 근거가 없으면 completed=False, completion_quote=None으로 둔다.",
        ),
        (
            "human",
            "예시 1:\n"
            "[오후 2:15] 영희 : 내가 PPT 할게 수욜까지\n"
            "결과: PPT 만들기 / 영희 / 수욜까지 / 내가 PPT 할게 수욜까지\n\n"
            "예시 2 (담당자·기한 모두 불명확 → 두 값 모두 비움):\n"
            "[오후 3:00] 민수 : 자료조사도 해야 해\n"
            "결과: content=자료조사, assignee=비움, deadline_raw=비움, "
            "source_quote=자료조사도 해야 해\n\n"
            "예시 3:\n"
            "[오후 4:00] 민수 : 회의록은 철수가 하자\n"
            "[오후 4:02] 지민 : 아니 회의록은 내가 할게 내일까지\n"
            "결과: 회의록 작성 / 지민 / 내일까지 / 아니 회의록은 내가 할게 내일까지\n\n"
            "예시 4 (완료 발언 → completed=True):\n"
            "[오후 5:00] 영희 : 배너 디자인은 방금 다 끝냈어\n"
            "결과: content=배너 디자인, completed=True, "
            "completion_quote=배너 디자인은 방금 다 끝냈어\n\n"
            "대화:\n{conversation}",
        ),
    ]
)
