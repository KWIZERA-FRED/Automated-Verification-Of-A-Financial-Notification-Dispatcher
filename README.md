# Automated Verification of a Financial Notification Dispatcher

## What This Project Does

This project verifies a financial SMS notification system (`NotificationEngine`) using automated testing and continuous integration. The engine validates phone numbers, prevents duplicate sends, retries a failed SMS gateway, and falls back to a backup gateway if needed.

## What I Did

### 1. Unit Testing (`tests/test_unit.py`)
Tested the core logic in isolation using `unittest.mock`, with no real database or network calls. Covers:
- Valid and invalid phone number formats
- Idempotency (won't resend an already-sent message)
- Retry logic on the primary gateway
- Failover to the backup gateway
- Complete failure handling when both gateways fail

### 2. Integration Testing (`tests/test_integration.py`)
Tested the engine against a real in-memory SQLite database to confirm it works end-to-end, not just against mocks. Also includes a "Mock Lie" demonstration: a broken repository (writing to the wrong table) passes when tested with mocks, but fails when tested against a real database — showing why integration tests matter.

### 3. Continuous Integration (`.github/workflows/ci.yml`)
Set up a GitHub Actions pipeline that automatically runs on every push and pull request to `main`:
- Runs on Python 3.10 and 3.11
- Runs unit tests first (fail fast)
- Runs integration tests second
- Enforces a minimum of 90% test coverage using `pytest-cov`

## Project Structure

```
├── notification_engine.py        # Core application logic
├── requirements.txt               # Test dependencies (pytest, pytest-cov)
├── pytest.ini                     # Pytest configuration
├── tests/
│   ├── test_unit.py                # Unit tests (mocked)
│   └── test_integration.py         # Integration tests (real SQLite)
└── .github/workflows/
    └── ci.yml                       # CI pipeline configuration
```

## Test Results

| Suite | Tests | Status |
|---|---|---|
| Unit Tests | 7 | All passing |
| Integration Tests | 3 | All passing |
| **Total** | **10** | **All passing** |

Coverage: **91.67%** (exceeds the required 90% threshold)

## How to Run Locally

Install dependencies:
```
pip install -r requirements.txt
```

Run all tests:
```
pytest tests/ -v
```

Run tests with coverage enforcement:
```
pytest tests/ --cov=notification_engine --cov-report=term-missing --cov-fail-under=90
```

## Notes

- `pytest.ini` sets `pythonpath = .` so `notification_engine.py` is importable from inside the `tests/` folder.
- Unit tests run entirely in memory and complete in under 1 second, with zero real database or network calls.
- Integration tests use a real in-memory SQLite database created fresh for each test via a pytest fixture.
- The CI pipeline mirrors the local test commands exactly, so a green run locally means CI will pass too.
