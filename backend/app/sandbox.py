from __future__ import annotations

import ast
import re
import subprocess
import sys

from .models import SandboxResult

_ALLOWLISTED_CLI_MODULES = {
    "uvicorn": [sys.executable, "-m", "uvicorn", "--help"],
    "pytest": [sys.executable, "-m", "pytest", "--help"],
    "pip": [sys.executable, "-m", "pip", "--help"],
}

_FLAG_RE = re.compile(r"--[a-zA-Z0-9][a-zA-Z0-9\-_]{1,48}")
_HTTP_STATUS_RE = re.compile(r"\bHTTPStatus\.([A-Z_]+)\s*==\s*(\d{3})\b")


def _run_readonly_cmd(args: list[str], timeout: float = 5.0) -> tuple[int, str, str]:
    """Execute an allowlisted command safely with shell=False and strict timeout."""
    proc = subprocess.run(
        args,
        shell=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return proc.returncode, proc.stdout[:1500], proc.stderr[:800]


def verify_claims_in_sandbox(raw_claims: list[dict[str, str | None]]) -> list[SandboxResult]:
    """Run safe, read-only AST/subprocess verification for technical claims."""
    results: list[SandboxResult] = []

    for idx, claim in enumerate(raw_claims, start=1):
        claim_id = f"claim_{idx}"
        text = str(claim["text"])
        low = text.lower()

        # 1. CLI Flag verification against allowlisted modules (e.g., uvicorn --zero-trust-auto)
        flag_match = _FLAG_RE.search(text)
        matched_mod = next((m for m in _ALLOWLISTED_CLI_MODULES if m in low), None)
        if flag_match and matched_mod:
            flag = flag_match.group(0)
            cmd = _ALLOWLISTED_CLI_MODULES[matched_mod]
            try:
                code, out, err = _run_readonly_cmd(cmd)
                found = flag in out
                results.append(
                    SandboxResult(
                        claim_id=claim_id,
                        check_type="cli_help_introspection",
                        command_or_snippet=" ".join([matched_mod, "--help"]),
                        exit_code=code,
                        stdout=out,
                        stderr=err,
                        verified=found,
                        summary=(
                            f"Verified: flag '{flag}' exists in {matched_mod} --help output."
                            if found
                            else f"Refuted: flag '{flag}' was NOT found in {matched_mod} --help output."
                        ),
                    )
                )
            except subprocess.TimeoutExpired:
                results.append(
                    SandboxResult(
                        claim_id=claim_id,
                        check_type="cli_help_introspection",
                        command_or_snippet=f"{matched_mod} --help",
                        exit_code=-1,
                        stdout="",
                        stderr="Sandbox execution timed out after 5s.",
                        verified=False,
                        summary=f"Sandbox timeout while inspecting {matched_mod}.",
                    )
                )
            continue

        # 2. Safe Python HTTPStatus / stdlib assertion check via AST validation
        http_match = _HTTP_STATUS_RE.search(text)
        if http_match:
            enum_name, expected_code = http_match.group(1), int(http_match.group(2))
            snippet = f"from http import HTTPStatus; print(HTTPStatus.{enum_name}.value)"
            # Validate snippet AST before executing
            tree = ast.parse(snippet)
            if len(tree.body) == 2:
                code, out, err = _run_readonly_cmd([sys.executable, "-c", snippet])
                verified = code == 0 and out.strip() == str(expected_code)
                results.append(
                    SandboxResult(
                        claim_id=claim_id,
                        check_type="python_ast_sandbox",
                        command_or_snippet=f"python -c \"{snippet}\"",
                        exit_code=code,
                        stdout=out.strip(),
                        stderr=err,
                        verified=verified,
                        summary=(
                            f"Verified: HTTPStatus.{enum_name}.value == {expected_code}."
                            if verified
                            else f"Refuted: HTTPStatus.{enum_name}.value returned '{out.strip()}' (expected {expected_code})."
                        ),
                    )
                )
            continue

        # 3. FastAPI APIRouter parameter introspection if referenced
        if "apirouter" in low and ("auto_zero_trust" in low or "parameter" in low or "argument" in low):
            snippet = "import inspect, fastapi; print(','.join(inspect.signature(fastapi.APIRouter.__init__).parameters.keys()))"
            code, out, err = _run_readonly_cmd([sys.executable, "-c", snippet])
            verified = code == 0 and "auto_zero_trust" in out
            results.append(
                SandboxResult(
                    claim_id=claim_id,
                    check_type="python_signature_introspection",
                    command_or_snippet="inspect.signature(fastapi.APIRouter.__init__)",
                    exit_code=code,
                    stdout=out.strip(),
                    stderr=err,
                    verified=verified,
                    summary=(
                        "Verified: 'auto_zero_trust' is a valid APIRouter parameter."
                        if verified
                        else "Refuted: 'auto_zero_trust' is NOT a parameter of fastapi.APIRouter.__init__."
                    ),
                )
            )

    return results
