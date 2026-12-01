from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0010_activityconceptnote"),
    ]

    operations = [
        migrations.AddField(
            model_name="organizationsettings",
            name="logo",
            field=models.ImageField(blank=True, upload_to="logos/"),
        ),
    ]
