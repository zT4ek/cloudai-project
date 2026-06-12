import argparse
import json

from src.channel.kakao_export import convert_export_text
from src.graph import build_graph


def make_initial_state(raw_text: str, reference_date: str) -> dict:
    return {
        "raw_text": raw_text,
        "reference_date": reference_date,
        "messages": [],
        "members": [],
        "tasks": [],
        "gaps": [],
        "needs_review": [],
        "iteration": 0,
        "board": None,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("chat_file")
    parser.add_argument("--reference-date", required=True)
    args = parser.parse_args()

    with open(args.chat_file, encoding="utf-8") as file:
        raw_text = convert_export_text(file.read())
    if not raw_text:
        raise SystemExit(f"지원하는 카카오톡 export 포맷을 인식하지 못했습니다: {args.chat_file}")

    result = build_graph().invoke(
        make_initial_state(raw_text, args.reference_date),
        {"recursion_limit": 20},
    )
    print(json.dumps(result["board"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
