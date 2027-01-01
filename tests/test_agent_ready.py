"""Agent-Ready Standard v1.0 regression tests for Townlight Communications."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any
from urllib import robotparser

import pytest
import sqlalchemy as sa
from fastapi import FastAPI
from fastapi.testclient import TestClient
from townlight_core import __version__ as CORE_VERSION
from townlight_core.agent_ready import load_policy_from_env

from townlight_comms import __version__
from townlight_comms.agent_ready import (
    ENV_PREFIX,
    PUBLIC_ROUTES,
    mount_comms_agent_ready,
    require_agent_operator,
    resolve_agent_access_path,
)
from townlight_comms.main import _dispose_draft_repository, app
from townlight_comms.persistence import (
    CommunicationsDraftRepository,
    meeting_summary_records,
    source_review_records,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
OPERATOR_HEADERS = {
    "X-Townlight-Comms-Staff-Key": "test-comms-staff-key",
    "X-Townlight-Comms-Role": "staff",
}
SOURCE_REVIEW_PAYLOAD = {
    "source_titles": ["Council packet"],
    "citations": ["packet p. 2"],
}
MEETING_SUMMARY_PAYLOAD = {
    "meeting_title": "Council",
    "actions": ["approved item 4"],
    "citations": ["minutes p. 3"],
}
PUBLIC_POST_ROUTES = {
    "/api/v1/townlight_comms/ordinance-summary": {
        "ordinance_id": "ORD-1",
        "topic": "trees",
        "citations": ["code 12.01"],
    },
    "/api/v1/townlight_comms/newsletter": {
        "week_of": "2026-04-27",
        "source_items": ["park opening"],
    },
    "/api/v1/townlight_comms/faq": {
        "topic": "parks",
        "source_facts": ["new hours"],
    },
    "/api/v1/townlight_comms/audience-variant": {
        "base_message": "New hours begin Monday.",
        "audience": "families",
    },
}
PUBLIC_GET_ROUTES = (
    "/health",
    "/",
    "/townlight_comms",
)


@pytest.fixture(autouse=True)
def _configured_operator_auth(monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setenv("TOWNLIGHT_COMMS_STAFF_API_KEY", "test-comms-staff-key")
    monkeypatch.delenv("TOWNLIGHT_COMMS_DRAFT_DB_URL", raising=False)
    yield


@pytest.fixture(autouse=True)
def _reset_agent_policy() -> Any:
    store = app.state.agent_access_store
    store.update_policy(
        public_agents_enabled=True,
        ai_training_allowed=False,
        delegated_agents_enabled=False,
        rate_limit_per_minute=60,
    )
    yield
    store.update_policy(
        public_agents_enabled=True,
        ai_training_allowed=False,
        delegated_agents_enabled=False,
        rate_limit_per_minute=60,
    )


def _client(ip: str = "198.51.100.20") -> TestClient:
    return TestClient(app, client=(ip, 50000))


def _operator_client() -> TestClient:
    return TestClient(app, client=("127.0.0.1", 50000))


def test_discovery_endpoints_and_public_openapi() -> None:
    client = _client("198.51.100.21")
    health = client.get("/health")
    assert health.status_code == 200
    payload = health.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "townlight_comms"
    assert payload["version"] == __version__
    assert payload["townlight_core_version"] == CORE_VERSION

    robots = client.get("/robots.txt")
    assert robots.status_code == 200
    robots_text = robots.text
    assert "# ForkCommons Agent-Ready Standard v1.0" in robots_text
    assert "Content-Signal: search=yes, ai-input=yes, ai-train=no" in robots_text
    assert robots_text.index("Allow:") < robots_text.index("Disallow:")

    parser = robotparser.RobotFileParser()
    parser.parse(robots_text.splitlines())
    assert parser.can_fetch("*", "/health")
    assert parser.can_fetch("*", "/llms.txt")
    assert parser.can_fetch("*", "/townlight_comms")
    assert parser.can_fetch("*", "/api/v1/public/openapi.json")
    assert not parser.can_fetch("*", "/api/v1/townlight_comms/source-review")
    assert not parser.can_fetch("*", "/api/v1/townlight_comms/source-review/r-001")
    assert not parser.can_fetch("*", "/api/v1/townlight_comms/meeting-summary")
    assert not parser.can_fetch("*", "/api/v1/townlight_comms/meeting-summary/s-001")
    assert not parser.can_fetch("*", "/api/v1/agent/mcp")
    assert not parser.can_fetch("*", "/openapi.json")
    assert not parser.can_fetch("*", "/docs")
    assert not parser.can_fetch("*", "/redoc")

    llms = client.get("/llms.txt")
    assert llms.status_code == 200
    assert "Townlight Communications" in llms.text
    assert __version__ in llms.text
    for route in PUBLIC_ROUTES:
        assert route in llms.text
    for route in PUBLIC_POST_ROUTES:
        assert f"- POST `{route}`\n" in llms.text, route
        assert f"- `{route}`\n" not in llms.text, route
    assert "operator controls are API-only on unreleased `main`, dedicated UI/CLI pending" in llms.text
    assert "Policy changes and token administration" in llms.text
    assert "Municipal publication windows" not in llms.text
    assert "host module supplies operator UI controls" not in llms.text
    assert "## Operator Control Surface Status" in llms.text
    assert "Turning public agent access off also returns 403" in llms.text
    assert "Persisted source review and meeting summary draft routes" in llms.text
    assert "API docs (`/openapi.json`, `/docs`, `/redoc`, `/favicon.ico`, `/docs/oauth2-redirect`) are blocked for agent Bearer tokens." in llms.text
    assert "agent tokens are blocked on all four" in llms.text
    assert "do not check for a login" not in llms.text
    assert "When `TOWNLIGHT_COMMS_DRAFT_DB_URL` is configured, all four require the operator staff key" in llms.text
    assert "when `TOWNLIGHT_COMMS_DRAFT_DB_URL` is configured, those four routes require the operator staff key" in llms.text
    assert "- `/api/v1/townlight_comms/source-review`\n" not in llms.text
    assert "- `/api/v1/townlight_comms/meeting-summary`\n" not in llms.text

    public_openapi = client.get("/api/v1/public/openapi.json")
    assert public_openapi.status_code == 200
    schema = public_openapi.json()
    assert set(schema["paths"]) == set(PUBLIC_GET_ROUTES)
    assert "securitySchemes" not in schema.get("components", {})
    for item in schema["paths"].values():
        for operation in item.values():
            assert "security" not in operation
    for private_path in (
        "/api/v1/townlight_comms/source-review",
        "/api/v1/townlight_comms/source-review/{review_id}",
        "/api/v1/townlight_comms/meeting-summary",
        "/api/v1/townlight_comms/meeting-summary/{summary_id}",
        "/api/v1/agent/policy",
        "/api/v1/agent/tokens",
        "/api/v1/agent/audit",
        "/api/v1/agent/mcp",
    ):
        assert private_path not in schema["paths"], private_path
    for post_only_public in PUBLIC_POST_ROUTES:
        assert post_only_public not in schema["paths"], post_only_public

    full_paths = app.openapi()["paths"]
    for route in PUBLIC_ROUTES:
        assert route in full_paths, f"runtime app missing public route {route}"

    static_llms = (REPO_ROOT / "docs" / "llms.txt").read_text(encoding="utf-8")
    assert llms.text.splitlines() == static_llms.splitlines()
    static_api = (REPO_ROOT / "docs" / "AGENT-API.md").read_text(encoding="utf-8")
    for route in PUBLIC_ROUTES:
        assert route in static_llms
        assert route in static_api
    for route in PUBLIC_POST_ROUTES:
        assert f"- POST `{route}`\n" in static_llms, route
        assert f"- `{route}`\n" not in static_llms, route
    assert "Municipal publication windows" not in static_llms
    assert "Policy changes and token administration" in static_llms
    assert "do not check for a login" not in static_llms
    assert "## Operator Control Surface Status" in static_llms
    assert "townlight_core_version" in static_api
    assert "1.3.0.dev6" in static_api
    assert "TOWNLIGHT_COMMS_STAFF_API_KEY" in static_api
    assert "townlight-comms.json" in static_api

    manifest = json.loads((REPO_ROOT / "install-manifest.json").read_text(encoding="utf-8"))
    assert manifest["product"] == "Townlight Communications"
    assert manifest["version"] == "1.13.0.3"
    assert manifest["agent_readiness_level"] == 1
    assert manifest["unreleased_main_level"] == 3
    assert manifest["public_endpoints"]["api_base"] == "/api/v1/townlight_comms"
    windows = manifest["platforms"][0]
    assert "townlight-windows-v1.13.0.3" in windows["download_url"]
    assert "townlight-windows-v1.13.0.3" in windows["checksums_url"]
    assert "-PassThru" in windows["headless_bootstrap"]
    assert "exit $p.ExitCode" in windows["headless_bootstrap"]
    assert "API docs (/openapi.json, /docs, /redoc, /favicon.ico, /docs/oauth2-redirect); agent tokens blocked" in manifest[
        "human_only_gates"
    ]


def test_public_agents_off_switch_and_draft_routes_still_work() -> None:
    public_client = _client("198.51.100.22")
    operator_client = _operator_client()
    assert public_client.get("/").status_code == 200
    assert public_client.get("/townlight_comms").status_code == 200
    assert public_client.get("/health").status_code == 200
    assert public_client.get("/robots.txt").status_code == 200

    policy = operator_client.put(
        "/api/v1/agent/policy",
        headers=OPERATOR_HEADERS,
        json={"public_agents_enabled": False},
    )
    assert policy.status_code == 200, policy.text
    assert policy.json()["public_agents_enabled"] is False

    robots = public_client.get("/robots.txt")
    assert robots.status_code == 200
    assert "Content-Signal: search=no, ai-input=no, ai-train=no" in robots.text
    assert "Disallow: /" in robots.text

    for path in (
        "/llms.txt",
        "/api/v1/public/openapi.json",
        "/",
        "/townlight_comms",
    ):
        response = public_client.get(path)
        assert response.status_code == 403, path
        assert response.json()["error"]["code"] == "public_agents_disabled"

    for path, payload in PUBLIC_POST_ROUTES.items():
        response = public_client.post(path, json=payload)
        assert response.status_code == 403, path
        assert response.json()["error"]["code"] == "public_agents_disabled"

    assert public_client.get("/health").status_code == 200
    assert public_client.get("/robots.txt").status_code == 200

    # Persisted draft routes remain reachable when public agents are off.
    review = public_client.post("/api/v1/townlight_comms/source-review", json=SOURCE_REVIEW_PAYLOAD)
    assert review.status_code == 200, review.text
    assert review.json()["review_id"] is None
    summary = public_client.post(
        "/api/v1/townlight_comms/meeting-summary", json=MEETING_SUMMARY_PAYLOAD
    )
    assert summary.status_code == 200, summary.text
    retrieval = public_client.get("/api/v1/townlight_comms/source-review/example")
    assert retrieval.status_code == 503


def test_public_rate_limit_and_health_exemption() -> None:
    operator_client = _operator_client()
    policy = operator_client.put(
        "/api/v1/agent/policy",
        headers=OPERATOR_HEADERS,
        json={"rate_limit_per_minute": 1},
    )
    assert policy.status_code == 200

    client = _client("198.51.100.23")
    first = client.get("/townlight_comms")
    assert first.status_code == 200
    second = client.get("/townlight_comms")
    assert second.status_code == 429
    assert int(second.headers["retry-after"]) >= 1
    assert second.json()["error"]["code"] == "public_rate_limited"
    assert client.get("/health").status_code == 200
    assert client.get("/robots.txt").status_code == 200

    # Discovery and public routes (including public compute POST routes) share one bucket.
    for path in (
        "/llms.txt",
        "/api/v1/public/openapi.json",
        "/",
    ):
        limited = client.get(path)
        assert limited.status_code == 429, path
        assert int(limited.headers["retry-after"]) >= 1
        assert limited.json()["error"]["code"] == "public_rate_limited"
    for path, payload in PUBLIC_POST_ROUTES.items():
        limited_post = client.post(path, json=payload)
        assert limited_post.status_code == 429, path
        assert int(limited_post.headers["retry-after"]) >= 1
        assert limited_post.json()["error"]["code"] == "public_rate_limited"

    # Persisted draft routes are not subject to the public bucket.
    review = client.post("/api/v1/townlight_comms/source-review", json=SOURCE_REVIEW_PAYLOAD)
    assert review.status_code == 200

    # A different client address gets its own bucket.
    other = _client("198.51.100.29")
    assert other.get("/").status_code == 200
    other_limited = other.get("/")
    assert other_limited.status_code == 429
    assert other_limited.json()["error"]["code"] == "public_rate_limited"


def test_delegated_mcp_lifecycle_audit_and_revocation() -> None:
    operator_client = _operator_client()
    minted = operator_client.post(
        "/api/v1/agent/tokens",
        headers=OPERATOR_HEADERS,
        json={"name": "comms-test-agent", "scopes": ["read"]},
    )
    assert minted.status_code == 201, minted.text
    token = minted.json()["bearer_token"]
    token_id = minted.json()["token"]["id"]
    agent_headers = {"Authorization": f"Bearer {token}"}
    agent_client = _client("198.51.100.24")

    disabled = agent_client.post(
        "/api/v1/agent/mcp",
        headers=agent_headers,
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    )
    assert disabled.status_code == 403
    assert disabled.json()["error"]["code"] == "delegated_agents_disabled"

    enabled = operator_client.put(
        "/api/v1/agent/policy",
        headers=OPERATOR_HEADERS,
        json={"delegated_agents_enabled": True},
    )
    assert enabled.status_code == 200

    init = agent_client.post(
        "/api/v1/agent/mcp",
        headers=agent_headers,
        json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
    )
    assert init.status_code == 200
    assert init.json()["result"]["serverInfo"]["name"] == "Townlight Communications"

    notified = agent_client.post(
        "/api/v1/agent/mcp",
        headers=agent_headers,
        json={"jsonrpc": "2.0", "method": "notifications/initialized"},
    )
    assert notified.status_code == 202

    tools = agent_client.post(
        "/api/v1/agent/mcp",
        headers=agent_headers,
        json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    )
    tool_names = {tool["name"] for tool in tools.json()["result"]["tools"]}
    assert tool_names == {"comms_health"}

    call_health = agent_client.post(
        "/api/v1/agent/mcp",
        headers=agent_headers,
        json={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "comms_health", "arguments": {}},
        },
    )
    assert call_health.status_code == 200
    health_payload = json.loads(call_health.json()["result"]["content"][0]["text"])
    assert health_payload["status"] == "ok"
    assert health_payload["service"] == "townlight_comms"
    assert health_payload["version"] == __version__
    assert health_payload["townlight_core_version"] == CORE_VERSION

    for _ in range(5):
        ping = agent_client.post(
            "/api/v1/agent/mcp",
            headers=agent_headers,
            json={"jsonrpc": "2.0", "id": 5, "method": "ping"},
        )
        assert ping.status_code == 200

    audit = operator_client.get("/api/v1/agent/audit", headers=OPERATOR_HEADERS)
    assert audit.status_code == 200
    audit_payload = audit.json()
    assert audit_payload["ping_count"] >= 5
    entries = audit_payload["entries"]
    assert any(entry["path_or_tool"] == "mcp:tool:comms_health" for entry in entries)
    for entry in entries:
        assert {"token_id", "token_name", "method", "path_or_tool", "outcome", "status_code"} <= set(
            entry
        )

    tokens = operator_client.get("/api/v1/agent/tokens", headers=OPERATOR_HEADERS)
    assert tokens.status_code == 200
    assert token not in tokens.text

    revoked = operator_client.delete(
        f"/api/v1/agent/tokens/{token_id}",
        headers=OPERATOR_HEADERS,
    )
    assert revoked.status_code == 200
    after_revoke = agent_client.post(
        "/api/v1/agent/mcp",
        headers=agent_headers,
        json={"jsonrpc": "2.0", "id": 6, "method": "tools/list"},
    )
    assert after_revoke.status_code == 401
    assert after_revoke.json()["error"]["code"] == "agent_token_revoked"


def test_human_only_gate_blocks_agent_tokens_on_draft_and_control_routes() -> None:
    operator_client = _operator_client()
    minted = operator_client.post(
        "/api/v1/agent/tokens",
        headers=OPERATOR_HEADERS,
        json={"name": "human-gate-agent", "scopes": ["read"]},
    )
    assert minted.status_code == 201
    agent_headers = {"Authorization": f"Bearer {minted.json()['bearer_token']}"}
    agent_client = _client("198.51.100.25")

    for method, path, payload in (
        ("POST", "/api/v1/townlight_comms/source-review", SOURCE_REVIEW_PAYLOAD),
        ("GET", "/api/v1/townlight_comms/source-review/r-001", None),
        ("POST", "/api/v1/townlight_comms/meeting-summary", MEETING_SUMMARY_PAYLOAD),
        ("GET", "/api/v1/townlight_comms/meeting-summary/s-001", None),
        ("GET", "/api/v1/agent/policy", None),
        ("PUT", "/api/v1/agent/policy", {}),
        ("GET", "/api/v1/agent/tokens", None),
        ("POST", "/api/v1/agent/tokens", {"name": "x", "scopes": ["read"]}),
        ("DELETE", "/api/v1/agent/tokens/tok-001", None),
        ("GET", "/api/v1/agent/audit", None),
        ("GET", "/openapi.json", None),
        ("GET", "/docs", None),
        ("GET", "/redoc", None),
        ("GET", "/favicon.ico", None),
        ("GET", "/docs/oauth2-redirect", None),
    ):
        response = agent_client.request(method, path, headers=agent_headers, json=payload)
        assert response.status_code == 403, f"{method} {path} returned {response.status_code}"
        assert response.json()["detail"] == "This operation requires a human operator session."

    # Discovery and public routes remain reachable with an agent Bearer token.
    for path in (
        "/health",
        "/robots.txt",
        "/llms.txt",
        "/api/v1/public/openapi.json",
        "/",
        "/townlight_comms",
    ):
        assert agent_client.get(path, headers=agent_headers).status_code == 200, path
    for path, payload in PUBLIC_POST_ROUTES.items():
        response = agent_client.post(path, headers=agent_headers, json=payload)
        assert response.status_code == 200, path


def test_draft_persistence_is_human_only_with_database_configured(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    db_path = tmp_path / "townlight-comms-agent-ready.db"
    db_url = f"sqlite+pysqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("TOWNLIGHT_COMMS_DRAFT_DB_URL", db_url)
    _dispose_draft_repository()
    try:
        operator_client = _operator_client()
        minted = operator_client.post(
            "/api/v1/agent/tokens",
            headers=OPERATOR_HEADERS,
            json={"name": "persistence-gate-agent", "scopes": ["read"]},
        )
        assert minted.status_code == 201, minted.text
        agent_headers = {"Authorization": f"Bearer {minted.json()['bearer_token']}"}
        agent_client = _client("198.51.100.27")

        blocked_review = agent_client.post(
            "/api/v1/townlight_comms/source-review",
            headers=agent_headers,
            json=SOURCE_REVIEW_PAYLOAD,
        )
        assert blocked_review.status_code == 403
        assert blocked_review.json()["detail"] == (
            "This operation requires a human operator session."
        )
        blocked_summary = agent_client.post(
            "/api/v1/townlight_comms/meeting-summary",
            headers=agent_headers,
            json=MEETING_SUMMARY_PAYLOAD,
        )
        assert blocked_summary.status_code == 403

        repository = CommunicationsDraftRepository(db_url=db_url)
        try:
            with repository.engine.begin() as connection:
                review_count = connection.execute(
                    sa.select(sa.func.count()).select_from(source_review_records)
                ).scalar_one()
                summary_count = connection.execute(
                    sa.select(sa.func.count()).select_from(meeting_summary_records)
                ).scalar_one()
            assert review_count == 0
            assert summary_count == 0
        finally:
            repository.engine.dispose()

        # Without the staff key, the draft routes return 403 and write no rows.
        unauthenticated_client = _client("198.51.100.28")
        no_key_post = unauthenticated_client.post(
            "/api/v1/townlight_comms/source-review",
            json=SOURCE_REVIEW_PAYLOAD,
        )
        assert no_key_post.status_code == 403, no_key_post.text
        no_key_summary = unauthenticated_client.post(
            "/api/v1/townlight_comms/meeting-summary",
            json=MEETING_SUMMARY_PAYLOAD,
        )
        assert no_key_summary.status_code == 403, no_key_summary.text
        no_key_get = unauthenticated_client.get(
            "/api/v1/townlight_comms/source-review/r-001"
        )
        assert no_key_get.status_code == 403, no_key_get.text
        no_key_summary_get = unauthenticated_client.get(
            "/api/v1/townlight_comms/meeting-summary/s-001"
        )
        assert no_key_summary_get.status_code == 403, no_key_summary_get.text
        wrong_role = {
            "X-Townlight-Comms-Staff-Key": "test-comms-staff-key",
            "X-Townlight-Comms-Role": "viewer",
        }
        wrong_key = {
            "X-Townlight-Comms-Staff-Key": "wrong-key",
            "X-Townlight-Comms-Role": "staff",
        }
        for bad_headers in (wrong_role, wrong_key):
            assert unauthenticated_client.post(
                "/api/v1/townlight_comms/source-review",
                headers=bad_headers,
                json=SOURCE_REVIEW_PAYLOAD,
            ).status_code == 403
            assert unauthenticated_client.post(
                "/api/v1/townlight_comms/meeting-summary",
                headers=bad_headers,
                json=MEETING_SUMMARY_PAYLOAD,
            ).status_code == 403
            assert unauthenticated_client.get(
                "/api/v1/townlight_comms/source-review/r-001",
                headers=bad_headers,
            ).status_code == 403
            assert unauthenticated_client.get(
                "/api/v1/townlight_comms/meeting-summary/s-001",
                headers=bad_headers,
            ).status_code == 403
        saved_key = os.environ.pop("TOWNLIGHT_COMMS_STAFF_API_KEY", None)
        try:
            assert unauthenticated_client.post(
                "/api/v1/townlight_comms/source-review",
                headers=OPERATOR_HEADERS,
                json=SOURCE_REVIEW_PAYLOAD,
            ).status_code == 503
            assert unauthenticated_client.post(
                "/api/v1/townlight_comms/meeting-summary",
                headers=OPERATOR_HEADERS,
                json=MEETING_SUMMARY_PAYLOAD,
            ).status_code == 503
            assert unauthenticated_client.get(
                "/api/v1/townlight_comms/source-review/r-001",
                headers=OPERATOR_HEADERS,
            ).status_code == 503
            assert unauthenticated_client.get(
                "/api/v1/townlight_comms/meeting-summary/s-001",
                headers=OPERATOR_HEADERS,
            ).status_code == 503
        finally:
            if saved_key is not None:
                os.environ["TOWNLIGHT_COMMS_STAFF_API_KEY"] = saved_key
        repository = CommunicationsDraftRepository(db_url=db_url)
        try:
            with repository.engine.begin() as connection:
                assert connection.execute(
                    sa.select(sa.func.count()).select_from(source_review_records)
                ).scalar_one() == 0
                assert connection.execute(
                    sa.select(sa.func.count()).select_from(meeting_summary_records)
                ).scalar_one() == 0
        finally:
            repository.engine.dispose()

        # A human POST writes a row and can retrieve it.
        saved = operator_client.post(
            "/api/v1/townlight_comms/source-review",
            headers=OPERATOR_HEADERS,
            json=SOURCE_REVIEW_PAYLOAD,
        )
        assert saved.status_code == 200, saved.text
        review_id = saved.json()["review_id"]
        assert review_id
        fetched = operator_client.get(
            f"/api/v1/townlight_comms/source-review/{review_id}",
            headers=OPERATOR_HEADERS,
        )
        assert fetched.status_code == 200
        assert fetched.json()["source_titles"] == ["Council packet"]

        # With public agents OFF, a human POST to the draft route still succeeds.
        off = operator_client.put(
            "/api/v1/agent/policy",
            headers=OPERATOR_HEADERS,
            json={"public_agents_enabled": False},
        )
        assert off.status_code == 200
        still_saved = operator_client.post(
            "/api/v1/townlight_comms/meeting-summary",
            headers=OPERATOR_HEADERS,
            json=MEETING_SUMMARY_PAYLOAD,
        )
        assert still_saved.status_code == 200, still_saved.text
        assert still_saved.json()["summary_id"]
    finally:
        _dispose_draft_repository()


def test_operator_requires_human_staff_key_session_in_default_mode(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = _client("198.51.100.26")
    monkeypatch.delenv("TOWNLIGHT_COMMS_STAFF_API_KEY", raising=False)
    unconfigured = client.get("/api/v1/agent/policy", headers=OPERATOR_HEADERS)
    assert unconfigured.status_code == 503
    assert "TOWNLIGHT_COMMS_STAFF_API_KEY" in unconfigured.text

    monkeypatch.setenv("TOWNLIGHT_COMMS_STAFF_API_KEY", "test-comms-staff-key")
    missing = client.get("/api/v1/agent/policy")
    assert missing.status_code == 403

    wrong_role = client.get(
        "/api/v1/agent/policy",
        headers={
            "X-Townlight-Comms-Staff-Key": "test-comms-staff-key",
            "X-Townlight-Comms-Role": "auditor",
        },
    )
    assert wrong_role.status_code == 403

    wrong_key = client.get(
        "/api/v1/agent/policy",
        headers={
            "X-Townlight-Comms-Staff-Key": "not-the-key",
            "X-Townlight-Comms-Role": "staff",
        },
    )
    assert wrong_key.status_code == 403

    allowed = client.get("/api/v1/agent/policy", headers=OPERATOR_HEADERS)
    assert allowed.status_code == 200
    assert allowed.json()["public_agents_enabled"] is True

    app.dependency_overrides[require_agent_operator] = lambda: "override-operator"
    try:
        overridden = client.get("/api/v1/agent/policy")
        assert overridden.status_code == 200
    finally:
        app.dependency_overrides.pop(require_agent_operator, None)


def test_env_policy_typo_fails_closed_and_sidecar_precedence(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    policy = load_policy_from_env("TOWNLIGHT_COMMS")
    assert policy.public_agents_enabled is True
    assert policy.ai_training_allowed is False
    assert policy.delegated_agents_enabled is False
    assert policy.rate_limit_per_minute == 60

    monkeypatch.setenv("TOWNLIGHT_COMMS_PUBLIC_AGENTS_ENABLED", "tru")
    typo_policy = load_policy_from_env("TOWNLIGHT_COMMS")
    assert typo_policy.public_agents_enabled is False

    override = tmp_path / "override.json"
    profile_root = tmp_path / "profile"
    monkeypatch.setenv("TOWNLIGHT_COMMS_AGENT_ACCESS_PATH", str(override))
    monkeypatch.setenv("TOWNLIGHT_PROFILE_ROOT", str(profile_root))
    # When both are set, the explicit agent-access override wins.
    assert resolve_agent_access_path() == override

    monkeypatch.delenv("TOWNLIGHT_COMMS_AGENT_ACCESS_PATH")
    assert resolve_agent_access_path() == profile_root / "agent-access" / "townlight-comms.json"

    monkeypatch.delenv("TOWNLIGHT_PROFILE_ROOT")
    monkeypatch.setenv("TOWNLIGHT_COMMS_TESTING", "1")
    testing_path = resolve_agent_access_path()
    assert testing_path.parent.name == "townlight-agent-access"
    assert testing_path.name.startswith("townlight-comms-")

    monkeypatch.delenv("TOWNLIGHT_COMMS_TESTING")
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    if os.name == "nt":
        assert resolve_agent_access_path().name == "townlight-comms.json"


def test_mount_uses_comms_env_prefix_for_default_policy(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    assert ENV_PREFIX == "TOWNLIGHT_COMMS"
    monkeypatch.setenv("TOWNLIGHT_COMMS_AGENT_ACCESS_PATH", str(tmp_path / "agent-access.json"))
    monkeypatch.setenv("TOWNLIGHT_COMMS_PUBLIC_AGENTS_ENABLED", "false")
    monkeypatch.setenv("TOWNLIGHT_COMMS_AI_TRAINING_ALLOWED", "true")
    monkeypatch.setenv("TOWNLIGHT_COMMS_DELEGATED_AGENTS_ENABLED", "true")
    monkeypatch.setenv("TOWNLIGHT_COMMS_AGENT_RATE_LIMIT_PER_MINUTE", "17")

    fresh_app = FastAPI()
    store = mount_comms_agent_ready(fresh_app)
    policy = store.policy()
    assert policy.public_agents_enabled is False
    assert policy.ai_training_allowed is True
    assert policy.delegated_agents_enabled is True
    assert policy.rate_limit_per_minute == 17

    # A different prefix must not pick up TOWNLIGHT_COMMS_* values.
    other = load_policy_from_env("OTHER_MODULE")
    assert other.public_agents_enabled is True
    assert other.ai_training_allowed is False
    assert other.delegated_agents_enabled is False
    assert other.rate_limit_per_minute == 60


def test_root_path_prefix_enforces_public_policy_and_mcp() -> None:
    operator_client = _operator_client()
    minted = operator_client.post(
        "/api/v1/agent/tokens",
        headers=OPERATOR_HEADERS,
        json={"name": "root-path-agent", "scopes": ["read"]},
    )
    assert minted.status_code == 201, minted.text
    token = minted.json()["bearer_token"]
    enabled = operator_client.put(
        "/api/v1/agent/policy",
        headers=OPERATOR_HEADERS,
        json={"delegated_agents_enabled": True, "public_agents_enabled": False},
    )
    assert enabled.status_code == 200

    prefixed = TestClient(app, client=("198.51.100.30", 50000), root_path="/comms")
    off_page = prefixed.get("/comms/townlight_comms")
    assert off_page.status_code == 403
    assert off_page.json()["error"]["code"] == "public_agents_disabled"

    mcp = prefixed.post(
        "/comms/api/v1/agent/mcp",
        headers={"Authorization": f"Bearer {token}"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    )
    assert mcp.status_code == 200, mcp.text
    assert {tool["name"] for tool in mcp.json()["result"]["tools"]} == {"comms_health"}


def test_trusted_proxy_isolates_resident_public_rate_limit_buckets() -> None:
    from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

    operator_client = _operator_client()
    policy = operator_client.put(
        "/api/v1/agent/policy",
        headers=OPERATOR_HEADERS,
        json={"rate_limit_per_minute": 1},
    )
    assert policy.status_code == 200

    proxied = ProxyHeadersMiddleware(app, trusted_hosts=["172.30.0.1"])
    gateway_client = TestClient(proxied, client=("172.30.0.1", 50000))
    resident_a = gateway_client.get(
        "/townlight_comms",
        headers={"X-Forwarded-For": "203.0.113.10"},
    )
    assert resident_a.status_code == 200
    resident_b = gateway_client.get(
        "/townlight_comms",
        headers={"X-Forwarded-For": "203.0.113.11"},
    )
    assert resident_b.status_code == 200
    resident_a_again = gateway_client.get(
        "/townlight_comms",
        headers={"X-Forwarded-For": "203.0.113.10"},
    )
    assert resident_a_again.status_code == 429
    assert resident_a_again.json()["error"]["code"] == "public_rate_limited"

    # An untrusted peer cannot rotate X-Forwarded-For to get fresh buckets.
    untrusted = TestClient(proxied, client=("198.51.100.40", 50000))
    first = untrusted.get(
        "/townlight_comms",
        headers={"X-Forwarded-For": "203.0.113.20"},
    )
    assert first.status_code == 200
    second = untrusted.get(
        "/townlight_comms",
        headers={"X-Forwarded-For": "203.0.113.21"},
    )
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "public_rate_limited"


class _UvicornRootPath:
    """Simulate uvicorn setting scope['path'] = root_path + request path."""

    def __init__(self, target_app: Any, root_path: str) -> None:
        self.app = target_app
        self.root_path = root_path

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] == "http":
            scope = dict(scope)
            scope["root_path"] = self.root_path
            scope["path"] = self.root_path + scope["path"]
        await self.app(scope, receive, send)


def test_trailing_newline_path_cannot_bypass_public_policy_or_rate_limit() -> None:
    operator_client = _operator_client()
    off = operator_client.put(
        "/api/v1/agent/policy",
        headers=OPERATOR_HEADERS,
        json={"public_agents_enabled": False},
    )
    assert off.status_code == 200

    client = _client("198.51.100.41")
    for path in (
        "/townlight_comms%0A",
        "/llms.txt%0A",
        "/api/v1/public/openapi.json%0A",
    ):
        response = client.get(path)
        assert response.status_code == 403, path
        assert response.json()["error"]["code"] == "public_agents_disabled"
    for path, payload in PUBLIC_POST_ROUTES.items():
        response = client.post(path + "%0A", json=payload)
        assert response.status_code == 403, path
        assert response.json()["error"]["code"] == "public_agents_disabled"

    enabled = operator_client.put(
        "/api/v1/agent/policy",
        headers=OPERATOR_HEADERS,
        json={"public_agents_enabled": True, "rate_limit_per_minute": 1},
    )
    assert enabled.status_code == 200
    app.state.public_rate_limiter.reset()

    limited_client = _client("198.51.100.42")
    first = limited_client.post(
        "/api/v1/townlight_comms/faq%0A",
        json=PUBLIC_POST_ROUTES["/api/v1/townlight_comms/faq"],
    )
    assert first.status_code != 429, first.text
    for _ in range(2):
        limited = limited_client.post(
            "/api/v1/townlight_comms/faq%0A",
            json=PUBLIC_POST_ROUTES["/api/v1/townlight_comms/faq"],
        )
        assert limited.status_code == 429, limited.text
        assert limited.json()["error"]["code"] == "public_rate_limited"

    other = _client("198.51.100.43")
    first_page = other.get("/townlight_comms%0A")
    assert first_page.status_code in {200, 404}, first_page.text
    second_page = other.get("/townlight_comms%0A")
    assert second_page.status_code == 429
    assert second_page.json()["error"]["code"] == "public_rate_limited"


def test_trailing_slash_root_path_enforces_public_policy_rate_limit_and_mcp() -> None:
    operator_client = _operator_client()
    minted = operator_client.post(
        "/api/v1/agent/tokens",
        headers=OPERATOR_HEADERS,
        json={"name": "trailing-slash-root-agent", "scopes": ["read"]},
    )
    assert minted.status_code == 201, minted.text
    token = minted.json()["bearer_token"]
    off = operator_client.put(
        "/api/v1/agent/policy",
        headers=OPERATOR_HEADERS,
        json={"delegated_agents_enabled": True, "public_agents_enabled": False},
    )
    assert off.status_code == 200

    prefixed = TestClient(app, client=("198.51.100.31", 50000), root_path="/comms/")
    for path in (
        "/comms//townlight_comms",
        "/comms//llms.txt",
        "/comms//api/v1/public/openapi.json",
    ):
        response = prefixed.get(path)
        assert response.status_code == 403, (path, response.text)
        assert response.json()["error"]["code"] == "public_agents_disabled"
    for exempt_path in ("/comms//health", "/comms//robots.txt"):
        exempt = prefixed.get(exempt_path)
        assert exempt.status_code == 200, (exempt_path, exempt.text)
    for path, payload in PUBLIC_POST_ROUTES.items():
        response = prefixed.post("/comms/" + path, json=payload)
        assert response.status_code == 403, (path, response.text)
        assert response.json()["error"]["code"] == "public_agents_disabled"
    agent_headers = {"Authorization": f"Bearer {token}"}
    assert prefixed.post(
        "/comms//api/v1/townlight_comms/source-review",
        headers=agent_headers,
        json=SOURCE_REVIEW_PAYLOAD,
    ).status_code == 403
    assert prefixed.get(
        "/comms//api/v1/townlight_comms/meeting-summary/s-001",
        headers=agent_headers,
    ).status_code == 403
    assert prefixed.get(
        "/api/v1/townlight_comms/meeting-summary/s-001%0A",
        headers=agent_headers,
    ).status_code == 403

    mcp = prefixed.post(
        "/comms//api/v1/agent/mcp",
        headers={"Authorization": f"Bearer {token}"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    )
    assert mcp.status_code == 200, mcp.text
    assert {tool["name"] for tool in mcp.json()["result"]["tools"]} == {"comms_health"}

    enabled = operator_client.put(
        "/api/v1/agent/policy",
        headers=OPERATOR_HEADERS,
        json={"public_agents_enabled": True, "rate_limit_per_minute": 1},
    )
    assert enabled.status_code == 200
    app.state.public_rate_limiter.reset()
    limited = TestClient(app, client=("198.51.100.32", 50000), root_path="/comms/")
    first = limited.post(
        "/comms//api/v1/townlight_comms/faq",
        json=PUBLIC_POST_ROUTES["/api/v1/townlight_comms/faq"],
    )
    assert first.status_code != 429, first.text
    for _ in range(2):
        blocked = limited.post(
            "/comms//api/v1/townlight_comms/faq",
            json=PUBLIC_POST_ROUTES["/api/v1/townlight_comms/faq"],
        )
        assert blocked.status_code == 429, blocked.text
        assert blocked.json()["error"]["code"] == "public_rate_limited"


def test_odd_root_path_values_enforce_public_policy_and_rate_limit() -> None:
    operator_client = _operator_client()
    off = operator_client.put(
        "/api/v1/agent/policy",
        headers=OPERATOR_HEADERS,
        json={"public_agents_enabled": False},
    )
    assert off.status_code == 200

    for index, root_path in enumerate(("comms", "comms/", "//comms")):
        wrapped = _UvicornRootPath(app, root_path)
        client = TestClient(wrapped, client=(f"198.51.100.{60 + index}", 50000))
        for path in ("/", "/townlight_comms", "/llms.txt", "/api/v1/public/openapi.json"):
            response = client.get(path)
            assert response.status_code == 403, (root_path, path, response.text)
            assert response.json()["error"]["code"] == "public_agents_disabled"
        post_response = client.post(
            "/api/v1/townlight_comms/faq",
            json=PUBLIC_POST_ROUTES["/api/v1/townlight_comms/faq"],
        )
        assert post_response.status_code == 403, (root_path, post_response.text)
        assert post_response.json()["error"]["code"] == "public_agents_disabled"

    enabled = operator_client.put(
        "/api/v1/agent/policy",
        headers=OPERATOR_HEADERS,
        json={"public_agents_enabled": True, "rate_limit_per_minute": 1},
    )
    assert enabled.status_code == 200
    for index, root_path in enumerate(("comms", "comms/", "//comms")):
        app.state.public_rate_limiter.reset()
        wrapped = _UvicornRootPath(app, root_path)
        client = TestClient(wrapped, client=(f"198.51.100.{70 + index}", 50000))
        first = client.get("/townlight_comms")
        assert first.status_code == 200, (root_path, first.text)
        second = client.get("/townlight_comms")
        assert second.status_code == 429, (root_path, second.text)
        assert second.json()["error"]["code"] == "public_rate_limited"


def test_blank_draft_db_url_treated_as_unconfigured(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client("198.51.100.81")
    for blank in ("", "   "):
        monkeypatch.setenv("TOWNLIGHT_COMMS_DRAFT_DB_URL", blank)
        _dispose_draft_repository()
        get_resp = client.get("/api/v1/townlight_comms/meeting-summary/s-001")
        assert get_resp.status_code == 503, (blank, get_resp.text)
        post_resp = client.post(
            "/api/v1/townlight_comms/meeting-summary",
            json=MEETING_SUMMARY_PAYLOAD,
        )
        assert post_resp.status_code == 200, (blank, post_resp.text)
        assert post_resp.json()["summary_id"] is None
