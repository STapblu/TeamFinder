from django.urls import path
from . import views

app_name = "projects"

urlpatterns = [
    # path('', views.redirect_to_projects, name='redirect'),
    path("list/", views.project_list, name="project_list"),
    path("create-project/", views.create_project, name="create_project"),
    path("<int:project_id>/", views.project_details, name="project_details"),
    path("<int:project_id>/edit/", views.edit_project, name="edit_project"),
    path("skills/", views.skills_autocomplete, name="skills_autocomplete"),
    path("<int:project_id>/skills/add/", views.add_skill, name="add_skill"),
    path(
        "<int:project_id>/skills/<int:skill_id>/remove/",
        views.remove_skill,
        name="remove_skill",
    ),
    path("<int:project_id>/complete/",
         views.complete_project, name="complete_project"),
    path('favorites/', views.favorite_projects, name='favorite_projects'),
    path(
        "<int:project_id>/toggle-participate/",
        views.toggle_participate,
        name="toggle_participate",
    ),
]