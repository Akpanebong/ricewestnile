from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("monitoring", "0005_strategic_objective_indicator_code")]

    operations = [
        migrations.AddField(
            model_name="strategicobjectiveindicator",
            name="assumptions",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="strategicobjectiveindicator",
            name="means_of_verification",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="strategicobjectiveindicator",
            name="target",
            field=models.FloatField(blank=True, help_text="Total target value", null=True),
        ),
        migrations.AddField(
            model_name="indicator",
            name="assumptions",
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name="indicator",
            name="means_of_verification",
            field=models.TextField(blank=True),
        ),
        migrations.CreateModel(
            name="IndicatorAnnualTarget",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("year", models.PositiveIntegerField()),
                ("target", models.FloatField()),
                (
                    "indicator",
                    models.ForeignKey(
                        blank=True, null=True, on_delete=django.db.models.deletion.CASCADE,
                        related_name="annual_targets", to="monitoring.indicator",
                    ),
                ),
                (
                    "strategic_objective_indicator",
                    models.ForeignKey(
                        blank=True, null=True, on_delete=django.db.models.deletion.CASCADE,
                        related_name="annual_targets", to="monitoring.strategicobjectiveindicator",
                    ),
                ),
            ],
            options={"ordering": ["year"]},
        ),
        migrations.AddConstraint(
            model_name="indicatorannualtarget",
            constraint=models.CheckConstraint(
                condition=(
                    (models.Q(indicator__isnull=False) & models.Q(strategic_objective_indicator__isnull=True))
                    | (models.Q(indicator__isnull=True) & models.Q(strategic_objective_indicator__isnull=False))
                ),
                name="annual_target_exactly_one_indicator",
            ),
        ),
        migrations.AddConstraint(
            model_name="indicatorannualtarget",
            constraint=models.UniqueConstraint(
                fields=("indicator", "year"), name="unique_indicator_annual_target"
            ),
        ),
        migrations.AddConstraint(
            model_name="indicatorannualtarget",
            constraint=models.UniqueConstraint(
                fields=("strategic_objective_indicator", "year"),
                name="unique_so_indicator_annual_target",
            ),
        ),
    ]
