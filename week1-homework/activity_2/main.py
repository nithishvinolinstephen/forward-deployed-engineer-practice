"""Activity 2 — Inventory API (TestLeaf FDE Week 1 Homework).

FastAPI app storing data in a CSV file (inventory.csv). No database, no
pandas — plain Python ``csv`` DictReader / DictWriter only.

Business rules
-------------
* product_name and category must be non-empty.
* product_name is unique, case-insensitively.
* unit_price must be > 0 with at most two decimal places.
* quantity and reorder_level are non-negative integers.
* A product is low on stock when quantity <= reorder_level.
* A sale needs a positive quantity AND enough stock, otherwise 409 and
  the CSV is left unchanged.
* Restock ADDS to quantity (it never replaces it).
* DELETE is allowed only when quantity is 0, otherwise 409.
* Product IDs are server-assigned and never reused after a delete.

Run from this directory:
    pip install -r ../requirements.txt
    uvicorn main:app --reload
    # docs at http://127.0.0.1:8000/docs
"""

import csv
import os
import tempfile
from decimal import Decimal
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, field_validator

CSV_PATH = Path(__file__).parent / "inventory.csv"
FIELDNAMES = [
    "product_id",
    "product_name",
    "category",
    "unit_price",
    "quantity",
    "reorder_level",
]

SAMPLE_ROWS = [
    {
        "product_id": 201,
        "product_name": "Keyboard",
        "category": "Accessories",
        "unit_price": "800",
        "quantity": 15,
        "reorder_level": 5,
    },
    {
        "product_id": 202,
        "product_name": "Mouse",
        "category": "Accessories",
        "unit_price": "450",
        "quantity": 4,
        "reorder_level": 5,
    },
    {
        "product_id": 203,
        "product_name": "Monitor",
        "category": "Displays",
        "unit_price": "9500",
        "quantity": 8,
        "reorder_level": 2,
    },
]

app = FastAPI(
    title="Inventory API",
    description="Activity 2 — inventory management over a CSV file.",
    version="1.0.0",
)


# ---------------------------------------------------------------------------
# CSV helpers
# ---------------------------------------------------------------------------
def _format_price(value: float) -> str:
    """Write prices without trailing noise: 800 stays '800', 19.99 stays '19.99'."""
    text = f"{value:.2f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def _row_to_product(row: dict) -> dict:
    return {
        "product_id": int(row["product_id"]),
        "product_name": row["product_name"],
        "category": row["category"],
        "unit_price": float(row["unit_price"]),
        "quantity": int(row["quantity"]),
        "reorder_level": int(row["reorder_level"]),
    }


def _product_to_row(product: dict) -> dict:
    return {
        "product_id": product["product_id"],
        "product_name": product["product_name"],
        "category": product["category"],
        "unit_price": _format_price(product["unit_price"]),
        "quantity": product["quantity"],
        "reorder_level": product["reorder_level"],
    }


def load_products() -> list[dict]:
    """Read every row from the CSV as typed dicts. Empty list if no rows."""
    if not CSV_PATH.exists():
        return []
    with CSV_PATH.open(newline="", encoding="utf-8") as f:
        return [_row_to_product(row) for row in csv.DictReader(f)]


