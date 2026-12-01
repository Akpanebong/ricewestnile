from django.db.models import Q
from django.utils import timezone

from .delegation_models import Delegation


def has_base_responsibility(user, responsibility):
    """Whether the user has a recognized organizational role to delegate."""
    if not user or not getattr(user, "is_authenticated", False):
        return False
    group_names = set(user.groups.values_list("name", flat=True))
    if responsibility == Delegation.REVIEW:
        return bool(
            getattr(user, "can_review", False)
            or group_names.intersection({"Supervisor", "HR", "Operations", "Procurement", "Head of Assets", "Assets"})
        )
    if responsibility == Delegation.CHECK:
        if "Finance" in group_names or "Operations" in group_names:
            return True
        try:
            from core.project_models import Project
            return Project.objects.filter(project_accountant=user).exists()
        except Exception:
            return False
    if responsibility == Delegation.APPROVE:
        return bool(group_names.intersection({"Finance", "ED", "Head of Assets"}) or user.is_superuser)
    return False


def expire_delegations():
    return Delegation.objects.filter(status=Delegation.ACTIVE, end_date__lt=timezone.localdate()).update(status=Delegation.EXPIRED)


def active_delegations(*, user=None, responsibility=None, on_date=None):
    on_date = on_date or timezone.localdate()
    qs = Delegation.objects.filter(
        status=Delegation.ACTIVE,
        start_date__lte=on_date,
        end_date__gte=on_date,
        delegator__is_active=True,
        delegate__is_active=True,
    )
    if user is not None:
        qs = qs.filter(Q(delegator=user) | Q(delegate=user))
    qs = qs.select_related("delegator", "delegate")
    if responsibility:
        return [item for item in qs if responsibility in (item.responsibilities or [])]
    return qs


def delegation_for(*, actor, principal, responsibility, on_date=None):
    if not actor or not principal or actor.pk == principal.pk:
        return None
    for delegation in active_delegations(on_date=on_date, responsibility=responsibility):
        if delegation.delegator_id == principal.pk and delegation.delegate_id == actor.pk:
            return delegation
    return None


def can_act_for(actor, principal, responsibility, on_date=None):
    return bool(actor and principal and (actor.pk == principal.pk or delegation_for(
        actor=actor, principal=principal, responsibility=responsibility, on_date=on_date,
    )))


def can_perform(actor, responsibility, principal_check, on_date=None):
    """Return (allowed, delegation) for a direct or delegated role check."""
    if principal_check(actor):
        return True, None
    for delegation in active_delegations(on_date=on_date, responsibility=responsibility):
        if delegation.delegate_id == actor.pk and principal_check(delegation.delegator):
            return True, delegation
    return False, None


def delegated_responsibility_label(delegation):
    if not delegation:
        return ""
    labels = dict(Delegation.RESPONSIBILITY_CHOICES)
    return ", ".join(labels.get(item, item) for item in delegation.responsibilities)
