from django.db import models


class PipelineRun(models.Model):
    class Status(models.TextChoices):
        SUCCESS = "success", "Success"
        FAILED  = "failed",  "Failed"
        RUNNING = "running", "Running"

    run_date        = models.DateTimeField(auto_now_add=True)
    status          = models.CharField(max_length=10, choices=Status.choices, default=Status.RUNNING)
    patient_count   = models.IntegerField(default=0)
    admission_count = models.IntegerField(default=0)
    diagnosis_count = models.IntegerField(default=0)
    duration_sec    = models.FloatField(null=True, blank=True)
    error_message   = models.TextField(blank=True)

    class Meta:
        ordering = ["-run_date"]
        verbose_name     = "Pipeline Run"
        verbose_name_plural = "Pipeline Runs"

    def __str__(self):
        return f"{self.run_date:%Y-%m-%d %H:%M} — {self.get_status_display()}"
