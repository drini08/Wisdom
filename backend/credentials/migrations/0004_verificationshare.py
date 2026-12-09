from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("credentials", "0003_institution_is_demo")]

    operations = [
        migrations.CreateModel(
            name="VerificationShare",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("token", models.CharField(max_length=64, unique=True)),
                ("revoke_hash", models.CharField(max_length=64)),
                ("tar_id", models.CharField(max_length=240)),
                ("expires_at", models.DateTimeField()),
                ("revoked_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
        ),
    ]
