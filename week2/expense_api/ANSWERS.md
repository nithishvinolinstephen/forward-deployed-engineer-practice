## 1. Row 7 has no employee. Pydantic accepts it and the chef marks it INVALID. Why is that split between the form and the chef?

Whether a claim is acceptable is a business decision, so it belongs in `service.py` (the chef). That way the claim is still saved and visible as `INVALID`.

## 2. If the company moved from PostgreSQL to another database next month, which files would change and which would stay the same?

repository.py , because it is the only file that talks to the database.

## 3. Why do we write `WHERE id = %s` with a tuple, instead of putting the id inside the SQL string with an f-string?

`%s` with a tuple sends the SQL and the value separately, so the value can never be run as SQL. An f-string pastes user input into the query text, which allows SQL injection.