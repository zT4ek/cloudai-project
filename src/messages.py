from src.state import Message


def format_messages(messages: list[Message]) -> str:
    return "\n".join(
        f"[{message['time']}] {message['speaker']} : {message['text']}"
        for message in messages
    )
