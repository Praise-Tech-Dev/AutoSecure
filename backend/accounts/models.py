from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models


class CustomUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('role', User.ROLE_ADMIN)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    ROLE_ADMIN = 'Admin'
    ROLE_SECURITY = 'Security Personnel'

    ROLE_CHOICES = [
        (ROLE_ADMIN, 'Admin'),
        (ROLE_SECURITY, 'Security Personnel'),
    ]

    role = models.CharField(max_length=32, choices=ROLE_CHOICES, default=ROLE_SECURITY)

    objects = CustomUserManager()

    def __str__(self):
        return f"{self.username} ({self.role})"
