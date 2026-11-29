from langchain_groq import ChatGroq
from app.config import GROQ_API_KEY, GROQ_MODEL, TEMPERATURE

def get_llm():
    if not GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY is missing. Add it to the .env file before starting the app."
        )
    return ChatGroq(
        model=GROQ_MODEL,
        temperature=TEMPERATURE,
        api_key=GROQ_API_KEY,
    )
