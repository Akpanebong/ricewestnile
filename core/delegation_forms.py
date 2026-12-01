from django import forms
from django.contrib.auth import get_user_model
from django.utils import timezone

from .delegation_models import Delegation
from .delegation_utils import has_base_responsibility

User = get_user_model()


class DelegationForm(forms.ModelForm):
    responsibilities = forms.MultipleChoiceField(
        choices=Delegation.RESPONSIBILITY_CHOICES,
        widget=forms.CheckboxSelectMultiple(attrs={"class": "form-check-input"}),
        help_text="The delegate keeps their own duties and receives these additional responsibilities.",
    )
    delegate = forms.ModelChoiceField(
        queryset=User.objects.none(),
        label="Delegate to",
        empty_label="Select a staff member",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = Delegation
        fields = ("delegate", "responsibilities", "start_date", "end_date", "reason")
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "end_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "reason": forms.Textarea(attrs={
                "rows": 4,
                "class": "form-control",
                "placeholder": "Briefly explain why this delegation is needed (optional)",
            }),
        }

    def __init__(self, *args, delegator=None, **kwargs):
        self.delegator = delegator
        super().__init__(*args, **kwargs)
        qs = User.objects.filter(is_active=True).order_by("first_name", "last_name", "username")
        if delegator is not None:
            qs = qs.exclude(pk=delegator.pk)
        self.fields["delegate"].queryset = qs

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start_date")
        end = cleaned.get("end_date")
        if start and start < timezone.localdate():
            self.add_error("start_date", "The start date cannot be in the past.")
        if start and end and end < start:
            self.add_error("end_date", "The end date cannot be before the start date.")
        if self.delegator and Delegation.objects.filter(
            delegator=self.delegator,
        ).exclude(status=Delegation.REVOKED).exists():
            self.add_error(
                None,
                "You already have a delegation that must be revoked before creating another.",
            )
        delegate = cleaned.get("delegate")
        if delegate and Delegation.objects.filter(
            delegate=delegate,
        ).exclude(status=Delegation.REVOKED).exists():
            self.add_error(
                "delegate",
                "This staff member already has a delegation that must be revoked first.",
            )
        for responsibility in cleaned.get("responsibilities", []):
            if not has_base_responsibility(self.delegator, responsibility):
                self.add_error(
                    "responsibilities",
                    f"You do not have a recognized {responsibility} responsibility to delegate.",
                )
        return cleaned

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.delegator = self.delegator
        obj.responsibilities = list(self.cleaned_data["responsibilities"])
        if commit:
            obj.full_clean()
            obj.save()
        return obj
