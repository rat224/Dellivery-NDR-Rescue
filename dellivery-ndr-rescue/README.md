# Dellivery NDR Rescue

Starter implementation for the Dellivery FDE build assessment.

## Included
- FastAPI service with health and shipment endpoints
- Async TMS client with process-local rate limiting, retry/backoff, pagination and deterministic idempotency keys
- Pilot ZIP inspection utility
- TMS smoke-test script
- Initial discovery note

## Not yet implemented
This is a foundation, not a finished assessment submission. PostgreSQL persistence and durable idempotency journal, Gemini conversation agent, customer chat UI, operations console, evaluation endpoints, PII masking, reminder scheduling, human takeover, and full tests/deployment still need implementation.

## Setup (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```
Edit `.env` and set `TMS_API_KEY`.

Download the pilot ZIP and save it as `data/dellivery_pack_v1.1.zip`, then inspect:
```powershell
python backend/inspect_dataset.py
```

Run the TMS smoke test:
```powershell
$env:PYTHONPATH = "backend"
python backend/test_tms.py
```

Run the API:
```powershell
uvicorn app.main:app --app-dir backend --reload
```

Open http://127.0.0.1:8000/docs

## Security
Never commit `.env`, API keys, or customer data. The current rate limiter is process-local and is not sufficient for multiple application workers. Deterministic idempotency keys alone do not replace a durable database-backed operation journal.
