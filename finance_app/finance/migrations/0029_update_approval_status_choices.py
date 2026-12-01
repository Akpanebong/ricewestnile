from django.db import migrations, models


APPROVAL_STATUS_CHOICES = [
    ("draft", "Draft"),
    ("submitted", "Submitted"),
    ("finance_review", "Finance Review"),
    ("assets_review", "Assets Review"),
    ("operations_review", "Operations Review"),
    ("approved", "Approved"),
    ("disbursed", "Disbursed"),
    ("received", "Received"),
    ("paid", "Paid"),
    ("rejected", "Rejected"),
]


class Migration(migrations.Migration):

    dependencies = [
        ("finance", "0028_cash_requisition_disbursement_flow"),
    ]

    operations = [
        migrations.AlterField(
            model_name="cashrequisition",
            name="status",
            field=models.CharField(
                choices=APPROVAL_STATUS_CHOICES,
                default="draft",
                max_length=30,
            ),
        ),
        migrations.AlterField(
            model_name="adminexpensenote",
            name="status",
            field=models.CharField(
                choices=APPROVAL_STATUS_CHOICES,
                default="draft",
                max_length=30,
            ),
        ),
        migrations.AlterField(
            model_name="accountingform",
            name="status",
            field=models.CharField(
                choices=APPROVAL_STATUS_CHOICES,
                default="draft",
                max_length=30,
            ),
        ),
    ]
