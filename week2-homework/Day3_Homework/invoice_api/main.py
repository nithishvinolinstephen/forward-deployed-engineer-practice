"""The thin waiter: HTTP in, HTTP out. Delegates to service and repository."""

from fastapi import FastAPI, HTTPException

import repository
import service
from models import Invoice

app = FastAPI(title="Invoice API")


def _with_approval(invoice: dict) -> dict:
    return {**invoice, "approval": service.determine_approval(invoice)}


@app.get("/invoices")
def list_invoices():
    return [_with_approval(i) for i in repository.load_invoices()]


@app.get("/invoices/{invoice_id}")
def get_invoice(invoice_id: int):
    invoice = service.find_invoice(repository.load_invoices(), invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return _with_approval(invoice)


@app.post("/invoices")
def create_invoice(invoice: Invoice):
    invoices = repository.load_invoices()
    if service.find_invoice(invoices, invoice.id) is not None:
        raise HTTPException(status_code=400, detail="Invoice id already exists")
    new_invoice = invoice.model_dump()
    invoices.append(new_invoice)
    repository.save_invoices(invoices)
    return _with_approval(new_invoice)


@app.delete("/invoices/{invoice_id}")
def delete_invoice(invoice_id: int):
    invoices = repository.load_invoices()
    invoice = service.find_invoice(invoices, invoice_id)
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    invoices.remove(invoice)
    repository.save_invoices(invoices)
    return invoice
