"""
Standalone Groq connection test.

Run this directly from the project root, OUTSIDE Streamlit, to
find out fast whether the hang you're seeing is a Groq/network
problem or something specific to the Streamlit app:

    python test_groq_connection.py

It will print each step as it happens (unbuffered), so if it
hangs, you'll see exactly WHERE it hangs. It also enforces a
hard 20-second timeout so it can never hang forever like the
app currently can.
"""

import os
import sys
import time

print("Step 1: loading .env ...", flush=True)

from dotenv import load_dotenv
load_dotenv()

api_key = os.getenv("GROQ_API_KEY", "")

if not api_key or api_key.strip() == "" or "your_groq_api_key_here" in api_key:
    print("FAIL: GROQ_API_KEY is missing or still the placeholder in .env")
    sys.exit(1)

print(f"Step 2: GROQ_API_KEY found (starts with: {api_key[:8]}...)", flush=True)

print("Step 3: importing langchain_groq ...", flush=True)
from langchain_groq import ChatGroq

print("Step 4: constructing ChatGroq client (timeout=20s) ...", flush=True)
llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0,
    timeout=20,
    max_retries=1,
)

print("Step 5: sending a minimal test message to Groq ...", flush=True)
start = time.time()

try:
    response = llm.invoke("Reply with exactly one word: OK")
    elapsed = time.time() - start
    print(f"SUCCESS in {elapsed:.2f}s")
    print("Response:", getattr(response, "content", response))
except Exception as e:
    elapsed = time.time() - start
    print(f"FAILED after {elapsed:.2f}s")
    print(f"Error type: {type(e).__name__}")
    print(f"Error message: {e}")
    sys.exit(1)
