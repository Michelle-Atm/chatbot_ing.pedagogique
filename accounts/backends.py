from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models.functions import Lower


class EmailBackend(ModelBackend):
    """Accepte l'adresse e-mail et conserve les identifiants historiques de l'admin."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        if not username or "@" not in username or password is None:
            return super().authenticate(request, username, password, **kwargs)

        user_model = get_user_model()
        try:
            user = user_model.objects.alias(email_lower=Lower("email")).get(
                email_lower=username.lower()
            )
        except user_model.DoesNotExist:
            # L'administration peut contenir un ancien identifiant avec un @.
            legacy_user = super().authenticate(request, username, password, **kwargs)
            return legacy_user if legacy_user and legacy_user.is_staff else None

        if (
            user.check_password(password)
            and self.user_can_authenticate(user)
            and (user.is_staff or user.email_verified_at is not None)
        ):
            return user
        return None
