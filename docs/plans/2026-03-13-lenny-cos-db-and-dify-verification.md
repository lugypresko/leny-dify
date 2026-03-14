# Lenny COS DB And Dify Verification

## Commands

```powershell
python -m pytest tests/test_settings.py tests/test_metadata.py tests/test_db_models.py tests/test_alembic_metadata.py tests/test_db_access.py tests/test_intents.py tests/test_facts.py tests/test_ingest_runtime.py tests/test_ingest_errors.py tests/test_daily_digest.py -v
python -m pytest -q
```

## Result

- status: PASS
- total tests on final run: `30`

## Notes

- `pytest` emitted a Windows cache warning while trying to create `.pytest_cache`
- the warning did not affect test execution or results
- Alembic online execution is still intentionally minimal; the MVP uses application metadata and a matching initial migration
