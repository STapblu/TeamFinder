from django.contrib import admin
from django.urls import path, include
import projects.views as projects_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", projects_views.redirect_to_projects, name="root_redirect"),
    path("projects/", include("projects.urls", namespace="projects")),
    path(
        "users/",
        include(
            (
                [
                    path("list/", projects_views.users_list, name="users_list"),
                    path(
                        "<int:user_id>/",
                        projects_views.user_details,
                        name="user_details",
                    ),
                    path("register/", projects_views.register, name="register"),
                    path("login/", projects_views.login_view, name="login"),
                    path("logout/", projects_views.logout_view, name="logout"),
                    path(
                        "edit-profile/",
                        projects_views.edit_profile,
                        name="edit_profile",
                    ),
                    path(
                        "change-password/",
                        projects_views.change_password,
                        name="change_password",
                    ),
                ],
                "users",
            )
        ),
    ),
    path("", include("projects.urls", namespace="projects")),
]
