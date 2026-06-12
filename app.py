from datetime import date

import streamlit as st

from run import make_initial_state
from src.channel.kakao_export import convert_export_text
from src.graph import build_graph


st.set_page_config(page_title="팀 할 일 체크리스트", layout="wide")
st.title("팀 할 일 체크리스트")

uploaded_file = st.file_uploader("대화 파일", type=["txt"])
reference_date = st.date_input("기준일", value=date.today())

if uploaded_file is not None:
    original_text = uploaded_file.getvalue().decode("utf-8")
    raw_text = convert_export_text(original_text)
    left, right = st.columns(2)
    with left:
        st.subheader("원본 대화")
        st.text_area("raw_text", original_text, height=360, label_visibility="collapsed")

    if not raw_text:
        st.error("지원하는 카카오톡 export 포맷을 인식하지 못했습니다. 파일을 확인해 주세요.")
    elif st.button("실행", type="primary"):
        try:
            result = build_graph().invoke(
                make_initial_state(raw_text, reference_date.isoformat()),
                {"recursion_limit": 20},
            )
            board = result["board"]
            with right:
                st.subheader("체크리스트")
                for group in board["groups"]:
                    st.markdown(f"#### {group['assignee']}")
                    st.dataframe(
                        [
                            {
                                "ID": task["id"],
                                "할 일": task["content"],
                                "기한": task["deadline"] or task["deadline_raw"] or "미정",
                                "우선순위": task["priority"],
                                "상태": task["status"],
                            }
                            for task in group["tasks"]
                        ],
                        use_container_width=True,
                        hide_index=True,
                    )

                completed = board.get("completed", [])
                if completed:
                    st.subheader("완료")
                    st.dataframe(
                        [
                            {
                                "ID": task["id"],
                                "할 일": task["content"],
                                "담당자": task["assignee"] or "담당자 미정",
                            }
                            for task in completed
                        ],
                        use_container_width=True,
                        hide_index=True,
                    )

                st.subheader("확인 필요")
                st.dataframe(board["needs_review"], use_container_width=True, hide_index=True)
        except Exception as exc:
            st.error(str(exc))
