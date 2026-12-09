from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("credentials", "0002_demoissuerkey")]

    operations = [
        migrations.AddField(
            model_name="institution",
            name="is_demo",
            field=models.BooleanField(default=True),
        ),
    ]
