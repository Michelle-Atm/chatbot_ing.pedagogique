from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.db.models.functions import Lower


class User(AbstractUser):
    """Compte local pour un étudiant ou un membre de l'administration."""

    activation_pending = models.BooleanField(default=False, editable=False)
    email_verified_at = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta(AbstractUser.Meta):
        constraints = [
            models.UniqueConstraint(
                Lower("email"),
                condition=~models.Q(email=""),
                name="accounts_user_unique_nonempty_email",
            )
        ]


class StudentProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    filiere = models.CharField("Filière actuelle", max_length=120, blank=True)
    diplome_origine = models.CharField("Diplôme ou formation d’origine", max_length=120, blank=True)
    semestre = models.CharField("Semestre actuel", max_length=32, blank=True)
    acquis = models.TextField("Acquis et UE déjà validées", max_length=600, blank=True)
    competences = models.TextField("Compétences", max_length=600, blank=True)
    interets = models.TextField("Centres d’intérêt", max_length=600, blank=True)
    projet_metier = models.TextField("Projet professionnel", max_length=600, blank=True)
    preferences = models.TextField("Préférences", max_length=600, blank=True)