def save_products(products: list[dict]) -> None:
    """Write all rows back, temp file first, then atomic replace.

    The header is always written, even when the list is empty, so the
    CSV stays usable after every row has been deleted.
    """
    fd, tmp_name = tempfile.mkstemp(
        dir=CSV_PATH.parent, prefix=".inventory-", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
            writer.writeheader()
            for product in products:
                writer.writerow(_product_to_row(product))
        os.replace(tmp_name, CSV_PATH)
    except BaseException:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def ensure_csv() -> None:
    """Create the CSV with header + sample rows if it does not exist yet."""
    if not CSV_PATH.exists():
        save_products([dict(row) for row in SAMPLE_ROWS])


# In-memory counter for server-assigned IDs. Initialised lazily from the
# highest id in the file (default floor 200), incremented only on create,
# and never reset — so a deleted id is never reused.
_next_id: int | None = None


def _init_next_id() -> None:
    global _next_id
    if _next_id is None:
        products = load_products()
        _next_id = max((p["product_id"] for p in products), default=200) + 1


def next_product_id() -> int:
    global _next_id
    _init_next_id()
    assert _next_id is not None
    new_id = _next_id
    _next_id += 1
    return new_id


ensure_csv()


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------
def _validate_price(value: float) -> float:
    if value <= 0:
        raise ValueError("unit_price must be greater than 0")
    # At most two decimal places: compare against the value rounded to 2dp.
    # (Decimal str round-trip avoids float noise, e.g. 19.99.)
    if Decimal(str(value)) != Decimal(str(value)).quantize(Decimal("0.01")):
        raise ValueError("unit_price must have at most two decimal places")
    return value


class ProductBase(BaseModel):
    product_name: str = Field(..., min_length=1)
    category: str = Field(..., min_length=1)
    unit_price: float
    quantity: int = Field(..., ge=0)
    reorder_level: int = Field(..., ge=0)

    @field_validator("product_name", "category")
    @classmethod
    def _non_empty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be empty")
        return value

    @field_validator("unit_price")
    @classmethod
    def _price_rules(cls, value: float) -> float:
        return _validate_price(value)


class ProductCreate(ProductBase):
    """Body for POST /products."""


class ProductUpdate(ProductBase):
    """Body for PUT /products/{id} — full replacement."""


class ProductPatch(BaseModel):
    """Body for PATCH /products/{id} — every field optional, merged then validated."""

    product_name: str | None = None
    category: str | None = None
    unit_price: float | None = None
    quantity: int | None = Field(default=None, ge=0)
    reorder_level: int | None = Field(default=None, ge=0)

    @field_validator("product_name", "category")
    @classmethod
    def _non_empty_optional(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("must not be empty")
        return value

    @field_validator("unit_price")
    @classmethod
    def _price_rules_optional(cls, value: float | None) -> float | None:
        if value is None:
            return None
        return _validate_price(value)


class QuantityBody(BaseModel):
    """Body for POST /products/{id}/sell and /restock."""

    quantity: int = Field(..., gt=0, description="Must be a positive integer.")


class ProductOut(BaseModel):
    product_id: int
    product_name: str
    category: str
    unit_price: float
    quantity: int
    reorder_level: int
    low_stock: bool


# ---------------------------------------------------------------------------
# Shared validation helpers
# ---------------------------------------------------------------------------
def _to_out(product: dict) -> ProductOut:
    return ProductOut(
        product_id=product["product_id"],
        product_name=product["product_name"],
        category=product["category"],
        unit_price=product["unit_price"],
        quantity=product["quantity"],
        reorder_level=product["reorder_level"],
        low_stock=product["quantity"] <= product["reorder_level"],
    )


def _find_product(products: list[dict], product_id: int) -> dict:
    for product in products:
        if product["product_id"] == product_id:
            return product
    raise HTTPException(status_code=404, detail=f"Product {product_id} not found")


def _check_name_unique(
    products: list[dict], name: str, exclude_id: int | None = None
) -> None:
    lowered = name.lower()
    for product in products:
        if product["product_id"] == exclude_id:
            continue
        if product["product_name"].lower() == lowered:
            raise HTTPException(
                status_code=409,
                detail=f"Product name '{name}' already exists",
            )


def _validate_full_record(data: dict, products: list[dict], exclude_id: int | None = None) -> dict:
    """Validate a complete product record (create / PUT / merged PATCH).

    Pydantic does the field-level checks; this adds the cross-row rule
    (unique name) and returns the clean record.
    """
    clean = ProductBase(**data).model_dump()
    _check_name_unique(products, clean["product_name"], exclude_id=exclude_id)
    return clean


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/products", response_model=list[ProductOut])
def list_products(
    category: str | None = Query(default=None, description="Filter by exact category"),
    low_stock: bool | None = Query(
        default=None, description="true = only low-stock products, false = only the rest"
    ),
):
    products = load_products()
    if category is not None:
        products = [p for p in products if p["category"] == category]
    if low_stock is not None:
        products = [
            p
            for p in products
            if (p["quantity"] <= p["reorder_level"]) is low_stock
        ]
    return [_to_out(p) for p in products]


@app.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: int):
    return _to_out(_find_product(load_products(), product_id))


@app.post("/products", response_model=ProductOut, status_code=201)
def create_product(body: ProductCreate):
    products = load_products()
    clean = _validate_full_record(body.model_dump(), products)
    clean["product_id"] = next_product_id()
    products.append(clean)
    save_products(products)
    return _to_out(clean)


@app.put("/products/{product_id}", response_model=ProductOut)
def replace_product(product_id: int, body: ProductUpdate):
    products = load_products()
    existing = _find_product(products, product_id)
    clean = _validate_full_record(body.model_dump(), products, exclude_id=product_id)
    clean["product_id"] = product_id
    products[products.index(existing)] = clean
    save_products(products)
    return _to_out(clean)


@app.patch("/products/{product_id}", response_model=ProductOut)
def update_product(product_id: int, body: ProductPatch):
    products = load_products()
    existing = _find_product(products, product_id)
    # Merge-then-validate: start from the stored record, overlay the
    # fields the caller actually sent, then validate the whole record.
    merged = dict(existing)
    for field, value in body.model_dump(exclude_unset=True).items():
        merged[field] = value
    merged.pop("product_id", None)
    clean = _validate_full_record(merged, products, exclude_id=product_id)
    clean["product_id"] = product_id
    products[products.index(existing)] = clean
    save_products(products)
    return _to_out(clean)


@app.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: int):
    products = load_products()
    existing = _find_product(products, product_id)
    if existing["quantity"] != 0:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Cannot delete product {product_id}: quantity is "
                f"{existing['quantity']}, must be 0"
            ),
        )
    products.remove(existing)
    save_products(products)
    return None


@app.post("/products/{product_id}/sell", response_model=ProductOut)
def sell_product(product_id: int, body: QuantityBody):
    products = load_products()
    existing = _find_product(products, product_id)
    if body.quantity > existing["quantity"]:
        raise HTTPException(
            status_code=409,
            detail=(
                f"Insufficient stock: requested {body.quantity}, "
                f"only {existing['quantity']} available"
            ),
        )
    existing["quantity"] -= body.quantity
    save_products(products)
    return _to_out(existing)


@app.post("/products/{product_id}/restock", response_model=ProductOut)
def restock_product(product_id: int, body: QuantityBody):
    products = load_products()
    existing = _find_product(products, product_id)
    existing["quantity"] += body.quantity
    save_products(products)
    return _to_out(existing)
