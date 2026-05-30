from django.contrib import admin
from .models import User, Project, Skill


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("id", "email", "name", "surname", "is_active")
    search_fields = ("email", "name", "surname")
    list_filter = ("is_active", "is_staff")


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "owner", "status")


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
