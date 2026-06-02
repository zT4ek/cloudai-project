import argparse
import json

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
        raw_text = file.read()

    result = build_graph().invoke(
        make_initial_state(raw_text, args.reference_date),
        {"recursion_limit": 20},
    )
    print(json.dumps(result["board"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
