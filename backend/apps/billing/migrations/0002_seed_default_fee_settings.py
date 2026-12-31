from django.db import migrations


def seed_default_settings(apps, schema_editor):
    PlatformFeeSettings = apps.get_model("billing", "PlatformFeeSettings")
    if not PlatformFeeSettings.objects.exists():
        PlatformFeeSettings.objects.create()


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("billing", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_default_settings, noop),
    ]
