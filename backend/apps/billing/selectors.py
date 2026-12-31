from apps.billing.models import PlatformFeeSettings


def get_fee_settings() -> PlatformFeeSettings:
    """Falls back to the model's own field defaults (unsaved) if no row exists yet,
    e.g. right after a `TransactionTestCase`-style flush wipes the migration-seeded
    row. Real deployments get a persisted, admin-editable row from the migration."""
    settings_row = PlatformFeeSettings.objects.order_by("created_at").first()
    return settings_row if settings_row is not None else PlatformFeeSettings()
