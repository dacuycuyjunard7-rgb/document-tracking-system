from django.urls import path
from . import views

urlpatterns = [
    path("routing/", views.routing_home, name="routing"),
    path("routing/new/<int:doc_pk>/", views.route_form, name="route_form"),
    path("routing/<int:pk>/receive/", views.receive, name="routing_receive"),
    path("routing/<int:pk>/return/", views.return_, name="routing_return"),
    path("routing/<int:pk>/reject/", views.reject, name="routing_reject"),
    path("routing/review/<int:doc_pk>/", views.review, name="routing_review"),
]
