import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Delegation(models.Model):
    """A time-limited transfer of selected approval responsibilities."""
    REVIEW = "review"
    CHECK = "check"
    APPROVE = "approve"
    RESPONSIBILITY_CHOICES = (
        (REVIEW, "Review"),
        (CHECK, "Check"),
        (APPROVE, "Approve"),
    )
    ACTIVE = "active"
    REVOKED = "revoked"
    EXPIRED = "expired"
    STATUS_CHOICES = ((ACTIVE, "Active"), (REVOKED, "Revoked"), (EXPIRED, "Expired"))

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    delegator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="delegations_given")
    delegate = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="delegations_received")
    responsibilities = models.JSONField(default=list)
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=ACTIVE)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-start_date", "-created_at")
        indexes = [
            models.Index(fields=("delegator", "status", "start_date", "end_date")),
            models.Index(fields=("delegate", "status", "start_date", "end_date")),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=("delegator",),
                condition=~Q(status="revoked"),
                name="one_open_delegation_per_delegator",
            ),
            models.UniqueConstraint(
                fields=("delegate",),
                condition=~Q(status="revoked"),
                name="one_open_delegation_per_delegate",
            ),
        ]

    def clean(self):
        if self.delegator_id and self.delegate_id and self.delegator_id == self.delegate_id:
            raise ValidationError("A staff member cannot delegate to themselves.")
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError("The delegation end date cannot be before the start date.")
        allowed = {value for value, _ in self.RESPONSIBILITY_CHOICES}
        if not isinstance(self.responsibilities, list) or not self.responsibilities:
            raise ValidationError("Select at least one responsibility to delegate.")
        if not set(self.responsibilities).issubset(allowed):
            raise ValidationError("One or more delegated responsibilities are invalid.")
        if self.delegator_id and self.status != self.REVOKED:
            existing = Delegation.objects.filter(
                delegator_id=self.delegator_id,
            ).exclude(status=self.REVOKED).exclude(pk=self.pk)
            if existing.exists():
                raise ValidationError("You already have a delegation that must be revoked before creating another.")
        if self.delegate_id and self.status != self.REVOKED:
            existing = Delegation.objects.filter(
                delegate_id=self.delegate_id,
            ).exclude(status=self.REVOKED).exclude(pk=self.pk)
            if existing.exists():
                raise ValidationError("This staff member already has a delegation that must be revoked first.")

    @property
    def is_current(self):
        today = timezone.localdate()
        return self.status == self.ACTIVE and self.start_date <= today <= self.end_date

    def __str__(self):
        return f"{self.delegator} → {self.delegate} ({self.start_date} to {self.end_date})"
