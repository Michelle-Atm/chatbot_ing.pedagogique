from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Compte local auquel pourront être reliés les futurs profils étudiants."""
