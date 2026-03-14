# CLI Smoke Client Verification

Date: 2026-03-13

## Focused

Command:

```powershell
python -m pytest -q tests\test_ingest_contract.py tests\test_ingest_runtime.py tests\test_cli_smoke.py
```

Result:

- `13 passed`
- `1 warning` from `pytest` cache creation on Windows

## Full Suite

Command:

```powershell
python -m pytest -q
```

Result:

- `48 passed`
- `1 warning` from `pytest` cache creation on Windows
