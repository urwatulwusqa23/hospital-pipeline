from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="PipelineRun",
            fields=[
                ("id",              models.BigAutoField(auto_created=True, primary_key=True)),
                ("run_date",        models.DateTimeField(auto_now_add=True)),
                ("status",          models.CharField(
                    choices=[("success", "Success"), ("failed", "Failed"), ("running", "Running")],
                    default="running", max_length=10,
                )),
                ("patient_count",   models.IntegerField(default=0)),
                ("admission_count", models.IntegerField(default=0)),
                ("diagnosis_count", models.IntegerField(default=0)),
                ("duration_sec",    models.FloatField(blank=True, null=True)),
                ("error_message",   models.TextField(blank=True)),
            ],
            options={"ordering": ["-run_date"], "verbose_name": "Pipeline Run",
                     "verbose_name_plural": "Pipeline Runs"},
        ),
    ]
