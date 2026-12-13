# Forward Deployed Engineer (FDE) Weekly Practice

Weekly hands-on exercises for learning to build and ship small backend services with Python and FastAPI.

## Contents

| Week | Folder | What's in it |
|---|---|---|
| 1 | [week1-homework](week1-homework/) | Two FastAPI apps that store data in CSV files: a Course Enrollment API and an Inventory API. |
| 2 | [week2-homework/Day3_Homework](week2-homework/Day3_Homework/) | An Invoice API with approval routing, split into four files by job. |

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
    └── Day3_Homework/
        └── invoice_api/
```
