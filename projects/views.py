from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login, logout
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from .models import Project, Skill, User
import json
from .forms import (
    RegisterForm,
    LoginForm,
    EditProfileForm,
    ChangePasswordForm,
    ProjectForm,
)


def redirect_to_projects(request):
    return redirect("projects:project_list")


@login_required
def favorite_projects(request):
    """Страница избранных проектов"""
    projects = request.user.favorites.all().order_by('-created_at')
    return render(request, 'projects/favorite_projects.html', {'projects': projects})


def project_list(request):
    skill_name = request.GET.get("skill")
    projects = Project.objects.all().order_by("-created_at")
    active_skill = None

    if skill_name:
        try:
            skill_obj = Skill.objects.get(name=skill_name)
            projects = projects.filter(skills=skill_obj)
            active_skill = skill_name
        except Skill.DoesNotExist:
            projects = Project.objects.none()
            pass

    all_skills = Skill.objects.all()

    paginator = Paginator(projects, 12)
    page_number = request.GET.get("page")
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)

    query_prefix = f"skill={active_skill}&" if active_skill else ""

    context = {
        "page_obj": page_obj,
        "all_skills": all_skills,
        "active_skill": active_skill,
        "query_prefix": query_prefix,
    }
    return render(request, "projects/project_list.html", context)


def users_list(request):
    users = User.objects.all().order_by("id")

    paginator = Paginator(users, 12)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "page_obj": page_obj,
        "query_prefix": "",
    }
    return render(request, "users/participants.html", context)


def user_details(request, user_id):
    user = get_object_or_404(User, id=user_id)
    return render(request, "users/user-details.html", {"user": user})


def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("users:login")
    else:
        form = RegisterForm()
    return render(request, "users/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("users:user_details", user_id=request.user.id)

    if request.method == "POST":
        form = LoginForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()  # ← Теперь работает!
            login(request, user)

            next_url = request.GET.get("next")
            return redirect(next_url) if next_url else redirect("projects:project_list")
        else:
            messages.error(request, "Неверный email или пароль")
    else:
        form = LoginForm(request)

    return render(request, "users/login.html", {"form": form})


@login_required
def edit_profile(request):
    if request.method == "POST":
        form = EditProfileForm(
            request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect("users:user_details", user_id=request.user.id)
    else:
        form = EditProfileForm(instance=request.user)
    return render(request, "users/edit_profile.html", {"form": form})


@login_required
def change_password(request):
    if request.method == "POST":
        form = ChangePasswordForm(request.POST, user=request.user)
        if form.is_valid():
            request.user.set_password(form.cleaned_data["new_password2"])
            request.user.save()
            return redirect("users:user_details", user_id=request.user.id)
    else:
        form = ChangePasswordForm(user=request.user)
    return render(request, "users/change_password.html", {"form": form})


def logout_view(request):
    logout(request)
    return redirect("projects:project_list")


@login_required
def create_project(request):
    if request.method == "POST":
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.owner = request.user
            project.save()
            project.participants.add(request.user)
            form.save_m2m()
            return redirect("projects:project_details", project_id=project.id)
    else:
        form = ProjectForm()
    return render(
        request, "projects/create-project.html", {
            "form": form, "is_edit": False}
    )


@require_POST
@login_required
def complete_project(request, project_id):
    project = get_object_or_404(Project, id=project_id)

    if project.owner != request.user:
        return JsonResponse(
            {"status": "error", "message": "Только владелец может завершить проект"},
            status=403,
        )

    project.status = "closed"
    project.save()

    return JsonResponse({"status": "ok"})


@login_required
def edit_project(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    if project.owner != request.user:
        return redirect("projects:project_details", project_id=project.id)

    if request.method == "POST":
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            return redirect("projects:project_details", project_id=project.id)
    else:
        form = ProjectForm(instance=project)
    return render(
        request, "projects/create-project.html", {
            "form": form, "is_edit": True}
    )


def project_details(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    return render(request, "projects/project-details.html", {"project": project})


def skills_autocomplete(request):
    q = request.GET.get("q", "")
    skills = Skill.objects.filter(name__istartswith=q).order_by("name")[:10]
    result = [{"id": skill.id, "name": skill.name} for skill in skills]
    return JsonResponse(result, safe=False)


@login_required
@require_POST
def add_skill(request, project_id):
    if request.method != "POST":
        return JsonResponse({"error": "Method not allowed"}, status=405)

    try:
        project = Project.objects.get(id=project_id)
    except Project.DoesNotExist:
        return JsonResponse({"error": "Project not found"}, status=404)

    # Проверка прав (только автор может добавлять)
    if project.owner != request.user:
        return JsonResponse({"error": "Permission denied"}, status=403)

    # Парсинг данных (поддержка JSON и form-data)
    if request.content_type == "application/json":
        data = json.loads(request.body)
    else:
        data = request.POST

    skill_id = data.get("skill_id")
    skill_name = data.get("name")

    created = False
    added = False
    final_skill_id = None

    if skill_id:
        # Добавление существующего навыка
        try:
            skill = Skill.objects.get(id=skill_id)
            final_skill_id = skill.id
            if skill not in project.skills.all():
                project.skills.add(skill)
                added = True
            else:
                added = False  # Уже есть
        except Skill.DoesNotExist:
            return JsonResponse({"error": "Skill not found"}, status=404)

    elif skill_name:
        # Создание нового или поиск существующего
        skill, created = Skill.objects.get_or_create(name=skill_name)
        final_skill_id = skill.id
        if skill not in project.skills.all():
            project.skills.add(skill)
            added = True
        else:
            added = False  # Уже есть

    else:
        return JsonResponse({"error": "skill_id or name required"}, status=400)

    return JsonResponse(
        {
            "skill_id": final_skill_id,
            "name": skill.name,
            "created": created,
            "added": added,
        }
    )


@login_required
def remove_skill(request, project_id, skill_id):
    project = get_object_or_404(Project, id=project_id)
    skill = get_object_or_404(Skill, id=skill_id)

    if project.owner != request.user:
        return JsonResponse({"error": "Permission denied"}, status=403)

    if skill in project.skills.all():
        project.skills.remove(skill)

    return JsonResponse({"success": True})


@require_POST
@login_required
def toggle_participate(request, project_id):
    project = get_object_or_404(Project, id=project_id)
    user = request.user
    if user in project.participants.all():
        project.participants.remove(user)
        is_participant = False
    else:
        project.participants.add(user)
        is_participant = True
    return JsonResponse({"status": "ok", "participant": is_participant})
