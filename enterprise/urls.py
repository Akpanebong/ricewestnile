from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.shortcuts import redirect
from django.urls import include, path

from core import views as core_views

from .views import (
    report_500_error,
    system_home,
)


urlpatterns = [
    path("admin/", admin.site.urls),
    path("systems/", system_home, name="system_home"),
    path("report-error/", report_500_error, name="report_500_error"),

    # Single canonical currency settings route — this used to be duplicated
    # under "procurement_core" and "mne_core" namespaces and presented to
    # users as if they were two separate settings ("Procurement Currency" /
    # "M&E Currency"), when both pointed at the exact same view and data.
    path("settings/currency/", core_views.currency_settings, name="currency_settings"),
    path("settings/currency/set/", core_views.set_currency, name="set_currency"),
    path("audit/activity/", core_views.system_activity_log, name="system_activity_log"),
    path("asset/", include("assets.assetapp.urls")),
    path("notification/", include("notification.urls")),
    path("delegation/", include("core.delegation_urls")),
    path("communication/", include("com_app.communication.urls")),
    path("media/", include("com_app.media_presence.urls")),
    path("hr/dashboard/", include("hr_apps.HRapp.urls")),
    path("hr/recruitment/", include("hr_apps.vacancy.urls")),
    path("hr/performance/", include("hr_apps.appraisals.urls")),
    path("procurement/", include("procurement.procureapp.urls")),
    path("finance_app/finance/", include("finance_app.finance.urls")),
    path("procurement/core/", include(("core.urls", "core"), namespace="procurement_core")),
    path("mne/core/", include(("core.urls", "core"), namespace="mne_core")),
    path("mne/monitoring/", include("mne.monitoring.urls")),
    path("garcis/", include(("risk_apps.garcis_urls", "garcis_core"), namespace="garcis")),
    path("governance/", include("risk_apps.governance.urls")),
    path("garcis/audit/", include("risk_apps.audit.urls")),
    path("garcis/analytics/", include("risk_apps.analytics.urls")),
    path("garcis/compliance/", include("risk_apps.compliance.urls")),
    path("garcis/risk/", include("risk_apps.risk.urls")),
    path("", include("account.urls")),
    path("", lambda request: redirect("system_home") if request.user.is_authenticated else redirect("login")),
]


handler400 = "enterprise.views.custom_400_view"
handler403 = "enterprise.views.custom_403_view"
handler404 = "enterprise.views.custom_404_view"
handler500 = "enterprise.views.custom_500_view"

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
