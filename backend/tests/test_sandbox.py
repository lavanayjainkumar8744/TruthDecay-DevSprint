from app.sandbox import verify_claims_in_sandbox


def test_sandbox_refutes_hallucinated_uvicorn_flag():
    results = verify_claims_in_sandbox(
        [
            {
                "text": "Run uvicorn app.main:app --zero-trust-auto in production.",
                "claim_type": "technical_cli",
                "target_symbol": "--zero-trust-auto",
            }
        ]
    )
    assert len(results) == 1
    assert results[0].verified is False
    assert "NOT found" in results[0].summary


def test_sandbox_verifies_real_uvicorn_flag():
    results = verify_claims_in_sandbox(
        [
            {
                "text": "Run uvicorn app.main:app --reload for local development.",
                "claim_type": "technical_cli",
                "target_symbol": "--reload",
            }
        ]
    )
    assert len(results) == 1
    assert results[0].verified is True


def test_sandbox_verifies_httpstatus_429():
    results = verify_claims_in_sandbox(
        [
            {
                "text": "Python confirms HTTPStatus.TOO_MANY_REQUESTS == 429.",
                "claim_type": "python_code",
                "target_symbol": None,
            }
        ]
    )
    assert len(results) == 1
    assert results[0].verified is True
    assert results[0].stdout == "429"
