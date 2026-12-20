"""The chef: pure business logic. No file access, no FastAPI.

Approval rules, checked in this order:
1. No vendor: INVALID
2. amount greater than 100000: FINANCE_REVIEW
3. amount 25000 or more: MANAGER_REVIEW
4. anything else: STANDARD
"""

from typing import Optional


def _get(invoice, field):
    """Read a field from an Invoice model or a plain dict."""
    if isinstance(invoice, dict):
        return invoice.get(field)
    return getattr(invoice, field, None)


def determine_approval(invoice) -> str:
    vendor = _get(invoice, "vendor")
    if vendor is None or not str(vendor).strip():
        return "INVALID"
    amount = _get(invoice, "amount")
    if amount > 100000:
        return "FINANCE_REVIEW"
    if amount >= 25000:
        return "MANAGER_REVIEW"
    return "STANDARD"


def find_invoice(invoices, invoice_id: int) -> Optional[object]:
    for invoice in invoices:
        if _get(invoice, "id") == invoice_id:
            return invoice
    return None
