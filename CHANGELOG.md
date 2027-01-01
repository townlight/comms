# Changelog

All notable changes to Townlight Communications are documented here.

## [Unreleased]

### Added

- Added ForkCommons Agent-Ready Standard v1.0 support on unreleased `main` (Level 3): `/robots.txt`, `/llms.txt`, `/api/v1/public/openapi.json`, operator-managed public-agent policy and per-client rate limit, scoped delegated Bearer tokens, `POST /api/v1/agent/mcp` with the `comms_health` tool, and a bounded persisted audit log.
- Added `install-manifest.json` (Level 1 for the signed Windows `townlight-windows-v1.13.0.3` release; `unreleased_main_level` 3), `docs/AGENT-API.md`, and `docs/llms.txt`.
- Human-only gates block delegated agent Bearer tokens on the persisted source review and meeting summary draft routes, Agent Access controls, and API docs (`/openapi.json`, `/docs`, `/redoc`, `/favicon.ico`, `/docs/oauth2-redirect`).

### Changed

- Updated the Townlight Core dependency pin to `townlight-core==1.3.0.dev6`.
- Added a staff-key check (`X-Townlight-Comms-Staff-Key` matching `TOWNLIGHT_COMMS_STAFF_API_KEY` plus `X-Townlight-Comms-Role: staff`) on the four persisted source review and meeting summary draft routes when `TOWNLIGHT_COMMS_DRAFT_DB_URL` is configured; stateless draft calls remain unchanged. Agent Access administration requires the same staff key.

## [0.2.1] - Townlight Windows 1.11.0.1

- License note: versions already released keep the license they shipped with (AGPL-3.0-only); new versions are Apache-2.0 for code and CC BY 4.0 for documents.
- Added approved Library and Elections source snapshots to the existing Communications workflow. Each source requires its own approval before the separate Communications review and approval.
- Bound Elections publication to the approved title, body, official citation and source version. A correction uses the existing article URL and preserves immutable Records archives for prior revisions.
- See [Townlight for Windows 1.11.0.1](https://github.com/townlight/townlight/releases/tag/townlight-windows-v1.11.0.1) for the signed installer and verification coverage.

## [0.2.0] - Townlight Windows 1.10.0.1

- Added immutable revision approval, ordered correction and withdrawal, and approved source snapshot and attachment capture.
- Added scheduled website and email publication through the host, plus subscriber confirmation, preferences, and unsubscribe.
- Archived published bytes and receipts in Records under the separate Records permission.
- See the [signed Windows release](https://github.com/townlight/townlight/releases/tag/townlight-windows-v1.10.0.1) and its [acceptance record](https://github.com/townlight/townlight/releases/download/townlight-windows-v1.10.0.1/ACCEPTANCE-Windows-1.10.0.1.md).

## [0.1.1] - 2026-04-28

### Added

- Optional SQLAlchemy-backed source review and meeting summary draft records via `CIVICCOMMS_DRAFT_DB_URL`.
- Source review and meeting summary retrieval endpoints for persisted records.

### Changed

- Dependency-alignment release: moved CivicComms to `civiccore==0.3.0` while preserving the existing v0.1.0 runtime foundation behavior.
- Updated CI, verification gates, package metadata, docs, runtime tests, landing page, and public UI labels for the v0.1.1 release.

## [0.1.0] - 2026-04-27

### Added

- FastAPI package/runtime foundation pinned to `civiccore==0.2.0`.
- Source-readiness review helper requiring named source material and citations.
- Meeting summary draft outline helper.
- Plain-language ordinance explainer draft helper.
- Newsletter and FAQ draft scaffold helpers.
- Audience-specific variant draft helper.
- Accessible public sample UI at `/civiccomms` with browser QA coverage.
- Release gate: tests, docs, placeholder import guard, Ruff, and build artifact checks.

### Not Shipped

- Autonomous publication, campaign or advocacy content, legal advice, certified translation, live LLM calls, social media posting, and communications system-of-record integrations.
