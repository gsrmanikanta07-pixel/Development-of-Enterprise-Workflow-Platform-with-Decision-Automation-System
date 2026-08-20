# ============================================================
# LLM RETRY HELPER
#
# Both Groq and Google's Gemini API enforce rate limits that can
# trip on legitimate chained agent calls. This wraps chain.invoke()
# so a transient 429 doesn't fail the whole request.
#
# Groq's error message looks like: "Please try again in 7.095s"
# Google's error message looks like: "429 RESOURCE_EXHAUSTED ...
#     [retry_delay { seconds: 12 }]"
#
# invoke_with_retry() detects and parses both formats, and falls
# back to base_wait * attempt if neither pattern matches.
# ============================================================

import re
import time


def invoke_with_retry(chain, inputs, max_retries=3, base_wait=8):
    """
    Invoke a LangChain chain, automatically retrying on rate limit
    (429) errors from Groq or Google's Gemini API.

    - Parses the wait time the provider itself reports, when present
      (Groq: "Please try again in 7.095s"; Google: "retry_delay {
      seconds: N }").
    - Falls back to `base_wait * attempt` if no suggested wait
      time is found.
    - Re-raises immediately for any non-rate-limit error, or
      once retries are exhausted, so real failures still
      surface to the caller.
    """

    last_error = None

    for attempt in range(1, max_retries + 1):

        try:
            return chain.invoke(inputs)

        except Exception as error:

            last_error = error
            message = str(error)

            is_rate_limit = _is_rate_limit_error(message)

            if not is_rate_limit or attempt == max_retries:
                raise

            wait_seconds = _extract_wait_seconds(message)

            if wait_seconds is None:
                wait_seconds = base_wait * attempt

            print(
                f"[llm_retry] Rate limited (attempt {attempt}/{max_retries}). "
                f"Waiting {wait_seconds:.1f}s before retrying..."
            )

            time.sleep(wait_seconds + 0.5)

    # Should be unreachable (loop either returns or raises),
    # but keeps the function's contract explicit.
    raise last_error


def _is_rate_limit_error(message):

    lowered = message.lower()

    return (
        "rate_limit" in lowered
        or "rate limit" in lowered
        or "429" in message
        or "resource_exhausted" in lowered
        or "resourceexhausted" in lowered
        or "quota" in lowered
    )


def _extract_wait_seconds(message):

    # Groq-style: "Please try again in 7.095s"
    groq_match = re.search(
        r"try again in\s+([\d.]+)\s*s",
        message,
        re.IGNORECASE,
    )
    if groq_match:
        try:
            return float(groq_match.group(1))
        except ValueError:
            pass

    # Google-style: "retry_delay { seconds: 12 }" (may also appear
    # as "retry_delay {\n  seconds: 12\n}" with whitespace/newlines)
    google_match = re.search(
        r"retry_delay\s*\{\s*seconds:\s*(\d+)",
        message,
        re.IGNORECASE | re.DOTALL,
    )
    if google_match:
        try:
            return float(google_match.group(1))
        except ValueError:
            pass

    return None


def is_rate_limit_error(message):
    """Public helper so callers (e.g. the UI layer) can show a
    friendlier message when retries are ultimately exhausted."""
    return _is_rate_limit_error(str(message))