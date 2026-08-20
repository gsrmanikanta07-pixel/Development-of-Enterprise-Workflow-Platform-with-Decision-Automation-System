# ============================================================
# CODE EXECUTION SANDBOX
#
# Runs student-submitted Python code in an isolated subprocess
# with a timeout, capturing stdout/stderr, so the portal can
# give immediate feedback on coding challenges.
#
# IMPORTANT SECURITY NOTE:
# This uses `subprocess` with a timeout and a resource-limited
# child process (via the `resource` module on Linux/macOS). That
# is NOT a real security sandbox - a determined attacker could
# still exhaust disk, fork-bomb within the CPU limit, or attempt
# network calls. It is adequate for a trusted classroom/demo
# setting where only your own students use the portal. If you
# ever expose this publicly, replace this with real isolation
# (Docker container with no network, gVisor, Firecracker, or a
# hosted execution service like Judge0) before shipping it.
# ============================================================

import subprocess
import sys
import tempfile
import os
import textwrap

TIMEOUT_SECONDS = 5
MAX_OUTPUT_CHARS = 4000


def _build_resource_limit_preexec():
    """Best-effort resource limits on POSIX systems (no-op on Windows,
    where `resource` isn't available - subprocess timeout is still
    the primary safety net there)."""
    try:
        import resource

        def limit_resources():
            cpu_seconds = TIMEOUT_SECONDS + 2
            resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
            mem_bytes = 256 * 1024 * 1024  # 256 MB
            resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))

        return limit_resources
    except ImportError:
        return None


def run_python_code(code: str, stdin_input: str = "") -> str:
    """
    Executes `code` as a standalone Python script in a subprocess.
    Returns a markdown-formatted result string (stdout/stderr/status)
    suitable for sending directly to the chat.
    """
    if not code or not code.strip():
        return "No code provided to execute."

    code = textwrap.dedent(code)

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    ) as tmp_file:
        tmp_file.write(code)
        tmp_path = tmp_file.name

    preexec_fn = _build_resource_limit_preexec()

    try:
        result = subprocess.run(
            [sys.executable, tmp_path],
            input=stdin_input,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
            preexec_fn=preexec_fn,  # None on Windows -> ignored
        )

        stdout = (result.stdout or "")[:MAX_OUTPUT_CHARS]
        stderr = (result.stderr or "")[:MAX_OUTPUT_CHARS]

        if result.returncode == 0:
            output = f"✅ **Execution succeeded**\n\n```\n{stdout or '(no output)'}\n```"
        else:
            output = (
                f"❌ **Execution failed (exit code {result.returncode})**\n\n"
                f"```\n{stderr or stdout or '(no output)'}\n```"
            )
        return output

    except subprocess.TimeoutExpired:
        return f"⏱️ **Execution timed out** after {TIMEOUT_SECONDS} seconds. Check for infinite loops."

    except Exception as error:
        return f"⚠️ **Sandbox error:** {error}"

    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass


def run_python_with_test_cases(code: str, test_cases: list) -> str:
    """
    Runs `code` once per test case, feeding `stdin` and comparing
    stdout against `expected_output` (both stripped). test_cases is
    a list of {"stdin": str, "expected_output": str, "label": str}.
    """
    if not test_cases:
        return run_python_code(code)

    results = []
    passed = 0

    for i, case in enumerate(test_cases, start=1):
        label = case.get("label", f"Test {i}")
        stdin_input = case.get("stdin", "")
        expected = str(case.get("expected_output", "")).strip()

        raw_result = run_python_code(code, stdin_input=stdin_input)

        # Re-run without markdown wrapping to compare actual stdout
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".py", delete=False, encoding="utf-8"
        ) as tmp_file:
            tmp_file.write(textwrap.dedent(code))
            tmp_path = tmp_file.name

        try:
            proc = subprocess.run(
                [sys.executable, tmp_path],
                input=stdin_input,
                capture_output=True,
                text=True,
                timeout=TIMEOUT_SECONDS,
                preexec_fn=_build_resource_limit_preexec(),
            )
            actual = (proc.stdout or "").strip()
        except Exception:
            actual = None
        finally:
            try:
                os.remove(tmp_path)
            except OSError:
                pass

        if actual == expected:
            passed += 1
            results.append(f"✅ {label}: Passed")
        else:
            results.append(f"❌ {label}: Failed (expected `{expected}`, got `{actual}`)")

    summary = f"**{passed}/{len(test_cases)} test cases passed**\n\n" + "\n".join(results)
    return summary
