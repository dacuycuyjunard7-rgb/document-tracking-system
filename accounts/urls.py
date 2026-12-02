from django.urls import path

from core.crud import crud_urls
from . import views
from .forms import UserEditForm
from .models import Role, User

# the custom create view is listed FIRST so it wins over the generic one (it must set a password)
urlpatterns = [
    path("users/new/", views.user_create, name="users_create"),
    path("users/<int:pk>/reset-password/", views.user_reset_password, name="users_reset"),
    path("users/<int:pk>/unlock/", views.user_unlock, name="users_unlock"),
] + crud_urls(
    "users", User, "Users",
    columns=[("Username", "username"), ("Name", "get_full_name"), ("Role", "role"),
             ("Department", "department"), ("Active", "is_active"), ("Locked", "is_locked")],
    roles=(), form_class=UserEditForm, search_fields=("username", "first_name", "last_name", "email"),
    extra_actions=(("Reset password", "users_reset", "get"), ("Unlock", "users_unlock", "post")),
) + crud_urls("roles", Role, "Roles", columns=[("Name", "name"), ("Description", "description"), ("Active", "is_active")],
              roles=(), fields=["name", "description", "is_active"])
