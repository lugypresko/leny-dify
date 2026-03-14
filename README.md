# Lenny COS MVP

Ultra-lean MVP for a personal Chief of Staff runtime built with `FastAPI`.

Current scope:

- `GET /health`
- `POST /ingest-message`
- `POST /daily-digest`
- `POST /telegram/webhook`
- lean intents: `memory_write`, `memory_query`, `open_loop_create`, `open_loop_query`, `general_chat`
- lean decisions: `STORE`, `CLARIFY`, `EXECUTE`, `RESPOND`
- lean data model: `facts`, `open_loops`, `thoughts`, `interactions`
- real SQLAlchemy-backed DB access
- Telegram metadata-aware ingest contract with FastAPI-owned dedupe

Implementation details and roadmap live under `docs/plans/`.

## Run

```powershell
python -m uvicorn app.main:app --reload
```

## Test

```powershell
python -m pytest -q
```

## CLI Smoke Test

Use the thin local client to exercise `/ingest-message` without Dify or Telegram:

```powershell
python scripts/lenny_cli.py "I enjoy biking"
python scripts/lenny_cli.py --interactive
```

The CLI reads `API_BASE_URL` from the environment, defaulting to `http://127.0.0.1:8000`.

## Deferred

- `entities`
- `execution_logs`
- repository layer
- full context assembler
- advanced digest logic

## Dify

Exact Dify UI setup and sample payloads are documented in [docs/dify-integration.md](./docs/dify-integration.md).

## Vercel

Vercel should use [app/server.py](./app/server.py) as the FastAPI entrypoint.

## Telegram

Telegram integration status is documented in [docs/telegram-integration.md](./docs/telegram-integration.md).

Do not claim Telegram via Dify is connected until the real checklist in [docs/plans/2026-03-13-dify-telegram-trigger-e2e-checklist.md](./docs/plans/2026-03-13-dify-telegram-trigger-e2e-checklist.md) is completed.
