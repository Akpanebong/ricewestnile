import os
from urllib.parse import unquote, urlparse

from django.conf import settings
from django.contrib.staticfiles import finders

from .models import OrganizationSettings


def organization_logo_url():
    """Return the uploaded organization logo URL from OrganizationSettings."""
    organization = OrganizationSettings.load()
    if not organization.logo or not organization.logo.name:
        return ""
    try:
        return organization.logo.url
    except ValueError:
        return ""


def resolve_pdf_asset(uri):
    """Resolve static, media, file, and local paths for PDF engines."""
    if not uri:
        return None

    parsed = urlparse(uri)
    if parsed.scheme == "file":
        path = unquote(parsed.path.lstrip("/")) if os.name == "nt" else unquote(parsed.path)
    elif uri.startswith(settings.STATIC_URL):
        relative_path = uri[len(settings.STATIC_URL):].lstrip("/")
        path = finders.find(relative_path) or os.path.join(settings.STATIC_ROOT, relative_path)
    elif uri.startswith(settings.MEDIA_URL):
        relative_path = uri[len(settings.MEDIA_URL):].lstrip("/")
        path = os.path.join(settings.MEDIA_ROOT, relative_path)
    elif os.path.isabs(uri):
        path = uri
    else:
        return uri

    if not path or not os.path.isfile(path):
        raise FileNotFoundError(f"PDF asset not found: {uri}")
    return path


def link_callback(uri, rel=None):
    return resolve_pdf_asset(uri) or uri


def pdf_context(context):
    context = dict(context or {})
    context.setdefault("logo_url", organization_logo_url())
    context.setdefault("logo_path", context["logo_url"])
    return context


def organization_logo_path():
    return resolve_pdf_asset(organization_logo_url())
