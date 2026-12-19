# Carfolio

Interview MVP for a **multi-source vehicle history** platform.

Carfolio is an independent design

## Tech stack

| Layer | Technology |
|-------|------------|
| Language | Python 3.12+ |
| Framework | Django 5 (ORM, auth, admin, templates) |
| Database | SQLite (local demo) |
| Front end | Django templates + plain CSS |
| Domain logic | Plain Python services (adapters, normalizer, planner, builder) |
| Tests | pytest + pytest-django |

**Not used (on purpose):** React, DRF, Celery/Redis, real payment or provider APIs.

Full breakdown and interview phrasing: [docs/tech-stack.md](docs/tech-stack.md).


## What this repo implements

- VIN search with guest preview
- Auth (register / login) and mock checkout
- **Basic** and **Premium** report tiers (feature entitlements)
- Two **mock** providers (`MockNTSA`, `MockQISJ`) behind a shared adapter interface
- Canonical `Vehicle` model + `VehicleSourceRecord` provenance (not per-provider tables)
- Report planner that **reuses** cached source data instead of re-purchasing
- Provider transaction ledger (cost vs customer price → contribution)
- Staff economics page + Django Admin


## Quick start

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

Open http://127.0.0.1:8000/

### Demo accounts

| User  | Password   | Role        |
|-------|------------|-------------|
| demo  | demo1234   | Customer    |
| admin | admin1234  | Staff/Admin |

### Five-minute interview walkthrough

1. On the home page, search VIN `JTDBR32E520019999` (mileage conflict demo).
2. Guest sees identity preview only → **Log in** as `demo` / `demo1234`.
3. Order **Basic** ($10) → report shows identity, registration, mileage, theft; ledger shows NTSA purchase (~$5).
4. Order **Premium** ($25) for the **same VIN** → auction/inspection appear; NTSA data is **reused** (cost $0); QISJ is purchased once.
5. Premium report shows a **mileage discrepancy** (NTSA 145,000 vs QISJ 132,000).
6. As `admin` / `admin1234`, open **Economics** or `/admin/` to see revenue, provider cost, and contribution.

Other sample VINs are listed on the home page.

## Design decisions

| Decision | Why |
|----------|-----|
| Canonical vehicle + source records | Providers differ; Carfolio owns the unified model and lineage |
| Features → tiers → price | Change products without rewriting adapters |
| Separate provider cost from report price | Protect margin; show commercial control |
| Mock adapters | Interview scope; interface is real, network is not |
| Sync planner | Clear demo path; queue workers documented as next step |

Deeper reading: [docs/README.md](docs/README.md).

## Tests

```bash
pytest
```

High-signal coverage: planner reuse, Basic vs Premium entitlements, mileage conflict, ledger contribution.

## Project layout

```
apps/
  accounts/     # register / login
  providers/    # providers, adapters, normalizer, transactions
  vehicles/     # canonical vehicle + source
  reports/      # plans, orders, planner, builder, views
templates/      # Django templates
docs/           # architecture & domain docs
tests/          # pytest
```

## License

Interview portfolio project — use freely for demonstration.
