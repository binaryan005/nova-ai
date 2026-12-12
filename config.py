"""Optional environment configuration; credentials are never required locally."""
import os
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

LLM_PROVIDER=os.getenv("LLM_PROVIDER", "").strip().lower()
LOCAL_LLM_BASE_URL=os.getenv("LOCAL_LLM_BASE_URL", "http://127.0.0.1:8080/v1").rstrip("/")
LOCAL_LLM_MODEL=os.getenv("LOCAL_LLM_MODEL", "qwen2.5-1.5b-instruct")
LLM_TIMEOUT_SECONDS=float(os.getenv("LLM_TIMEOUT_SECONDS", "90"))
GROQ_API_KEY=os.getenv("GROQ_API_KEY", "")
GROQ_MODEL=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
OPENAI_API_KEY=os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL=os.getenv("OPENAI_MODEL", "gpt-4o-mini")
GEMINI_API_KEY=os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL=os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
GOOGLE_SERVICE_ACCOUNT_FILE=os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "service_account.json")
SPREADSHEET_ID=os.getenv("SPREADSHEET_ID", "")
DATABASE_PATH=os.getenv("DATABASE_PATH", "nova_marketing.sqlite3")

def llm_credentials_available():
    if LLM_PROVIDER in {"local", "llama_cpp", "llama.cpp"}:
        return bool(LOCAL_LLM_BASE_URL and LOCAL_LLM_MODEL)
    return bool({"groq":GROQ_API_KEY,"openai":OPENAI_API_KEY,"gemini":GEMINI_API_KEY}.get(LLM_PROVIDER,""))
