# Dify Telegram Trigger Verification

## Commands

```powershell
python -m pytest tests/test_ingest_contract.py tests/test_ingest_errors.py tests/test_ingest_runtime.py -v
python -m pytest -q
```

## Result

- status: PASS
- ingest contract and dedupe validation: PASS
- final full suite: PASS

## Notes

- FastAPI now requires Telegram external ids on `/ingest-message` for `channel=telegram`
- dedupe remains in FastAPI
- real Dify-triggered Telegram E2E is still pending and must be documented in `2026-03-13-dify-telegram-trigger-e2e-checklist.md`
