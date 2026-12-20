# Forward Deployed Engineer (FDE) Weekly Practice

Weekly hands-on exercises for learning to build and ship small backend services with Python and FastAPI.

## Contents

| Week | Folder | What's in it |
|---|---|---|
| 1 | [week1-homework](week1-homework/) | Two FastAPI apps that store data in CSV files: a Course Enrollment API and an Inventory API. |
| 2 | [week2-homework/Day3_Homework](week2-homework/Day3_Homework/) | An Invoice API with approval routing, split into four files by job. |
| 2 | [week2-homework/expense_api](week2-homework/expense_api/) | Week 2 homework: an Expense Claims API that loads a CSV, validates it and serves it from PostgreSQL. Brief: [Week2_Homework.txt](week2-homework/Week2_Homework.txt). |

## Week 1: FastAPI + CSV

- **Activity 1:** Course Enrollment API.
- **Activity 2:** Inventory API.
- No database and no pandas. Each activity keeps its own CSV file.

See the [Week 1 README](week1-homework/README.md) for setup and endpoints.

## Week 2, Day 3: Invoice API

A FastAPI service that keeps invoices in a JSON file and says which approval each one needs.

| File | Role | Job |
|---|---|---|
| `main.py` | The waiter | HTTP routes only. Never opens a file. |
| `service.py` | The chef | Business rules, such as which approval an invoice needs. |
| `repository.py` | The storekeeper | Reads and writes `data/invoices.json`. Applies no rules. |
| `models.py` | The order form | The `Invoice` model that validates incoming data. |

Approval rules, checked in this order:

1. No vendor: `INVALID`
2. Amount greater than 100000: `FINANCE_REVIEW`
3. Amount 25000 or more: `MANAGER_REVIEW`
4. Anything else: `STANDARD`

Endpoints: `GET /invoices`, `GET /invoices/{id}`, `POST /invoices`, `DELETE /invoices/{id}`.

The answers to the design questions and the test results are in [ANSWERS.md](week2-homework/Day3_Homework/invoice_api/ANSWERS.md).

## Week 2 homework: Expense Claims API

A PostgreSQL-backed FastAPI service for company expense claims. The brief is in [Week2_Homework.txt](week2-homework/Week2_Homework.txt).

Data flow: `expenses.csv` -> `load_csv.py` -> `expenses.json` -> `seed_db.py` -> PostgreSQL -> API.

| File | Role | Job |
|---|---|---|
| `load_csv.py` | Loader | Reads the CSV, skips bad rows (non-numeric, amount of 0 or less, duplicate ids) and writes `data/expenses.json`. |
| `models.py` | The order form | The `Expense` model that validates incoming data. |
| `service.py` | The chef | Works out the approval for each expense. |
| `database.py` | The connection | Opens a PostgreSQL connection from `DATABASE_URL` in `.env`. |
| `seed_db.py` | The seeder | Clears the `expenses` table and loads the JSON into it. |
| `repository.py` | The storekeeper | The only file that talks to PostgreSQL. Parameterized SQL. |
| `main.py` | The waiter | HTTP routes only. |

Approval rules, checked in this order:

1. No employee: `INVALID`
2. Amount greater than 50000: `FINANCE_REVIEW`
3. Amount 10000 or more: `MANAGER_REVIEW`
4. Category `EQUIPMENT` and amount 5000 or more: `MANAGER_REVIEW`
5. Anything else: `AUTO_APPROVE`

Endpoints: `GET /expenses`, `GET /expenses/{id}`, `POST /expenses`, `DELETE /expenses/{id}`.

Setup, from `week2-homework/expense_api`:

```
pip install fastapi uvicorn pydantic psycopg python-dotenv
cp .env.example .env          # then put your real password in DATABASE_URL
psql -d expensedb -f data/schema.sql
python load_csv.py
python seed_db.py
uvicorn main:app --reload
```

The answers to the written questions are in [ANSWERS.md](week2-homework/expense_api/ANSWERS.md). Table definition: [schema.sql](week2-homework/expense_api/data/schema.sql). An optional shortcut for seeding is [seed.sql](week2-homework/expense_api/data/seed.sql).

## Running a project

Each project runs from its own folder. For example, for the Invoice API:

```
cd week2-homework/Day3_Homework/invoice_api
pip install fastapi uvicorn
uvicorn main:app --reload
```

Then open http://127.0.0.1:8000/docs to try the endpoints.

## Repository layout

```
.
├── README.md
├── week1-homework/
│   ├── activity_1/
│   ├── activity_2/
│   └── README.md
└── week2-homework/
    ├── Week2_Homework.txt
    ├── Day3_Homework/
    │   └── invoice_api/
    └── expense_api/
        └── data/
```
