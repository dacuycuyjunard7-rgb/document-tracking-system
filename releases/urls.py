from django.urls import path
from . import views

urlpatterns = [
    path("releases/", views.releases_home, name="releases"),
    path("releases/new/<int:doc_pk>/", views.release_form, name="release_form"),
    path("releases/done/<int:doc_pk>/", views.release_confirmation, name="release_confirmation"),
    path("releases/<int:pk>/acknowledge/", views.acknowledge, name="release_acknowledge"),
    path("releases/complete/<int:doc_pk>/", views.complete, name="document_complete"),
    path("releases/archive/<int:doc_pk>/", views.archive, name="document_archive"),
]
