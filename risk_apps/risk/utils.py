from io import BytesIO
from django.template.loader import get_template
from xhtml2pdf import pisa
from core.pdf_utils import link_callback, pdf_context


def generate_pdf(template_src, context_dict):
    template = get_template(template_src)
    html = template.render(pdf_context(context_dict))

    result = BytesIO()
    pdf = pisa.pisaDocument(BytesIO(html.encode("UTF-8")), result, link_callback=link_callback)

    if not pdf.err:
        return result.getvalue()
    return None
