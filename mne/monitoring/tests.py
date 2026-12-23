from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import DataEntry, Indicator, IndicatorAnnualTarget, Output, StrategicObjective


class MonitoringDataFlowTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username="meal-test-admin", email="meal-test@example.com", password="test-password"
        )
        so = StrategicObjective.objects.create(code="SO TEST", title="Test objective")
        output = Output.objects.create(code="T.1", title="Test output", so=so)
        self.indicator = Indicator.objects.create(code="T.1.1", name="Test indicator", output=output, target=100)
        IndicatorAnnualTarget.objects.create(indicator=self.indicator, year=2030, target=40)

    def test_annual_targets_are_stored_separately_from_total(self):
        self.assertEqual(self.indicator.target, 100)
        self.assertEqual(self.indicator.annual_targets.get(year=2030).target, 40)

    def test_data_entry_post_persists_for_selected_indicator_and_year(self):
        self.client.force_login(self.user)
        self.client.get(reverse("monitoring:hierarchy"))
        entry_form = self.client.get(reverse("monitoring:entry_form", args=[self.indicator.pk]))
        self.assertContains(
            entry_form,
            reverse("monitoring:entry_form", args=[self.indicator.pk]),
        )
        response = self.client.post(
            reverse("monitoring:entry_form", args=[self.indicator.pk]),
            {
                "indicator": self.indicator.pk,
                "year": 2030,
                "month": 1,
                "sex": "M",
                "status": "National",
                "pwd": 0,
                "pwd_nationals": 0,
                "pwd_refugees": 0,
                "pwd_national_males": 0,
                "pwd_refugee_males": 0,
                "pwd_national_females": 0,
                "pwd_refugee_females": 0,
                "enterprise_type": "Other",
                "no_male": 1,
                "no_female": 0,
                "no_of_group_members": 1,
                "value": 12,
            },
        )
        self.assertRedirects(response, reverse("monitoring:data_entry_list"))
        self.assertTrue(DataEntry.objects.filter(indicator=self.indicator, year=2030, value=12).exists())

    def test_entry_list_uses_target_for_entry_year(self):
        IndicatorAnnualTarget.objects.create(indicator=self.indicator, year=2031, target=60)
        DataEntry.objects.create(indicator=self.indicator, year=2031, value=5)
        self.client.force_login(self.user)
        response = self.client.get(reverse("monitoring:data_entry_list"))
        self.assertContains(response, "60")
        self.assertNotContains(response, "100")
