from django.contrib import admin
from .models import PipelineRun


@admin.register(PipelineRun)
class PipelineRunAdmin(admin.ModelAdmin):
    list_display  = ("run_date", "status", "patient_count", "admission_count",
                     "diagnosis_count", "duration_sec")
    list_filter   = ("status",)
    readonly_fields = ("run_date", "patient_count", "admission_count",
                       "diagnosis_count", "duration_sec", "error_message")
    ordering      = ("-run_date",)

    def has_add_permission(self, request):
        return False
