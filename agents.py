import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

# Load environment variables from a local .env file (if present)
load_dotenv()

def get_llm():
    """Create the Gemini LLM when an API key is available."""
    # Re-load .env on each call (Streamlit reruns + manual edits).
    # Use override=True so a corrected .env takes effect after restart.
    load_dotenv(dotenv_path=str(Path(__file__).with_name(".env")), override=True)
    # Also try current working directory for cases where the app is launched elsewhere.
    load_dotenv(override=True)
    google_api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not google_api_key:
        raise RuntimeError(
            "Missing GOOGLE_API_KEY (or GEMINI_API_KEY). "
            "Add it to your environment (or .env) and restart."
        )
    google_api_key = google_api_key.strip()
    # HTTP headers must be ASCII; hidden unicode in the key will crash httpx with UnicodeEncodeError.
    try:
        google_api_key.encode("ascii")
    except UnicodeEncodeError as e:
        raise RuntimeError(
            "GOOGLE_API_KEY contains non-ASCII characters (often hidden spaces/quotes from copy-paste). "
            "Please re-copy the key from Google Cloud Console and re-set it (or re-save .env), then restart."
        ) from e

    # Model selection: allow override because available model IDs can differ by API/version.
    model = os.getenv("GEMINI_MODEL") or "gemini-2.5-pro"
    return ChatGoogleGenerativeAI(
        model=model,
        verbose=True,
        temperature=0.5,
        google_api_key=google_api_key,
    )


# Expose a module-level `llm` when possible, but don't crash imports if the key isn't set yet.
try:
    llm = get_llm()
except RuntimeError:
    llm = None


SocialSignalAgent = None


SupplyOrchestrator = None


def build_agents():
    """
    Preferred entrypoint: always returns instantiated agents (and errors clearly if no API key).
    """
    # Import CrewAI lazily to avoid Streamlit thread/signal handler issues at import time.
    from crewai import Agent  # noqa: WPS433

    _llm = get_llm()
    return (
        Agent(
            role="Social & Semantic Analyst",
            goal="Convert social alerts into structured, actionable demand-sensing features.",
            backstory=(
                "You specialize in decoding fast-moving social context (viral trends, crises, "
                "campaign resonance) and translating them into quantifiable signals for forecasting."
            ),
            llm=_llm,
            verbose=True,
            allow_delegation=False,
        ),
        Agent(
            role="Supply Orchestrator",
            goal="Combine social + commercial signals into a supply recommendation (e.g., TRIGGER STO vs MAINTAIN).",
            backstory=(
                "You are responsible for turning noisy demand-sensing signals into deterministic "
                "supply decisions aligned to service levels and inventory constraints."
            ),
            llm=_llm,
            verbose=True,
            allow_delegation=False,
        ),
    )

