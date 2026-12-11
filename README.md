# TestLeaf FDE — Week 1 Homework: FastAPI + CSV

Two FastAPI applications that store data in CSV files (no database, no pandas).
Each activity runs from its own directory and keeps its own CSV file.

## Project structure

```
.
├── requirements.txt
├── README.md
├── activity_1/
│   ├── main.py            # Course Enrollment API
│   └── enrollments.csv    # enrollment_id,student_name,email,course,fee_paid,status
└── activity_2/
    ├── main.py            # Inventory API
    └── inventory.csv      # product_id,product_name,category,unit_price,quantity,reorder_level
```

## Setup

```bash
pip install -r requirements.txt
```

## How to run

Each activity runs on its own port — run them one at a time, or in two terminals.

```bash
# Activity 1 — Course Enrollment (port 8000)
cd activity_1
uvicorn main:app --reload
# Docs: http://127.0.0.1:8000/docs

# Activity 2 — Inventory (port 8000)
cd activity_2
uvicorn main:app --reload
# Docs: http://127.0.0.1:8000/docs
```

## Activity 1 — Course Enrollment

Course fees: Python ₹12,000 · Playwright ₹15,000 · FastAPI ₹10,000.
Statuses: `Active`, `Completed`, `Cancelled`.

| Method | Endpoint | Notes |
|---|---|---|
| GET | `/enrollments` | Filters: `?course=`, `?status=`, `?search=` (name or email). Filters combine with AND logic. |
| GET | `/enrollments/{id}` | 404 if not found |
| POST | `/enrollments` | Server-assigned id, 201. New enrollments always start `Active`. 409 on duplicate email (case-insensitive). |
| PUT | `/enrollments/{id}` | Full replacement, all fields required |
| PATCH | `/enrollments/{id}` | Partial update — merged with the stored row, then re-validated |
| DELETE | `/enrollments/{id}` | 204, row removed permanently |

Business rules enforced:

- `student_name` must not be empty; `email` must be valid and unique (case-insensitive).
- `course` must be one of Python / Playwright / FastAPI.
- `fee_paid` must be a non-negative integer, no greater than the course fee.
- `Completed` only when the full course fee is paid.
- A `Cancelled` enrollment cannot return to `Active` or `Completed`.
- PATCH that changes the course re-validates `fee_paid` against the **new** course fee.

## Activity 2 — Inventory

| Method | Endpoint | Notes |
|---|---|---|
| GET | `/products` | Filters: `?category=`, `?low_stock=true/false` |
| GET | `/products/{id}` | 404 if not found |
| POST | `/products` | Server-assigned id, 201. 409 on duplicate product name (case-insensitive). |
| PUT | `/products/{id}` | Full replacement |
| PATCH | `/products/{id}` | Partial update — merged with the stored row, then re-validated |
| DELETE | `/products/{id}` | 204, only when `quantity` is 0 — otherwise 409 |
| POST | `/products/{id}/sell` | Body `{"quantity": n}` — requires positive quantity and sufficient stock, otherwise 409 and the CSV is unchanged |
| POST | `/products/{id}/restock` | Body `{"quantity": n}` — adds to quantity, does not replace it |

Every response includes a computed `low_stock` flag (`quantity <= reorder_level`).

Business rules enforced:

- `product_name` and `category` must not be empty; `product_name` unique (case-insensitive).
- `unit_price` must be greater than zero, with at most two decimal places.
- `quantity` and `reorder_level` must be non-negative integers.
- A sale fails with 409 when the quantity is not positive or stock is insufficient — and the CSV is left untouched.
- Restock adds to the existing quantity.

## How persistence works (both activities)

- Python's built-in `csv` module (`DictReader` / `DictWriter`) — no database, no pandas.
- The CSV is created with its header (and sample rows) on startup if it is missing.
- The CSV is saved after every successful POST / PUT / PATCH / DELETE (and sell / restock).
- Writes go through a temp file followed by an atomic replace, so a crash mid-write cannot corrupt the file.
- The header is always written, even when all rows have been deleted.
- IDs are server-assigned from a counter that only moves up, so a deleted ID is never reused.
- Nothing is saved when validation fails.

## Test scenarios demonstrated (screenshots)

Activity 1:

1. Duplicate email on POST → 409
2. `fee_paid` above the course fee → 422
3. `Completed` without the full fee → 422
4. PATCH changing the course with a fee above the new course fee → 422
5. DELETE → 204, then GET the same id → 404

Activity 2:

1. Duplicate product name → 409
2. Sell more than the stock on hand → 409, CSV unchanged
3. Sell with quantity 0 → 422
4. Restock adds to quantity (does not replace it)
5. DELETE with stock remaining → 409; DELETE at quantity 0 → 204

## Known limitation of CSV storage (and the production fix)

A CSV file has no transactions and no protection against concurrent writes: if two
requests write at the same moment, one update can be lost, and a multi-row change
cannot be rolled back as a unit. In production this would be replaced with a real
database (e.g. PostgreSQL) with transactions and row-level locking, keeping the
same validation rules in the API layer.
