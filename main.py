"""
Receipt/Invoice generation service for Swaymanhu academy.

Endpoints (called by n8n via an HTTP Request node, right after each
Google Sheets "Append Row" step):

  POST /generate/vendor-invoice   -> PDF invoice   (uses templates/invoice.html)
  POST /generate/student-receipt  -> PDF receipt    (uses templates/fee_receipt.html)
  POST /generate/employee-payslip -> PDF payslip    (uses templates/salary_slip.html)

Each endpoint accepts the SAME JSON body shape the portal forms already
send (the row's data). It renders a PDF and streams it back as the
HTTP response body — n8n receives it as binary data, ready to be
uploaded to Google Drive or emailed straight to the person.

Run locally:
    uvicorn main:app --reload --port 8000

Then expose it to n8n.cloud with a tunnel for the POC, e.g.:
    ngrok http 8000
and point n8n's HTTP Request node at the ngrok URL.
"""

from datetime import datetime
from io import BytesIO
import json

from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse, JSONResponse
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML

app = FastAPI(title="Swayambhu Academy Receipt Service")

env = Environment(loader=FileSystemLoader("templates"))


def render_pdf(template_name: str, data: dict) -> bytes:
    data = {**data, "generatedAt": datetime.now().strftime("%d %b %Y, %I:%M %p")}
    template = env.get_template(template_name)
    html_str = template.render(**data)
    pdf_bytes = HTML(string=html_str, base_url="templates").write_pdf()
    return pdf_bytes


def pdf_response(pdf_bytes: bytes, filename: str) -> StreamingResponse:
    return StreamingResponse(
        BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/")
def health():
    return {"status": "ok", "service": "meridian-works-receipt-service"}


# @app.post("/generate/vendor-invoice")
# async def generate_vendor_invoice(request: Request):
#     data = await request.json()
#     pdf_bytes = render_pdf("invoice.html", data)
#     ref = data.get("recordId") or data.get("draftRef") or "invoice"
#     return pdf_response(pdf_bytes, f"{ref}.pdf")

@app.post("/generate/vendor-invoice")
async def generate_vendor_invoice(request: Request):
    data = await request.json()

    # Google Sheets / n8n may return items as a JSON string
    if isinstance(data.get("items"), str):
        try:
            data["items"] = json.loads(data["items"])
        except json.JSONDecodeError:
            return JSONResponse(
                status_code=400,
                content={"error": "Invalid JSON in items field"}
            )

    pdf_bytes = render_pdf("invoice.html", data)

    ref = data.get("recordId") or data.get("draftRef") or "invoice"

    return pdf_response(pdf_bytes, f"{ref}.pdf")



@app.post("/generate/student-receipt")
async def generate_student_receipt(request: Request):
    data = await request.json()
    pdf_bytes = render_pdf("fee_receipt.html", data)
    ref = data.get("recordId") or data.get("draftRef") or "receipt"
    return pdf_response(pdf_bytes, f"{ref}.pdf")


@app.post("/generate/employee-payslip")
async def generate_employee_payslip(request: Request):
    data = await request.json()
    # payPeriod isn't sent by the portal form — default to the current month
    data.setdefault("payPeriod", datetime.now().strftime("%B %Y"))
    pdf_bytes = render_pdf("salary_slip.html", data)
    ref = data.get("recordId") or data.get("draftRef") or "payslip"
    return pdf_response(pdf_bytes, f"{ref}.pdf")
