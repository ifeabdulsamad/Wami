"""Error responses use the same envelope as successes."""

from __future__ import annotations

import asyncio

from fastapi import FastAPI, Response
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient

from app.core.errors import ErrorCode, code_for_status
from app.main import create_app


def _assert_failure(body: dict[str, object], code: str) -> None:
    assert body["success"] is False
    assert isinstance(body["message"], str) and body["message"]
    error = body["error"]
    assert isinstance(error, dict)
    assert error["code"] == code
    assert "detail" not in body


class TestNotFound:
    def test_unknown_route_uses_the_failure_envelope(self) -> None:
        client = TestClient(create_app())
        response = client.get("/api/v1/does-not-exist")

        assert response.status_code == 404
        _assert_failure(response.json(), str(ErrorCode.NOT_FOUND))


class TestMethodNotAllowed:
    def test_wrong_method_uses_the_failure_envelope(self) -> None:
        client = TestClient(create_app())
        response = client.post("/api/v1/health")

        assert response.status_code == 405
        _assert_failure(response.json(), str(ErrorCode.METHOD_NOT_ALLOWED))


class TestValidation:
    def test_validation_error_uses_the_failure_envelope(self) -> None:
        exc = RequestValidationError(
            errors=[
                {
                    "loc": ("body", "phone_number"),
                    "msg": "field required",
                    "type": "missing",
                }
            ]
        )

        application: FastAPI = create_app()
        handler = application.exception_handlers[RequestValidationError]
        response: Response = asyncio.run(handler(None, exc))  # type: ignore[arg-type]

        assert response.status_code == 422
        body = bytes(response.body).decode()
        assert '"code":"VALIDATION_ERROR"' in body
        assert '"location":["body","phone_number"]' in body


class TestUnexpectedError:
    def test_unhandled_error_hides_the_internal_message(self) -> None:
        application = create_app()

        async def boom() -> None:
            raise RuntimeError("connection string postgres://user:secret@host/db died")

        application.add_api_route("/_boom", boom, methods=["GET"])

        client = TestClient(application, raise_server_exceptions=False)
        response = client.get("/_boom")

        assert response.status_code == 500
        body = response.json()
        _assert_failure(body, str(ErrorCode.INTERNAL_ERROR))
        assert "secret" not in response.text
        assert "postgres://" not in response.text


class TestCodeMapping:
    def test_known_statuses_map_to_stable_codes(self) -> None:
        assert code_for_status(404) is ErrorCode.NOT_FOUND
        assert code_for_status(429) is ErrorCode.RATE_LIMIT_EXCEEDED

    def test_unknown_status_falls_back_to_internal_error(self) -> None:
        assert code_for_status(503) is ErrorCode.INTERNAL_ERROR
