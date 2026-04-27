from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = 'admin', 'Admin'
        COACH = 'coach', 'Coach'

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.COACH)

    def __str__(self):
        full_name = self.get_full_name().strip()
        return full_name or self.username

    @property
    def is_admin(self):
        return self.is_superuser or self.role == self.Role.ADMIN
