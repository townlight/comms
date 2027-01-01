# Townlight Communications 0.2.1 User Manual

## Status and scope

Townlight Communications 0.2.1 first shipped with [Townlight for Windows 1.11.0.1](https://github.com/townlight/townlight/releases/tag/townlight-windows-v1.11.0.1) and is included in [Townlight for Windows 1.13.0.3](https://github.com/townlight/townlight/releases/tag/townlight-windows-v1.13.0.3). It adds exact approved source snapshots for Library and Elections. On unreleased `main`, the dependency is Townlight Core 1.3.0.dev7. Windows 1.13.0.3 ships Townlight Core 1.3.0.dev4. Follow the [Townlight staff integration guide](https://github.com/townlight/townlight/blob/main/docs/windows-utilities-library-elections.md) for module handoffs, backup, and recovery.

This module is released as part of the Townlight Windows suite. For the current release, see [Townlight for Windows 1.13.0.3](https://github.com/townlight/townlight/releases/tag/townlight-windows-v1.13.0.3).

The canonical application is the Communications workspace in the Townlight Windows staff shell with existing roles: local-admin and city-staff have all active profile-module capabilities plus Records; clerk has Meetings, Notice, Access, 311, Communications and Parks workflow access, but not Records, Code or Data; records-staff has Records only; code-staff has Code only. Aggregate Data approval uses local-admin. Records archive handoff and retrieval use the separate Records permission. 

## Staff workflow

1. Create or reopen a draft. Select sources from Meetings, Code, Notice, 311 or Parks, plus approved Library and Elections sources. Library/Elections source approval is a prerequisite, not a substitute for Communications approval. For Elections, Communications binds the approved public title, body, citation and version exactly; changing any of those requires a revised Elections approval plus a separate Communications approval. Normal Library editorial flow is unchanged.
2. Save the draft and run an Access check. Review and approve one exact revision. Approval applies to that revision only; later edits clear it. A revised source requires a ref refresh and a new Communications revision with separate approval; existing published v1 stays available until an approved correction. No new publisher is introduced.
3. Schedule publication to the website and email for the approved revision.
4. Publish, then archive the published revision to Records BEFORE editing, correcting, or withdrawing it; Records producer archive handoff requires both the module and Records access, so use city-staff or local-admin; Records retrieval can also use records-staff. Corrections preserve prior revisions, and withdrawal prevents stale content from being restored.

Captured approved Library/Elections source snapshots, public URLs, digests and revision provenance remain with the article through the fixed protected `/desktop/v1/{module}/items/{id}/source` provenance endpoint; this endpoint is specific to Library/Elections source provenance, not all sources or attachments. The public article uses the existing actual Communications URL; there is no new Library/Elections public page. Public attachments require review. Private notes never enter captured source content, and private source content cannot be published; missing, private or stale sources block approval. The separate Records permission is unchanged.

## Portal, email and delivery

The host configuration supplies the portal credential and origin. Normal operation uses an unattended host service, not an operator window, so scheduled work can complete after the staff app closes. Website tasks travel through the existing authenticated portal receiver, with receipt URL and hash retained.

Email uses the city email settings shared with 311 SMTP. Subscribers must confirm their email address and can manage preferences or unsubscribe. Queued means pending, not SMTP accepted. Only sent means SMTP accepted the message, not human receipt. Failed and uncertain results are shown separately, and an uncertain send is never retried automatically. Deterministic message identifiers and durable records support safe retries only when non-delivery is known.

## Records and roles

The Records archive stores the actual published bytes, source references, attachments and receipts, and returns a real identifier. Records retrieval requires Records access. Existing staff roles continue to control drafting, review and approval; no resident account can see staff drafts or private source data. Publication metrics are limited to explicit approved aggregate reporting, not subscriber lists.

## Windows 1.13.0.3 current release

Townlight for Windows 1.13.0.3 is the current signed public beta. See the [release notes](https://github.com/townlight/townlight/releases/tag/townlight-windows-v1.13.0.3) and [acceptance record](https://github.com/townlight/townlight/releases/download/townlight-windows-v1.13.0.3/ACCEPTANCE-Windows-1.13.0.3.md).

Townlight for Windows 1.13.0.3 is a feature update. It adds the Request pile and draft answers to Townlight Records on Windows: a clerk can bring in public records requests from email files, lists, or a read-only mailbox, count due dates under the Colorado and Massachusetts records laws, and draft, approve, and send answers one request at a time. It adds released-before copies, a requester's private page for requests sent from the town website, and optional local-AI help to find repeat requests (off until an administrator turns it on). Townlight Safety 0.1.1 is included as an unpublished `inspections-preview` candidate: it stores approved public information, training records, and aggregate statistics, excludes criminal-justice information, and is not police records. The city website gets fixes for Parks, 311, email preferences, meeting captions, and public records requests. Security fixes stop the Resident/Public walk-up screen from showing other people's records requests and clear staff data when switching to Resident/Public. Townlight Core is 1.3.0.dev4, Townlight Records 1.8.3, Townlight Meetings 1.0.9, and Townlight Code 1.0.11. No module version changed from 1.13.0.2.

Townlight for Windows 1.13.0.3 was tested on the exact signed installer: a fresh installation and an upgrade from 1.13.0.2 passed in strict mode, and uninstall kept every city data file unchanged. These tests use synthetic data and a test portal, not real city data.

Communications 0.2.0 remains documented in [Townlight for Windows 1.10.0.1](https://github.com/townlight/townlight/releases/tag/townlight-windows-v1.10.0.1). Its [release acceptance record](https://github.com/townlight/townlight/releases/download/townlight-windows-v1.10.0.1/ACCEPTANCE-Windows-1.10.0.1.md) covers the 311, Communications, and Parks workflows, including a scheduled portal post, controlled SMTP delivery and Records retrieval after the desktop closed.

## Technical architecture

```mermaid
flowchart LR
  UI["TypeScript staff UI"] --> Native["Fixed native command"]
  Native --> API["Loopback staff API"]
  API --> DB[("PostgreSQL durable records")]
  DB --> Queue["Durable queue"]
  Queue --> Worker["Host worker with task leases"]
  Worker --> Portal["Authenticated portal receiver"]
  Worker --> SMTP["City SMTP shared with 311"]
```

The desktop runtime is `/desktop/v1/communications`, protected by native staff authentication. Browser requests use a fixed native command allowlist and cannot choose arbitrary URLs. Portal inbound operations use encrypted authenticated inbox and pump patterns; the desktop service remains private. Production uses a real PostgreSQL schema with explicit migration. Revisions are immutable and approval binds the exact public-content hash. Optimistic revisions and database transactions prevent lost updates from concurrent edits. Plain text is stored and escaped paragraphs are rendered; HTML is not trusted.

Source eligibility is checked at runtime against the owning module; user-supplied flags cannot authorize publication. The email outbox has durable state separate from 311, and subscriber tokens are hashed and private. The host service owns portal credentials and origin configuration.

Back up database data, profile keys, durable queue work and Records files as one unit. The product does not provide Mac or Linux installation instructions.

Documentation authoring and translation provenance are recorded separately from product implementation.

## Agent-Ready Standard v1.0

### For Non-Technical Users

Townlight Communications publishes a small public discovery surface for automated assistants: `/robots.txt`, `/llms.txt`, and a read-only OpenAPI description at `/api/v1/public/openapi.json`. Public agents can read the root status JSON and the public communications page at `/townlight_comms`, and use the public communications helper POST routes (`/api/v1/townlight_comms/ordinance-summary`, `/newsletter`, `/faq`, `/audience-variant`). AI model training crawlers are off by default.

Staff can turn public-agent access on or off and set a per-minute rate limit through the authenticated Agent Access API (`/api/v1/agent/policy`). These Agent Access controls are part of the unreleased standalone service API on `main`, not the Windows app. Turning public-agent access off also pauses the shared public routes (`/`, `/townlight_comms`, and the public communications helper POST routes) for human visitors until it is turned back on; `/health` and `/robots.txt` stay available, and the persisted draft routes keep working. Delegated agent access is off until a staff operator mints a scoped token and enables it. The persisted source review and meeting summary draft routes (`POST /api/v1/townlight_comms/source-review`, `GET /api/v1/townlight_comms/source-review/{review_id}`, `POST /api/v1/townlight_comms/meeting-summary`, `GET /api/v1/townlight_comms/meeting-summary/{summary_id}`), Agent Access controls, and API documentation pages are blocked for delegated agent tokens. When `TOWNLIGHT_COMMS_DRAFT_DB_URL` is configured, all four draft routes and the Agent Access controls require the `X-Townlight-Comms-Staff-Key` staff key matching `TOWNLIGHT_COMMS_STAFF_API_KEY` plus `X-Townlight-Comms-Role: staff`.

### For IT and Technical Staff

- Discovery endpoints: `GET /robots.txt`, `GET /llms.txt`, `GET /api/v1/public/openapi.json`.
- Public routes (policy and shared per-client rate limit): `GET /`, `GET /townlight_comms`, and `POST /api/v1/townlight_comms/ordinance-summary`, `POST /api/v1/townlight_comms/newsletter`, `POST /api/v1/townlight_comms/faq`, `POST /api/v1/townlight_comms/audience-variant`; `GET /health` and `GET /robots.txt` are exempt.
- Persisted draft routes (agent tokens blocked; not public and not rate-limited): `POST /api/v1/townlight_comms/source-review`, `GET /api/v1/townlight_comms/source-review/{review_id}`, `POST /api/v1/townlight_comms/meeting-summary`, `GET /api/v1/townlight_comms/meeting-summary/{summary_id}`. Agent tokens are blocked on all four. The POST routes persist a draft when `TOWNLIGHT_COMMS_DRAFT_DB_URL` is configured (stateless otherwise); when it is configured, all four routes require the `X-Townlight-Comms-Staff-Key` staff key matching `TOWNLIGHT_COMMS_STAFF_API_KEY` plus `X-Townlight-Comms-Role: staff`.
- Operator controls (human operator staff-key session: `X-Townlight-Comms-Staff-Key` matching `TOWNLIGHT_COMMS_STAFF_API_KEY` plus `X-Townlight-Comms-Role: staff`; unconfigured key 503, wrong role or missing/invalid key 403; API-only on unreleased `main`, dedicated UI/CLI pending): `GET/PUT /api/v1/agent/policy`, `GET/POST /api/v1/agent/tokens`, `DELETE /api/v1/agent/tokens/{id}`, `GET /api/v1/agent/audit`.
- API docs and docs assets (`/openapi.json`, `/docs`, `/redoc`, `/favicon.ico`, `/docs/oauth2-redirect`): agent tokens blocked.
- Delegated MCP endpoint: `POST /api/v1/agent/mcp` (JSON-RPC 2.0; default off; scoped `Authorization: Bearer tl_agent_...` tokens; tool `comms_health`).
- Environment defaults: `TOWNLIGHT_COMMS_PUBLIC_AGENTS_ENABLED` (default true), `TOWNLIGHT_COMMS_AI_TRAINING_ALLOWED` (default false), `TOWNLIGHT_COMMS_DELEGATED_AGENTS_ENABLED` (default false), `TOWNLIGHT_COMMS_AGENT_RATE_LIMIT_PER_MINUTE` (default 60), `TOWNLIGHT_COMMS_AGENT_ACCESS_PATH` (sidecar path). Invalid boolean values fail closed; invalid rate-limit values fall back to 60; once the sidecar exists, it wins over environment defaults.
- See `docs/AGENT-API.md` for the full route and policy reference, and `install-manifest.json` for the Windows 1.13.0.3 Level 1 manifest.

### Architecture

```mermaid
flowchart LR
  Agent["Public agent or delegated MCP agent"] --> Disc["Discovery: /robots.txt, /llms.txt, /api/v1/public/openapi.json"]
  Disc --> Public["Public routes: /, /health, /townlight_comms, public helper POST routes"]
  Agent --> MCP["POST /api/v1/agent/mcp (scoped Bearer token, default off)"]
  Operator["Human operator (staff key)"] --> Controls["Agent Access API: policy, tokens, audit"]
  Controls --> Sidecar["Agent Access sidecar (policy, tokens, audit log)"]
  Sidecar --> Policy["Public-agent OFF switch and shared rate limit"]
  Policy --> Public
  Sidecar --> MCP
```
