"""Activity 1 — Course Enrollment API (FastAPI + CSV storage).

Run from this directory:
    pip install -r ../requirements.txt
    uvicorn main:app --reload
Docs: http://127.0.0.1:8000/docs
"""

import csv
import os
import re
import tempfile

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ValidationError, field_validator, model_validator

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE_DIR, "enrollments.csv")
FIELDNAMES = ["enrollment_id", "student_name", "email", "course", "fee_paid", "status"]

COURSE_FEES = {"Python": 12000, "Playwright": 15000, "FastAPI": 10000}
STATUSES = ["Active", "Completed", "Cancelled"]

SAMPLE_ROWS = [
    {"enrollment_id": 101, "student_name": "Arun", "email": "arun@example.com",
     "course": "Python", "fee_paid": 12000, "status": "Active"},
    {"enrollment_id": 102, "student_name": "Meena", "email": "meena@example.com",
     "course": "Playwright", "fee_paid": 15000, "status": "Active"},
    {"enrollment_id": 103, "student_name": "Ravi", "email": "ravi@example.com",
     "course": "FastAPI", "fee_paid": 10000, "status": "Completed"},
]

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

app = FastAPI(title="Course Enrollment API",
              description="Activity 1 — FastAPI + CSV (TestLeaf FDE Week 1)")


# ---------- CSV helpers ----------

def load_enrollments():
    """Read all rows from the CSV (creates it with sample rows if missing)."""
    if not os.path.exists(CSV_PATH):
        save_enrollments([dict(r) for r in SAMPLE_ROWS])
        return [dict(r) for r in SAMPLE_ROWS]
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["enrollment_id"] = int(r["enrollment_id"])
        r["fee_paid"] = int(r["fee_paid"])
    return rows


