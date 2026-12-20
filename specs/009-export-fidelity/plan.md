# Implementation Plan: Export Fidelity

**Branch**: `009-export-fidelity` | **Date**: 2026-12-20 | **Spec**: [spec.md](spec.md)  
**Input**: [Export Fidelity](spec.md), [audit](../../docs/EXPORT_FIDELITY_AUDIT.md)

## Summary

Preserve source exports and revisions, reconcile existing data through reviewed
plans, and project the selected conversation path with typed content. Index
assets and supported auxiliary records while keeping original bytes available.
Deliver source preservation and a read-only inventory first.

## Technical Context

**Language/Version**: Python 3.11+, TypeScript and React  
**Primary Dependencies**: Existing Click, FastAPI, Pydantic and Next.js stack  
**Storage**: SQLite for structured records and provenance, filesystem for source members and media  
**Testing**: pytest, TypeScript, component tests and browser tests with synthetic exports  
**Target Platform**: macOS host and Docker Linux server  
**Project Type**: Shared CLI library, HTTP API and web viewer  
**Performance Goals**: Stream member bytes; report progress during large imports. Avoid loading all binary members into memory.  
**Constraints**: Preserve unknown fields, distinguish public IDs from SQLite IDs, retain history and local user state. No automatic remote fetch or execution of exported content.  
**Scale/Scope**: December audit covered 2,990 conversations and 111,094 message nodes in a 1.3 GB ZIP. Use these as a local validation scale, never as committed fixtures.

## Constitution Check

- [x] Shared parsing, storage and reconciliation belong in `chatgpt_archive/`.
- [x] API and web contracts change together with the transcript formatter.
- [x] Each behaviour has a failing test before implementation.
- [x] Extend existing import and reconciliation code; keep media on disk.
- [x] Validate CLI, API, type checking and browser behaviour. Use Docker Compose for cross-service changes.
- [x] No constitutional exception is needed.

Browser validation uses the built-in VS Code browser as required by principle V.
Run TypeScript checks before any web build.

## Project Structure

### Documentation

```text
specs/009-export-fidelity/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   └── fidelity.openapi.yaml
├── quickstart.md
├── tasks.md
└── checklists/requirements.md
```

### Source code

```text
chatgpt_archive/
├── importer.py          # Discover and parse exports through the shared pipeline
├── db.py                # Versioned migrations and queries
├── models.py            # Source and projection types
├── reconciliation.py    # Compare revisions and apply reviewed plans
├── media.py             # Filesystem storage and source name associations
├── recovery.py          # Verified media inventory and recovery
└── cli.py               # Inventory, plan and apply commands
api/
├── models/responses.py
├── services/archive_service.py
├── services/formatting_service.py
├── services/media_service.py
└── routers/             # Thin routes for inventory and read views
web/src/
├── types/index.ts
├── services/api.ts
└── components/conversations/  # Selected path, typed parts and branch inspection
tests/
├── unit/                # Source preservation, graph and reconciliation
└── api/                 # Response contracts and read views
web/__tests__/           # Component and browser fixtures
```

**Structure Decision**: Extend the shared import and reconciliation pipeline.
Add focused modules only where existing files would mix distinct responsibilities.
Reuse the media store and existing client. Keep source revisions separate from
editable local conversation settings.

## Delivery phases

1. Preserve source members and revisions, with streaming hashes and a manifest.
   Checkpoint imports by source identity and commit completed units atomically.
   Resume after verifying the source identity and completed units.
2. Compare existing rows and revisions, produce a dry run and apply reviewed
   changes with backup, receipt and resume support.
3. Project the selected path and expose typed content through the API and viewer.
4. Link original file names and citations, and show explicit missing states.
5. Index auxiliary corpora and add read views for supported records.

The first usable increment covers phases 2 and 3, delivering preservation and
a read-only comparison on a disposable database. No live backfill is part of implementation validation.

Ordinary imports may append new message IDs and update the conversation
projection for a newer revision after preserving the source. Changes to existing
message fields require reviewed reconciliation. Store unsafe member bytes under
generated identities in quarantine and retain original names as metadata.
Only allowlisted fields from supported auxiliary corpora enter ordinary views.

## Validation

Use synthetic fixtures for duplicate keys, cycles, missing nodes, unknown
fields, conflicting revisions, unsafe paths and interruption. Run focused pytest
checks first, then the affected suites. Run `cd web && npx tsc --noEmit` before
web builds. Exercise a disposable API and the built-in VS Code browser with selected paths, branches,
citations and missing assets. Validate the relevant Compose configuration and
server reload path. Check import memory and progress with a generated large
fixture. Keep private exports local.

## Complexity Tracking

No exceptions. Auxiliary corpora share the member inventory and provenance
mechanism. Dedicated read views are limited to formats with known schemas.
