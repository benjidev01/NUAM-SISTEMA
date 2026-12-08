from django.urls import path
from core import api

urlpatterns = [
    path('api/session/', api.session_view),
    path('api/login/', api.login_view),
    path('api/logout/', api.logout_view),
    path('api/qualifications/', api.qualifications),
    path('api/qualifications/<uuid:record_id>/', api.qualification_detail),
    path('api/qualifications/<uuid:record_id>/delete/', api.qualification_delete),
    path('api/calculate/', api.calculate_view),
    path('api/audit/', api.audit_view),
    path('api/imports/preview/', api.import_preview),
    path('api/imports/<uuid:batch_id>/confirm/', api.import_confirm),
    path('api/imports/<uuid:batch_id>/original/', api.import_original),
]
