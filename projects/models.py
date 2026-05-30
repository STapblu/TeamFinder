import random
from io import BytesIO
from django.core.files.base import ContentFile
from django.contrib.auth.models import (
    BaseUserManager,
    AbstractBaseUser,
    PermissionsMixin,
)
from django.db import models
from PIL import Image, ImageDraw, ImageFont


class UserManager(BaseUserManager):
    def create_user(
        self, email, name, surname, phone, avatar=None, password=None, **extra_fields
    ):
        if not email:
            raise ValueError("Users must have an email address")
        if not name:
            raise ValueError("Users must have a name")
        if not surname:
            raise ValueError("Users must have a surname")
        if not phone:
            raise ValueError("Users must have a phone number")

        email = self.normalize_email(email)
        user = self.model(
            email=email,
            name=name,
            surname=surname,
            avatar=avatar,
            phone=phone,
            **extra_fields,
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(
        self, email, name, surname, phone, avatar=None, password=None, **extra_fields
    ):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(
            email, name, surname, avatar, phone, password=password, **extra_fields
        )


def generate_avatar(name):
    """Generate avatar with first letter of name on a colored background."""
    colors = [
        (66, 133, 244),
        (234, 67, 53),
        (251, 188, 5),
        (52, 168, 83),
        (155, 89, 182),
        (46, 204, 113),
        (52, 152, 219),
        (230, 126, 34),
        (231, 76, 60),
        (149, 165, 166),
        (52, 73, 94),
        (155, 197, 67),
        (243, 156, 18),
        (211, 84, 0),
        (192, 57, 43),
        (39, 174, 96),
        (41, 128, 185),
        (142, 68, 173),
        (44, 62, 80),
        (127, 140, 141),
    ]

    first_letter = name[0].upper() if name else "?"
    size = 200
    img = Image.new("RGB", (size, size), color=random.choice(colors))
    draw = ImageDraw.Draw(img)

    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 80
        )
    except OSError:
        try:
            font = ImageFont.truetype(
                "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", 80)
        except OSError:
            font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), first_letter, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    x = (size - text_width) // 2
    y = (size - text_height) // 2
    draw.text((x, y), first_letter, fill=(255, 255, 255), font=font)

    buffer = BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return ContentFile(buffer.getvalue(), name=f"avatar_{first_letter}.png")


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True, verbose_name="Email")
    name = models.CharField(max_length=124, verbose_name="Name")
    surname = models.CharField(max_length=124, verbose_name="Surname")
    avatar = models.ImageField(upload_to="avatars/", verbose_name="Avatar")
    phone = models.CharField(max_length=12, verbose_name="Phone")
    github_url = models.URLField(
        blank=True, null=True, verbose_name="Github URL")
    about = models.TextField(blank=True, max_length=256, verbose_name="About")
    is_active = models.BooleanField(default=True, verbose_name="Active")
    is_staff = models.BooleanField(default=False, verbose_name="Staff")
    favorites = models.ManyToManyField(
        'Project',
        blank=True,
        related_name='favorited_by',
        verbose_name='Избранные проекты'
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["name", "surname", "avatar", "phone"]

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"

    def save(self, *args, **kwargs):
        if not self.pk and not self.avatar:
            self.avatar = generate_avatar(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.surname} {self.name}"


class Skill(models.Model):
    name = models.CharField(max_length=124, verbose_name="Skill name")

    class Meta:
        verbose_name = "Skill"
        verbose_name_plural = "Skills"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Project(models.Model):
    STATUS_CHOICES = [
        ("open", "Открыт"),
        ("closed", "Закрыт"),
    ]

    name = models.CharField(max_length=200, verbose_name="Project name")
    description = models.TextField(blank=True, verbose_name="Description")
    owner = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="owned_projects",
        verbose_name="Owner",
    )
    created_at = models.DateTimeField(
        auto_now_add=True, verbose_name="Created at")
    github_url = models.URLField(
        blank=True, null=True, verbose_name="Github URL")
    status = models.CharField(
        max_length=6, choices=STATUS_CHOICES, verbose_name="Status"
    )
    participants = models.ManyToManyField(
        User,
        blank=True,
        related_name="participated_projects",
        verbose_name="Participants",
    )
    skills = models.ManyToManyField(
        Skill, blank=True, related_name="projects", verbose_name="Skills"
    )

    class Meta:
        verbose_name = "Project"
        verbose_name_plural = "Projects"
        ordering = ["-created_at"]

    def __str__(self):
        return self.name
