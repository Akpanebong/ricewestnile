from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from notification.utils import _send_html_email, notify

from .delegation_forms import DelegationForm
from .delegation_models import Delegation
from .delegation_utils import active_delegations, expire_delegations


def _send_delegation_notice(request, delegation):
    labels = dict(Delegation.RESPONSIBILITY_CHOICES)
    duties = ", ".join(labels.get(item, item) for item in delegation.responsibilities)
    message = (
        f"{delegation.delegator.get_full_name() or delegation.delegator.username} has delegated "
        f"{duties.lower()} responsibilities to you from {delegation.start_date:%d %b %Y} "
        f"to {delegation.end_date:%d %b %Y}. You may perform them alongside your own duties."
    )
    action_url = request.build_absolute_uri(reverse("delegation:list"))
    notify(
        request=request, users=delegation.delegate, title="New responsibility delegation",
        message=message, action_url=action_url, category="info", source_app="core",
    )
    if delegation.delegate.email:
        try:
            _send_html_email(
                subject="New responsibility delegation", to=[delegation.delegate.email],
                template="emails/delegation_notification.html",
                context={"delegation": delegation, "message": message, "action_url": action_url},
            )
        except Exception:
            pass


@login_required(login_url="login")
def delegation_list(request):
    expire_delegations()
    received = active_delegations(user=request.user).filter(delegate=request.user)
    given = Delegation.objects.filter(delegator=request.user).select_related("delegate")
    return render(request, "core/delegation/list.html", {"received": received, "given": given})


@login_required(login_url="login")
@transaction.atomic
def delegation_create(request):
    expire_delegations()
    if request.method == "POST":
        form = DelegationForm(request.POST, delegator=request.user)
        if form.is_valid():
            try:
                # The database constraint closes the small race between form
                # validation and saving when two requests target the same role.
                with transaction.atomic():
                    delegation = form.save()
            except IntegrityError:
                form.add_error(
                    None,
                    "This delegation could not be created because you or the selected staff member already has an open delegation.",
                )
            else:
                _send_delegation_notice(request, delegation)
                messages.success(request, "Delegation created and the delegate has been notified.")
                return redirect("delegation:list")
    else:
        form = DelegationForm(delegator=request.user, initial={"start_date": timezone.localdate()})
    return render(request, "core/delegation/form.html", {"form": form})


@login_required(login_url="login")
@transaction.atomic
def delegation_revoke(request, pk):
    delegation = get_object_or_404(Delegation, pk=pk, delegator=request.user)
    if request.method == "POST":
        delegation.status = Delegation.REVOKED
        delegation.revoked_at = timezone.now()
        delegation.save(update_fields=["status", "revoked_at", "updated_at"])
        messages.success(request, "Delegation revoked.")
        return redirect("delegation:list")
    return render(request, "core/delegation/revoke.html", {"delegation": delegation})
