from django.urls import path

from . import views, portable_views

urlpatterns = [
    path("health/", views.health, name="health"),
    path("credentials/", views.CredentialListView.as_view(), name="credential-list"),
    path("credentials/stats/", views.credential_stats, name="credential-stats"),
    path("credentials/<str:identifier>/", views.credential_detail, name="credential-detail"),
    path("credentials/<str:identifier>/revoke/", views.revoke_credential, name="credential-revoke"),
    path("credentials/<str:identifier>/certificate/", views.certificate_download, name="credential-certificate"),
    path("verify/<str:identifier>/", views.verify_credential, name="credential-verify"),
    path("verify/<str:identifier>/history/", views.registry_history, name="registry-history"),
    path("verify/compare/upload/", portable_views.compare_upload, name="verify-upload"),
    path("shares/", portable_views.create_share, name="share-create"),
    path("shares/<str:token>/", portable_views.read_share, name="share-read"),
    path("shares/<str:token>/revoke/", portable_views.revoke_share, name="share-revoke"),
    path("profiles/", views.profiles, name="profile-list"),
    path("qualifications/", views.qualifications, name="qualification-list"),
    path("qualifications/graph/", views.qualification_graph, name="qualification-graph"),
    path("qualifications/compare/", views.compare_qualifications, name="qualification-compare"),
    path("qualifications/<int:qualification_id>/explain/", views.explain_qualification, name="qualification-explain"),
    path("opportunities/", views.OpportunityListView.as_view(), name="opportunity-list"),
    path("eligibility/evaluate/", views.evaluate_eligibility, name="evaluate-eligibility"),
    path("eligibility/assessments/<int:assessment_id>/report/", views.assessment_report, name="assessment-report"),
]

