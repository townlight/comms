<a id="civiccomms-agent-board"></a>

# Townlight Communications Agent Board

## Current contract

- Townlight Communications `0.2.0` is a development candidate. Scope is defined by `COMMUNICATIONS-DESIGN.md`; this file replaces superseded `0.1.1` prototype mandates.
- Windows only. Hold software tag and software publication until explicitly authorized.
- Canonical verification is the Windows suite runtime plus the named affected checks. Do not add extra gates.
- The standalone `main.py` is a prototype, not the production workflow server.

## Publication authority

- Unattended publication is authorized ONLY for the exact staff-approved revision, through the host, to website and email.
- Do not add social, advertising/campaign, legal-advice, or translation-certification capabilities.
- No silent fallback: missing, private, stale, mismatched, or unapproved content must remain blocked and visibly reported.
- Reuse existing administrator, city-staff, and clerk roles and native authentication.

## Source and history boundaries

- Preserve the private/public source boundary. Source eligibility is verified at runtime against the actual module; user-supplied eligibility flags cannot authorize publication.
- Revisions are immutable with SHA256 provenance. Editing clears approval and correction preserves prior revisions.
- Records archive must contain the exact published revision, source references, attachments, and receipts, and return a real identifier before any correction.
- Use explicit migrations and preserve existing affected headless checks.
- Preserve ordered correction and withdrawal sequences; stale content must not be resurrected.

## Architecture and workflow

- Preserve dependency direction: Townlight Core never depends on Townlight Communications.
- This project sets no fixed model for any job. The lead session decides how to do the work. If Scott names a model, use that model.
- Keep documentation, tests, and version surfaces synchronized with approved scope.
- Agent-Ready Standard v1.0 changes must keep `install-manifest.json`, `docs/AGENT-API.md`, `docs/llms.txt`, live `/llms.txt`, and `tests/test_agent_ready.py` in sync, and must pass the `agent-manifest` CI job.
- Code is Apache-2.0; documentation is CC BY 4.0.

## CHECK TESTS TWICE RULE (Scott, Dec 10 2026) - every project, every agent, every time

Check every test twice before you run it, dispatch it, or build on it. Every time. No exceptions.
- Check 1: re-read the test against the code it tests. At each step: what process is running, what state exists, what happened just before (stops, restarts, in-memory vs saved state, timing, machine load).
- Check 2: confirm it another way before spending CI time, a long run, or money: a local run, a fixture test, or a written step-by-step trace.
- Only then run it. In your report, say what each check covered.
- Why: bad tests cost Scott time, usage, effort and money (Dec 10 2026: two rounds of hour-long CI exit runs failed only because of test mistakes a careful trace would have caught).
- Put this rule in every brief, handoff and prompt that you give to another agent.
