from django.db import migrations


def add_templates(apps, schema_editor):
    template = apps.get_model("credentials", "CredentialTemplate")
    for key, name, description in (
        ("folio", "Folio", "A warm paper certificate with an editorial spine."),
        ("nocturne", "Nocturne", "A dark framed certificate with rose accents."),
    ):
        template.objects.using(schema_editor.connection.alias).update_or_create(
            key=key,
            defaults={"name": name, "description": description, "is_active": True},
        )


class Migration(migrations.Migration):
    dependencies = [("credentials", "0004_verificationshare")]

    operations = [migrations.RunPython(add_templates, migrations.RunPython.noop)]
