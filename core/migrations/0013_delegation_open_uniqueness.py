from django.db import migrations, models
from django.db.models import Q
from django.utils import timezone


def close_legacy_conflicts(apps, schema_editor):
    """Keep the newest open record in each role and close older duplicates."""
    Delegation = apps.get_model("core", "Delegation")
    now = timezone.now()

    for field in ("delegator_id", "delegate_id"):
        open_rows = Delegation.objects.filter(status__in=("active", "expired")).order_by(
            field, "-created_at", "-pk"
        )
        seen = set()
        to_revoke = []
        for row in open_rows:
            owner_id = getattr(row, field)
            if owner_id in seen:
                to_revoke.append(row.pk)
            else:
                seen.add(owner_id)
        if to_revoke:
            Delegation.objects.filter(pk__in=to_revoke).update(
                status="revoked", revoked_at=now, updated_at=now
            )


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0012_delegation"),
    ]

    operations = [
        migrations.RunPython(close_legacy_conflicts, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="delegation",
            constraint=models.UniqueConstraint(
                condition=~Q(status="revoked"),
                fields=("delegator",),
                name="one_open_delegation_per_delegator",
            ),
        ),
        migrations.AddConstraint(
            model_name="delegation",
            constraint=models.UniqueConstraint(
                condition=~Q(status="revoked"),
                fields=("delegate",),
                name="one_open_delegation_per_delegate",
            ),
        ),
    ]
