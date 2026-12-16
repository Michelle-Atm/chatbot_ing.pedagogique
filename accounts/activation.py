import logging
from smtplib import SMTPException
from uuid import uuid4

from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.db.models.functions import Lower
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .models import User

logger = logging.getLogger(__name__)


class ActivationTokenGenerator(PasswordResetTokenGenerator):
    key_salt = "accounts.activation.ActivationTokenGenerator"

    def _make_hash_value(self, user, timestamp):
        password_state = super()._make_hash_value(user, timestamp)
        return f"{password_state}|{user.activation_pending}|{user.is_active}"


activation_token = ActivationTokenGenerator()


def eligible_account(email):
    return User.objects.alias(email_lower=Lower("email")).filter(email_lower=email)


def register_pending_account(email):
    if eligible_account(email).exists():
        return None
    try:
        with transaction.atomic():
            return User.objects.create_user(
                username=uuid4().hex,
                email=email,
                is_active=False,
                activation_pending=True,
            )
    except IntegrityError:
        if eligible_account(email).exists():
            return None
        raise


def send_activation(request, user):
    path = reverse(
        "accounts:activate",
        kwargs={
            "uidb64": urlsafe_base64_encode(force_bytes(user.pk)),
            "token": activation_token.make_token(user),
        },
    )
    body = render_to_string(
        "accounts/activation_email.txt",
        {"activation_url": request.build_absolute_uri(path)},
    )
    try:
        send_mail(
            "Activez votre compte Conseiller UE UTBM",
            body,
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
        )
    except (OSError, SMTPException):
        logger.warning("Échec d’envoi du message d’activation (compte %s).", user.pk)
