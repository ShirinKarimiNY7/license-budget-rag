"""Create the SAMPLE invoice PDFs and the budget policy PDF in ./data.

All companies, vendors and products are fictional. Every page is marked SAMPLE.
Run once:  python make_sample_data.py   (needs: pip install reportlab)
"""
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.colors import Color, HexColor

DATA = Path(__file__).parent / "data"
DATA.mkdir(exist_ok=True)

INVOICES = [
    # no, date, vendor, product, purpose, department, license type, seats, unit price, period, renewal
    ("INV-2026-1101", "2026-11-02", "TaskFlow Pro Inc.", "TaskFlow Pro Business", "Project management and sprint planning for the engineering team.", "Engineering", "Monthly subscription", 12, 10.00, "2026-11-01 to 2026-11-30", "2026-12-01"),
    ("INV-2026-1102", "2026-11-05", "TestPilot Labs", "TestPilot Suite Team", "Test case management, test runs and QA reports.", "QA", "Monthly subscription", 6, 35.00, "2026-11-01 to 2026-11-30", "2026-12-01"),
    ("INV-2026-1201", "2026-12-01", "TaskFlow Pro Inc.", "TaskFlow Pro Business", "Project management and sprint planning for the engineering team.", "Engineering", "Monthly subscription", 12, 10.00, "2026-12-01 to 2026-12-31", "2027-01-01"),
    ("INV-2026-1202", "2026-12-01", "TestPilot Labs", "TestPilot Suite Team", "Test case management, test runs and QA reports.", "QA", "Monthly subscription", 6, 35.00, "2026-12-01 to 2026-12-31", "2027-01-01"),
    ("INV-2026-1203", "2026-12-03", "CodeVault Systems", "CodeVault Enterprise", "Private code repositories and code review for developers.", "Engineering", "Annual license", 15, 48.00, "2026-12-03 to 2027-12-02", "2027-12-03"),
    ("INV-2026-1204", "2026-12-04", "BugRadar Ltd.", "BugRadar Monitor", "Error tracking and crash alerts used by QA in production checks.", "QA", "Monthly subscription", 4, 25.00, "2026-12-01 to 2026-12-31", "2027-01-01"),
    ("INV-2026-1205", "2026-12-07", "LedgerLite Software", "LedgerLite Accounting", "Bookkeeping, expense tracking and monthly financial reports.", "Finance", "Monthly subscription", 3, 45.00, "2026-12-01 to 2026-12-31", "2027-01-01"),
    ("INV-2026-1206", "2026-12-09", "DesignNest Studio", "DesignNest Pro", "Interface design, prototypes and shared design libraries.", "Design", "Annual license", 4, 144.00, "2026-12-09 to 2027-12-08", "2027-12-09"),
    ("INV-2026-1207", "2026-12-10", "CloudShield Security", "CloudShield Endpoint", "Endpoint security and malware protection for developer laptops.", "Engineering", "Monthly subscription", 1, 299.00, "2026-12-01 to 2026-12-31", "2027-01-01"),
    ("INV-2026-1208", "2026-12-11", "Inkwell Docs", "Inkwell e-Sign", "Electronic signatures for contracts and purchase approvals.", "Finance", "Monthly subscription", 2, 30.00, "2026-12-01 to 2026-12-31", "2027-01-01"),
]

def watermark(c, w, h):
    c.saveState()
    c.setFillColor(Color(0.85, 0.2, 0.2, alpha=0.12))
    c.setFont("Helvetica-Bold", 110)
    c.translate(w / 2, h / 2); c.rotate(35)
    c.drawCentredString(0, 0, "SAMPLE")
    c.restoreState()
    c.setFillColor(HexColor("#B42318")); c.setFont("Helvetica-Bold", 9)
    c.drawString(50, 30, "SAMPLE DOCUMENT - fictional company and vendor, created for a university RAG demo. Not a real document.")

def make_invoice(inv):
    no, date, vendor, product, purpose, dept, ltype, seats, unit, period, renewal = inv
    total = seats * unit
    path = DATA / f"{no}_{vendor.split()[0]}.pdf"
    c = canvas.Canvas(str(path), pagesize=A4)
    w, h = A4
    watermark(c, w, h)
    c.setFillColor(HexColor("#0F3B45")); c.setFont("Helvetica-Bold", 22)
    c.drawString(50, h - 70, "INVOICE")
    c.setFont("Helvetica", 11); c.setFillColor(HexColor("#222222"))
    lines = [
        f"Invoice No: {no}",
        f"Invoice date: {date}",
        f"Vendor: {vendor}",
        "Bill to: Demo Tech Ltd., Istanbul (fictional company)",
        f"Department: {dept}",
        "",
        f"Product: {product}",
        f"Purpose: {purpose}",
        f"License type: {ltype}",
        f"Seats: {seats}",
        f"Unit price (USD): {unit:,.2f}",
        f"Billing period: {period}",
        f"Renewal date: {renewal}",
        "",
        f"Subtotal (USD): {total:,.2f}",
        "Tax (USD): 0.00",
        f"Total (USD): {total:,.2f}",
        "Payment status: Paid",
    ]
    y = h - 110
    for line in lines:
        if line.startswith("Total"):
            c.setFont("Helvetica-Bold", 12)
        c.drawString(50, y, line)
        c.setFont("Helvetica", 11)
        y -= 20
    c.showPage(); c.save()
    return path

POLICY = [
    ("Software Budget Policy - Demo Tech Ltd. (fictional)", None),
    ("1. Purpose", "This policy sets the monthly budget for software licenses and explains how purchases are counted, approved and renewed."),
    ("2. Monthly software budget by department", None),
    ("Engineering: USD 1,500 per month", None),
    ("QA: USD 600 per month", None),
    ("Finance: USD 300 per month", None),
    ("Design: USD 700 per month", None),
    ("Total company budget: USD 3,100 per month", None),
    ("3. How spending is counted", "A purchase counts in the month of its invoice date. Annual licenses are paid once, so the full annual amount counts in the month of purchase. Unused budget does not carry over to the next month."),
    ("4. Approval rules", "Any single purchase above USD 500 needs approval from the finance manager before payment. Purchases that would take a department over its monthly budget need written approval from the department head."),
    ("5. Renewals", "Department heads must review each subscription at least 7 days before its renewal date and cancel licenses that are no longer used. Seats should match the number of active users."),
    ("6. Contact", "Questions about this policy go to the finance team (finance@demotech.example)."),
]

def make_policy():
    path = DATA / "Software_Budget_Policy.pdf"
    c = canvas.Canvas(str(path), pagesize=A4)
    w, h = A4
    watermark(c, w, h)
    y = h - 70
    from reportlab.lib.utils import simpleSplit
    for title, body in POLICY:
        bold = body is not None or title.startswith("Software")
        c.setFont("Helvetica-Bold" if bold else "Helvetica", 15 if title.startswith("Software") else 11)
        c.setFillColor(HexColor("#0F3B45") if bold else HexColor("#222222"))
        c.drawString(50, y, title); y -= 18
        if body:
            c.setFont("Helvetica", 11); c.setFillColor(HexColor("#222222"))
            for line in simpleSplit(body, "Helvetica", 11, w - 100):
                c.drawString(50, y, line); y -= 15
            y -= 8
    c.showPage(); c.save()
    return path

if __name__ == "__main__":
    for inv in INVOICES:
        print("wrote", make_invoice(inv).name)
    print("wrote", make_policy().name)
