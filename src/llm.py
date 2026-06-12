from dotenv import load_dotenv
from langchain_openai import ChatOpenAI


def get_llm() -> ChatOpenAI:
    load_dotenv()
    return ChatOpenAI(model="gpt-5")
