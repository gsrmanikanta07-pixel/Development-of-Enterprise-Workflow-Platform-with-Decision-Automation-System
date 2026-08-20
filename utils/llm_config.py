# ============================================================
# SHARED LLM CONFIGURATION
#
# Every agent gets its LLM instance from get_llm() instead of
# constructing a provider client directly. This means changing
# providers/models later is a ONE-LINE change here, not an edit
# across all 7 agent files.
#
# PRIMARY + FALLBACK: tries Google's Gemini API first (generous
# TPM on the free tier), and automatically falls back to Groq
# if Gemini errors for any reason (including its own daily/
# per-minute request caps, which can be tighter than its token
# limits). This combines both providers' free-tier quotas
# instead of depending on either one alone - if one is
# exhausted, the other picks up the request transparently.
#
# Requires BOTH GOOGLE_API_KEY and GROQ_API_KEY in .env.
# ============================================================

import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq

load_dotenv()

PRIMARY_MODEL = os.getenv("LLM_MODEL", "gemini-3.6-flash")
FALLBACK_MODEL = os.getenv("LLM_FALLBACK_MODEL", "openai/gpt-oss-20b")


def get_llm(temperature: float = 0, timeout: int = 30, max_retries: int = 2):
    """
    Returns a Gemini-primary, Groq-fallback chat model. All agents
    should call this instead of instantiating a provider client
    directly, so the whole project's LLM backend/fallback strategy
    can be changed in one place.
    """
    primary = ChatGoogleGenerativeAI(
        model=PRIMARY_MODEL,
        temperature=temperature,
        max_tokens=None,
        timeout=timeout,
        max_retries=max_retries,
    )

    fallback = ChatGroq(
        model=FALLBACK_MODEL,
        temperature=temperature,
        timeout=timeout,
        max_retries=max_retries,
    )

    return primary.with_fallbacks([fallback])
