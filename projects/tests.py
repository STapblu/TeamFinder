from http import HTTPStatus  # type:ignore
from django.contrib.auth import get_user_model  # type:ignore
from django.test import TestCase  # type:ignore
from django.urls import reverse  # type:ignore

from projects.models import Project, Skill

User = get_user_model()

TEST_PASSWORD = "strongpassword123"

REGISTER_EMAIL = "ivan@example.com"
LOGIN_EMAIL = "user@example.com"
AVATAR_EMAIL = "avatar@example.com"
OWNER_EMAIL = "owner@example.com"
OTHER_EMAIL = "other@example.com"
THIRD_EMAIL = "third@example.com"

FILTERED_PROJECT_NAME = "Filtered Project"
FILTERED_PROJECT_DESCRIPTION = "Описание"
OPEN_STATUS = "open"
CLOSED_STATUS = "closed"


class UserAuthTests(TestCase):
    """Тесты аутентификации пользователей"""

    def test_login_with_email_works(self):
        """Вход по email работает"""
        user = User.objects.create_user(
            email=LOGIN_EMAIL,
            password=TEST_PASSWORD,
            name="Тест",
            surname="Пользователь",
            phone="+79991234567",
        )

        response = self.client.post(
            reverse("users:login"),
            data={
                "email": LOGIN_EMAIL,
                "password": TEST_PASSWORD,
            },
        )

        self.assertEqual(response.status_code, HTTPStatus.FOUND)
        self.assertRedirects(response, reverse("projects:project_list"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_edit_profile_requires_authentication(self):
        """Редактирование профиля требует авторизации"""
        response = self.client.get(reverse("users:edit_profile"))
        self.assertEqual(response.status_code, HTTPStatus.FOUND)
        self.assertIn("/users/login/", response.url)

    def test_avatar_is_generated_for_user_without_uploaded_avatar(self):
        """Аватар генерируется автоматически, если не загружен"""
        user = User.objects.create_user(
            email=AVATAR_EMAIL,
            password=TEST_PASSWORD,
            name="Анна",
            surname="Петрова",
            phone="+79991234567",
        )

        self.assertTrue(user.avatar)
        self.assertTrue(user.avatar.name.endswith('.png'))


class UserListTests(TestCase):
    """Тесты страницы участников"""

    def setUp(self):
        self.owner = User.objects.create_user(
            email=OWNER_EMAIL,
            password=TEST_PASSWORD,
            name="Олег",
            surname="Владелец",
            phone="+79991112233",
        )
        self.other = User.objects.create_user(
            email=OTHER_EMAIL,
            password=TEST_PASSWORD,
            name="Ирина",
            surname="Участник",
            phone="+79994445566",
        )
        self.third = User.objects.create_user(
            email=THIRD_EMAIL,
            password=TEST_PASSWORD,
            name="Сергей",
            surname="Автор",
            phone="+79997778899",
        )

        self.project = Project.objects.create(
            owner=self.third,
            name=FILTERED_PROJECT_NAME,
            description=FILTERED_PROJECT_DESCRIPTION,
            status=OPEN_STATUS,
        )
        self.project.participants.add(self.third)

    def test_users_list_page_is_available(self):
        """Страница участников доступна"""
        response = self.client.get(reverse("users:users_list"))
        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.assertIn("page_obj", response.context)

    def test_users_list_shows_all_users(self):
        """Список показывает всех пользователей"""
        response = self.client.get(reverse("users:users_list"))
        users_in_context = list(response.context["page_obj"].object_list)
        self.assertIn(self.owner, users_in_context)
        self.assertIn(self.other, users_in_context)


class ProjectTests(TestCase):
    """Тесты проектов"""

    def setUp(self):
        self.owner = User.objects.create_user(
            email=OWNER_EMAIL,
            password=TEST_PASSWORD,
            name="Олег",
            surname="Владелец",
            phone="+79991112233",
        )
        self.other = User.objects.create_user(
            email=OTHER_EMAIL,
            password=TEST_PASSWORD,
            name="Ирина",
            surname="Участник",
            phone="+79994445566",
        )
        self.project = Project.objects.create(
            owner=self.owner,
            name="Demo Project",
            description="Описание проекта",
            status=OPEN_STATUS,
        )
        self.project.participants.add(self.owner)

    def test_project_list_page_is_available(self):
        """Страница проектов доступна"""
        response = self.client.get(reverse("projects:project_list"))
        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.assertIn("page_obj", response.context)

    def test_authenticated_user_can_create_project(self):
        """Авторизованный пользователь может создать проект"""
        self.client.login(email=OWNER_EMAIL, password=TEST_PASSWORD)

        response = self.client.post(
            reverse("projects:create_project"),
            data={
                "name": "New Project",
                "description": "Новый проект",
                "github_url": "https://github.com/example/new",
                "status": OPEN_STATUS,
            },
        )

        self.assertEqual(response.status_code, HTTPStatus.FOUND)
        self.assertTrue(Project.objects.filter(name="New Project").exists())

        project = Project.objects.get(name="New Project")
        self.assertEqual(project.owner, self.owner)
        self.assertTrue(project.participants.filter(pk=self.owner.pk).exists())

    def test_guest_cannot_create_project(self):
        """Гость не может создать проект (редирект на логин)"""
        response = self.client.get(reverse("projects:create_project"))
        self.assertEqual(response.status_code, HTTPStatus.FOUND)
        self.assertIn("/users/login/", response.url)

    def test_only_owner_can_edit_project(self):
        """Только владелец может редактировать проект"""
        self.client.login(email=OTHER_EMAIL, password=TEST_PASSWORD)

        response = self.client.post(
            reverse("projects:edit_project", kwargs={
                    "project_id": self.project.pk}),
            data={
                "name": "Updated Name",
                "description": "Обновлено",
                "github_url": "https://github.com/example/demo",
                "status": OPEN_STATUS,
            },
        )

        self.assertEqual(response.status_code, HTTPStatus.FOUND)
        self.project.refresh_from_db()
        self.assertNotEqual(self.project.name, "Updated Name")

    def test_owner_can_complete_project(self):
        """Владелец может завершить проект (AJAX)"""
        self.client.login(email=OWNER_EMAIL, password=TEST_PASSWORD)

        response = self.client.post(
            reverse("projects:complete_project", kwargs={
                    "project_id": self.project.pk}),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )

        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, CLOSED_STATUS)

    def test_non_owner_cannot_complete_project(self):
        """Не владелец не может завершить проект"""
        self.client.login(email=OTHER_EMAIL, password=TEST_PASSWORD)

        response = self.client.post(
            reverse("projects:complete_project", kwargs={
                    "project_id": self.project.pk}),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )

        self.assertEqual(response.status_code, HTTPStatus.FORBIDDEN)
        self.project.refresh_from_db()
        self.assertEqual(self.project.status, OPEN_STATUS)

    def test_user_can_toggle_participation(self):
        """Пользователь может переключить участие в проекте (AJAX)"""
        self.client.login(email=OTHER_EMAIL, password=TEST_PASSWORD)

        response = self.client.post(
            reverse("projects:toggle_participate", kwargs={
                    "project_id": self.project.pk}),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )

        self.assertEqual(response.status_code, HTTPStatus.OK)
        self.assertTrue(self.project.participants.filter(
            pk=self.other.pk).exists())

        response = self.client.post(
            reverse("projects:toggle_participate", kwargs={
                    "project_id": self.project.pk}),
            HTTP_X_REQUESTED_WITH='XMLHttpRequest'
        )
        self.assertFalse(self.project.participants.filter(
            pk=self.other.pk).exists())

    def test_favorite_projects_page_shows_only_user_favorites(self):
        """Страница избранного показывает только избранные проекты пользователя"""
        other_project = Project.objects.create(
            owner=self.other,
            name="Other Project",
            description="Описание другого проекта",
            status=OPEN_STATUS,
        )
        other_project.participants.add(self.other)

        self.other.favorites.add(self.project)
        self.client.login(email=OTHER_EMAIL, password=TEST_PASSWORD)

        response = self.client.get(reverse("projects:favorite_projects"))

        self.assertEqual(response.status_code, HTTPStatus.OK)
        projects = response.context["projects"]
        self.assertIn(self.project, projects)
        self.assertNotIn(other_project, projects)

    def test_project_filter_by_skill(self):
        """Фильтрация проектов по навыку работает"""
        skill = Skill.objects.create(name="Python")
        self.project.skills.add(skill)

        response = self.client.get(
            reverse("projects:project_list"), {"skill": "Python"})

        self.assertEqual(response.status_code, HTTPStatus.OK)
        projects = list(response.context["page_obj"].object_list)
        self.assertIn(self.project, projects)

        response = self.client.get(reverse("projects:project_list"), {
                                   "skill": "NonExistent"})
        projects = list(response.context["page_obj"].object_list)
        self.assertNotIn(self.project, projects)
