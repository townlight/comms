# Townlight Communications 0.2.1

Townlight Communications, in the Townlight for Windows public beta, helps city staff draft, approve, schedule, correct and archive public communications with the source trail attached. [A Fork Commons project](https://forkcommons.org/townlight.html#shipping-now).

Townlight Communications 0.2.1 first shipped with [Townlight for Windows 1.11.0.1](https://github.com/townlight/townlight/releases/tag/townlight-windows-v1.11.0.1) and is included in [Townlight for Windows 1.13.0.3](https://github.com/townlight/townlight/releases/tag/townlight-windows-v1.13.0.3). It adds exact approved source snapshots for Library and Elections. The distribution is `townlight-comms`, the import is `townlight_comms`. On unreleased `main`, the dependency is Townlight Core 1.3.0.dev6 (`townlight-core==1.3.0.dev6`). Windows 1.13.0.3 ships Townlight Core 1.3.0.dev4. Follow the [Townlight staff integration guide](https://github.com/townlight/townlight/blob/main/docs/windows-utilities-library-elections.md) for module handoffs, backup, and recovery.

This module is released as part of the Townlight Windows suite. For the current release, see [Townlight for Windows 1.13.0.3](https://github.com/townlight/townlight/releases/tag/townlight-windows-v1.13.0.3).

The canonical application is the Communications workspace in the Townlight Windows staff shell, using existing administrator, city-staff and clerk roles, plus a separate Records permission for archive access. 

## Workflow

Library publication requires an approved Library source and the existing Communications editorial review. It also requires separate Communications approval of the exact revision. The Elections approval binds the title, the body, the official HTTPS citation and the source version. Any change requires new source and Communications approvals. Corrections keep the existing public URL and preserve prior Records archives.

- Draft and save content from selected Meetings, Code, Notice, 311 or Parks sources, plus approved Library and Elections sources.
- Run an Access check, review and approve one exact revision, then schedule website and email publication. Refresh a revised source reference and approve the new Communications revision. The existing public article remains available until the approved correction publishes.
- Archive the published revision to Records BEFORE editing, correcting, or withdrawing it; Records access requires the separate Records permission.
- Correct or withdraw published content without reviving stale revisions.
- Capture approved Library/Elections source snapshots through the fixed protected `/desktop/v1/{module}/items/{id}/source` provenance endpoint; this endpoint is specific to Library/Elections source provenance, not all sources or attachments. The public article uses the existing actual Communications URL; there is no new Library/Elections public page. Private notes never enter captured source content, and private source content cannot be published. The separate Records permission is unchanged.

Publication is transactional: approved revision snapshots, website and email tasks, and status are durable in PostgreSQL. A host service claims due work with leases, so the native app need not stay open. The website path uses the existing authenticated portal receiver.

Website publication uses the host-configured portal credential and origin. Normal operation uses an unattended host service, not an operator's open window. Email uses city settings shared with 311 SMTP. Subscribers must confirm email and can manage preferences or unsubscribe. Queued means pending, not SMTP accepted. Only sent means SMTP accepted the message, not human receipt; failed and uncertain sends are shown separately, and uncertain sends are never retried automatically.

The Records archive stores actual published bytes and receipts and returns a real identifier. It requires the separate Records role permission.

## Windows 1.13.0.3 current release

Townlight for Windows 1.13.0.3 is the current signed public beta. See the [release notes](https://github.com/townlight/townlight/releases/tag/townlight-windows-v1.13.0.3) and [acceptance record](https://github.com/townlight/townlight/releases/download/townlight-windows-v1.13.0.3/ACCEPTANCE-Windows-1.13.0.3.md).

Townlight for Windows 1.13.0.3 is a feature update. It adds the Request pile and draft answers to Townlight Records on Windows: a clerk can bring in public records requests from email files, lists, or a read-only mailbox, count due dates under the Colorado and Massachusetts records laws, and draft, approve, and send answers one request at a time. It adds released-before copies, a requester's private page for requests sent from the town website, and optional local-AI help to find repeat requests (off until an administrator turns it on). Townlight Safety 0.1.1 is included as an unpublished `inspections-preview` candidate: it stores approved public information, training records, and aggregate statistics, excludes criminal-justice information, and is not police records. The city website gets fixes for Parks, 311, email preferences, meeting captions, and public records requests. Security fixes stop the Resident/Public walk-up screen from showing other people's records requests and clear staff data when switching to Resident/Public. Townlight Core is 1.3.0.dev4, Townlight Records 1.8.3, Townlight Meetings 1.0.9, and Townlight Code 1.0.11. No module version changed from 1.13.0.2.

Townlight for Windows 1.13.0.3 was tested on the exact signed installer: a fresh installation and an upgrade from 1.13.0.2 passed in strict mode, and uninstall kept every city data file unchanged. These tests use synthetic data and a test portal, not real city data.

Communications 0.2.0 remains documented in [Townlight for Windows 1.10.0.1](https://github.com/townlight/townlight/releases/tag/townlight-windows-v1.10.0.1). Its [release acceptance record](https://github.com/townlight/townlight/releases/download/townlight-windows-v1.10.0.1/ACCEPTANCE-Windows-1.10.0.1.md) covers the 311, Communications, and Parks workflows, including a scheduled portal post, controlled SMTP delivery and Records retrieval after the desktop closed.

## Agent-Ready Standard v1.0

Townlight Communications implements the [ForkCommons Agent-Ready Standard v1.0](https://github.com/forkcommons/.github/blob/main/docs/AGENT-READY-STANDARD.md).

- **Signed Windows release `townlight-windows-v1.13.0.3`:** Level 1. `install-manifest.json` describes the signed MSI, checksums, silent install, headless bootstrap, and `/health` probe; the MSI ships Townlight Communications 0.2.1 with Townlight Core 1.3.0.dev4.
- **Unreleased `main` (Townlight Core 1.3.0.dev6):** Level 3. Adds `/robots.txt`, `/llms.txt`, `/api/v1/public/openapi.json`, operator-managed public-agent policy and per-client rate limit, scoped delegated Bearer tokens, `POST /api/v1/agent/mcp` (tool `comms_health`), and a bounded persisted audit log.
- **Public routes:** `GET /health` (exempt), `GET /`, `GET /townlight_comms`, and public compute POST routes `POST /api/v1/townlight_comms/ordinance-summary`, `/newsletter`, `/faq`, `/audience-variant`.
- **Operator controls (API-only on unreleased `main`; dedicated UI/CLI pending):** `/api/v1/agent/policy`, `/api/v1/agent/tokens`, `DELETE /api/v1/agent/tokens/{id}`, `/api/v1/agent/audit`, secured by the staff-key contract (`X-Townlight-Comms-Staff-Key` matching `TOWNLIGHT_COMMS_STAFF_API_KEY` plus `X-Townlight-Comms-Role: staff`).
- **Human-only gates:** delegated agent Bearer tokens are blocked on the persisted source review and meeting summary draft routes (`POST/GET /api/v1/townlight_comms/source-review`, `POST/GET /api/v1/townlight_comms/meeting-summary`), Agent Access controls, and API docs (`/openapi.json`, `/docs`, `/redoc`, `/favicon.ico`, `/docs/oauth2-redirect`). The two draft POST routes persist when `TOWNLIGHT_COMMS_DRAFT_DB_URL` is configured; when it is configured, all four draft routes require the `X-Townlight-Comms-Staff-Key` staff key matching `TOWNLIGHT_COMMS_STAFF_API_KEY` plus `X-Townlight-Comms-Role: staff`.
- Turning public agent access off returns `403 public_agents_disabled` on the shared public routes (`/`, `/townlight_comms`, and the public compute POST routes) and discovery (`/llms.txt`, `/api/v1/public/openapi.json`) for human visitors until it is turned back on; `/health`, `/robots.txt`, and the persisted draft routes keep working.
- See [docs/AGENT-API.md](docs/AGENT-API.md), [docs/llms.txt](docs/llms.txt), and [install-manifest.json](install-manifest.json).

License: code Apache-2.0; documentation CC BY 4.0.
