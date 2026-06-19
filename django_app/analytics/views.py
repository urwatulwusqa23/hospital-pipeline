from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import render
from .models import PipelineRun


@staff_member_required(login_url="/admin/login/")
def dashboard(request):
    runs = PipelineRun.objects.all()[:10]
    last = runs[0] if runs else None
    context = {
        "runs": runs,
        "last_run": last,
        "total_runs": PipelineRun.objects.count(),
        "success_count": PipelineRun.objects.filter(status="success").count(),
        "failed_count":  PipelineRun.objects.filter(status="failed").count(),
    }
    return render(request, "analytics/dashboard.html", context)
