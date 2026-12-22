import django.contrib.postgres.indexes
import django.contrib.postgres.search
from django.contrib.postgres.operations import TrigramExtension
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('events', '0001_initial'),
    ]

    operations = [
        TrigramExtension(),
        migrations.AddField(
            model_name='event',
            name='description',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='event',
            name='category',
            field=models.CharField(
                choices=[
                    ('concert', 'Concert'),
                    ('theater', 'Theater'),
                    ('sports', 'Sports'),
                    ('conference', 'Conference'),
                    ('festival', 'Festival'),
                    ('other', 'Other'),
                ],
                default='other',
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name='event',
            name='search_vector',
            field=django.contrib.postgres.search.SearchVectorField(blank=True, editable=False, null=True),
        ),
        migrations.AddIndex(
            model_name='event',
            index=django.contrib.postgres.indexes.GinIndex(fields=['search_vector'], name='event_search_vector_gin'),
        ),
        migrations.AddIndex(
            model_name='event',
            index=django.contrib.postgres.indexes.GinIndex(
                fields=['name'], name='event_name_trgm_gin', opclasses=['gin_trgm_ops']
            ),
        ),
        migrations.RunSQL(
            sql="""
                CREATE TRIGGER events_event_search_vector_trigger
                BEFORE INSERT OR UPDATE OF name, description ON events_event
                FOR EACH ROW EXECUTE FUNCTION
                tsvector_update_trigger(search_vector, 'pg_catalog.english', name, description);

                UPDATE events_event
                SET search_vector = to_tsvector('pg_catalog.english', coalesce(name, '') || ' ' || coalesce(description, ''));
            """,
            reverse_sql="""
                DROP TRIGGER IF EXISTS events_event_search_vector_trigger ON events_event;
            """,
        ),
    ]
