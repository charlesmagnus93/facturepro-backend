import os

from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML


TEMPLATES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates")

# Les noms et descriptions sont saisis librement : ils sont échappés.
env = Environment(loader=FileSystemLoader(TEMPLATES_DIR), autoescape=True)


def generate_invoice_pdf(invoice):
    template = env.get_template("invoice.html")

    owner = invoice.owner
    client = invoice.client

    html_content = template.render(
        company_name=owner.company_name or owner.full_name,
        company_address=owner.company_address or "",
        company_phone=owner.company_phone or "",
        company_email=owner.company_email or "",
        company_nif=owner.company_nif or "",
        company_rccm=owner.company_rccm or "",
        invoice_number=invoice.invoice_number,
        date=invoice.issue_date.strftime("%d/%m/%Y"),
        due_date=invoice.due_date.strftime("%d/%m/%Y") if invoice.due_date else "",
        status=invoice.status.value if hasattr(invoice.status, "value") else invoice.status,
        client_name=client.name,
        client_address=client.address or "",
        client_phone=client.phone or "",
        client_email=client.email or "",
        items=invoice.items,
        total_amount=invoice.total_amount or 0,
        payments=invoice.payments,
        amount_paid=invoice.amount_paid or 0,
    )

    pdf = HTML(string=html_content, base_url=TEMPLATES_DIR).write_pdf()
    return pdf
