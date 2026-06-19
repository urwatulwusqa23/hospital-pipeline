from django.contrib import admin
from django.urls import path
from analytics import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.dashboard, name="dashboard"),
]

admin.site.site_header = "Hospital Pipeline Admin"
admin.site.site_title  = "Hospital Admin"
admin.site.index_title = "Pipeline Management"
