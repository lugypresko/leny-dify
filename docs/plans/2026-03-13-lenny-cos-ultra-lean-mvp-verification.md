# Lenny COS Ultra-Lean MVP Verification

## Commands

```powershell
python -m pytest tests/test_app_smoke.py tests/test_ingest_contract.py -v
python -m pytest tests/test_intents.py tests/test_decisions.py tests/test_ingest_runtime.py tests/test_ingest_contract.py -v
python -m pytest tests/test_db_models.py tests/test_facts.py tests/test_open_loops.py tests/test_thoughts.py tests/test_metadata.py -v
python -m pytest -q
```

## Result

- status: PASS
- total tests on final run: `19`

## Notes

- `pytest` emitted a Windows cache warning when trying to create `.pytest_cache`
- the warning did not affect test execution or test results
- online Alembic migrations are intentionally not configured in this MVP