def save_enrollments(rows):
    """Write all rows back, header first, via temp file + replace (atomic)."""
    fd, tmp = tempfile.mkstemp(dir=BASE_DIR, prefix="enrollments_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            writer.writeheader()
            for r in rows:
                writer.writerow({k: r[k] for k in FIELDNAMES})
        os.replace(tmp, CSV_PATH)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


_next_id = None


def next_enrollment_id(rows):
    """Server-assigned IDs, never reused after a delete (counter only moves up)."""
    global _next_id
    if _next_id is None:
        _next_id = max([r["enrollment_id"] for r in rows], default=100) + 1
    new_id = _next_id
    _next_id += 1
    return new_id


def find_index(rows, enrollment_id):
    for i, r in enumerate(rows):
        if r["enrollment_id"] == enrollment_id:
            return i
    return -1


def email_taken(rows, email, exclude_id=None):
    return any(r["email"].lower() == email.lower()
               and r["enrollment_id"] != exclude_id for r in rows)


# ---------- Pydantic models ----------

class EnrollmentBase(BaseModel):
    student_name: str
    email: str
    course: str
    fee_paid: int
    status: str = "Active"

    @field_validator("student_name")
    @classmethod
    def name_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError("student_name must not be empty")
        return v.strip()

    @field_validator("email")
    @classmethod
    def email_valid(cls, v):
        v = v.strip()
        if not EMAIL_RE.match(v):
            raise ValueError("email must be a valid email address")
        return v

    @field_validator("course")
    @classmethod
    def course_allowed(cls, v):
        if v not in COURSE_FEES:
            raise ValueError(f"course must be one of {sorted(COURSE_FEES)}")
        return v

    @field_validator("fee_paid")
    @classmethod
    def fee_non_negative(cls, v):
        if v < 0:
            raise ValueError("fee_paid must be a non-negative integer")
        return v

    @field_validator("status")
    @classmethod
    def status_allowed(cls, v):
        if v not in STATUSES:
            raise ValueError(f"status must be one of {STATUSES}")
        return v

    @model_validator(mode="after")
    def check_fee_and_status(self):
        if self.fee_paid > COURSE_FEES[self.course]:
            raise ValueError(
                f"fee_paid ({self.fee_paid}) exceeds the {self.course} "
                f"course fee ({COURSE_FEES[self.course]})")
        if self.status == "Completed" and self.fee_paid != COURSE_FEES[self.course]:
            raise ValueError("status can be Completed only when the full course fee is paid")
        return self


class EnrollmentCreate(EnrollmentBase):
    """POST body — new enrollments always start Active, so no status field."""
    status: str = "Active"


class EnrollmentUpdate(EnrollmentBase):
    """PUT body — full replacement, all fields required."""
    pass


class EnrollmentPatch(BaseModel):
    """PATCH body — all fields optional; merged with the stored row, then validated."""
    student_name: str | None = None
    email: str | None = None
    course: str | None = None
    fee_paid: int | None = None
    status: str | None = None


class EnrollmentOut(EnrollmentBase):
    enrollment_id: int


# ---------- Endpoints ----------

@app.get("/")
def root():
    return {"message": "Course Enrollment API — see /docs for Swagger UI"}


@app.get("/enrollments", response_model=list[EnrollmentOut])
def list_enrollments(course: str | None = None, status: str | None = None,
                     search: str | None = None):
    """List enrollments. Filters combine with AND logic; search matches name or email."""
    rows = load_enrollments()
    if course is not None:
        rows = [r for r in rows if r["course"] == course]
    if status is not None:
        rows = [r for r in rows if r["status"] == status]
    if search is not None:
        s = search.lower()
        rows = [r for r in rows
                if s in r["student_name"].lower() or s in r["email"].lower()]
    return rows


@app.get("/enrollments/{enrollment_id}", response_model=EnrollmentOut)
def get_enrollment(enrollment_id: int):
    rows = load_enrollments()
    idx = find_index(rows, enrollment_id)
    if idx == -1:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    return rows[idx]


@app.post("/enrollments", response_model=EnrollmentOut, status_code=201)
def create_enrollment(payload: EnrollmentCreate):
    rows = load_enrollments()
    if email_taken(rows, payload.email):
        raise HTTPException(status_code=409,
                            detail="An enrollment with this email already exists")
    new_row = payload.model_dump()
    new_row["enrollment_id"] = next_enrollment_id(rows)
    new_row["status"] = "Active"
    rows.append(new_row)
    save_enrollments(rows)
    return new_row


@app.put("/enrollments/{enrollment_id}", response_model=EnrollmentOut)
def replace_enrollment(enrollment_id: int, payload: EnrollmentUpdate):
    rows = load_enrollments()
    idx = find_index(rows, enrollment_id)
    if idx == -1:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    if rows[idx]["status"] == "Cancelled" and payload.status in ("Active", "Completed"):
        raise HTTPException(status_code=400,
                            detail="A Cancelled enrollment cannot return to Active or Completed")
    if email_taken(rows, payload.email, exclude_id=enrollment_id):
        raise HTTPException(status_code=409,
                            detail="An enrollment with this email already exists")
    updated = payload.model_dump()
    updated["enrollment_id"] = enrollment_id
    rows[idx] = updated
    save_enrollments(rows)
    return updated


@app.patch("/enrollments/{enrollment_id}", response_model=EnrollmentOut)
def update_enrollment(enrollment_id: int, payload: EnrollmentPatch):
    rows = load_enrollments()
    idx = find_index(rows, enrollment_id)
    if idx == -1:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    existing = rows[idx]
    merged = {**existing, **payload.model_dump(exclude_unset=True)}
    # Merge-then-validate: a course change re-validates fee_paid against the new fee.
    # Validation here is manual (not request parsing), so convert it to a 422 ourselves.
    try:
        validated = EnrollmentUpdate(**{k: merged[k] for k in
                                        ("student_name", "email", "course", "fee_paid", "status")})
    except ValidationError as e:
        # e.errors() carries non-serializable ctx values, so strip it down
        # to the standard FastAPI error shape before returning it.
        detail = [{"loc": list(err.get("loc", ())), "msg": err.get("msg", ""),
                   "type": err.get("type", "")} for err in e.errors()]
        raise HTTPException(status_code=422, detail=detail)
    if existing["status"] == "Cancelled" and validated.status in ("Active", "Completed"):
        raise HTTPException(status_code=400,
                            detail="A Cancelled enrollment cannot return to Active or Completed")
    if email_taken(rows, validated.email, exclude_id=enrollment_id):
        raise HTTPException(status_code=409,
                            detail="An enrollment with this email already exists")
    updated = validated.model_dump()
    updated["enrollment_id"] = enrollment_id
    rows[idx] = updated
    save_enrollments(rows)
    return updated


@app.delete("/enrollments/{enrollment_id}", status_code=204)
def delete_enrollment(enrollment_id: int):
    rows = load_enrollments()
    idx = find_index(rows, enrollment_id)
    if idx == -1:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    del rows[idx]
    save_enrollments(rows)
    return None
