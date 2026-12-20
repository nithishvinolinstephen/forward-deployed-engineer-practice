# Answers

## The three questions

1. **Why does `main.py` not call `open()` directly?**
   main.py only handles HTTP requests and responds. Reading and writing the file is the repository.py work, so the storage detail lives in one place.

2. If the JSON file became a PostgreSQL database, which file would change? Which would not?
   Only repository.py would change, because load_invoices() and save_invoices() would talk to the database instead of the file.
   
3. Where did the missing-vendor rule go, in `models.py` or `service.py`? Why?
   In service.py, inside determine_approval, which returns INVALID

## Test results

| # | Checklist item | Result |
|---|---|---|
| 1 | `GET /invoices` gives all 10 rows, approvals match the table | PASS |
| 2 | `GET /invoices/3` gives MANAGER_REVIEW | PASS |
| 3 | `GET /invoices/999` gives 404 | PASS |
| 4 | `POST` id 11 (Test Co, 30000) gives the new invoice, and `GET /invoices/11` shows MANAGER_REVIEW | PASS |
| 5 | `POST` with amount `"abc"` gives 422 and a clear message | PASS: "Input should be a valid number, unable to parse string as a number" |
| 6 | `POST` with amount `-5` gives 422 ("greater than 0") | PASS: "Input should be greater than 0" |
| 7 | `DELETE /invoices/11` gives 200, then `GET /invoices/11` gives 404 | PASS |
| 8 | `DELETE /invoices/999` gives 404 | PASS |
| 9 | After a server restart, POST and DELETE changes are still in the file | PASS (restarted after the POST and again after the DELETE) |

**Overall: 9 of 9 pass.**
