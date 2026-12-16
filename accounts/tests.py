import re
from datetime import timedelta
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.core import mail
from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings
from django.urls import Resolver404, resolve, reverse

from .activation import activation_token
from .models import StudentProfile


@override_settings(
    ACCOUNT_EMAIL_DOMAINS=("utbm.fr", "etu.utbm.fr"),
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class AccountFlowTests(TestCase):
    email = "camille.durand@etu.utbm.fr"
    password = "Un-Cap-sur-les-UE-2026!"
    replacement_password = "Mon-Cap-change-en-2027!"

    def account_url(self, name):
        return reverse(f"accounts:{name}")

    def signup(self, email=None):
        return self.client.post(self.account_url("signup"), {"email": email or self.email})

    def email_path(self, route, recipient=None):
        message = mail.outbox[-1]
        self.assertEqual(message.to, [recipient or self.email])
        links = re.findall(r"https?://[^\s<>]+", message.body)
        for link in links:
            path = urlsplit(link.rstrip(".,)")).path
            try:
                match = resolve(path)
            except Resolver404:
                continue
            if match.view_name == f"accounts:{route}":
                return path
        self.fail(f"Aucun lien vers accounts:{route} dans le courriel.")

    def account(self):
        return get_user_model().objects.get(email=self.email)

    def login(self, email=None, password=None, **options):
        return self.client.post(
            self.account_url("login"),
            {"username": email or self.email, "password": password or self.password},
            **options,
        )

    def activate(self, path=None, password=None):
        password = password or self.password
        return self.client.post(
            path or self.email_path("activate"),
            {"new_password1": password, "new_password2": password},
        )

    def create_verified_account(self):
        self.signup()
        self.activate()
        user = self.account()
        self.assertTrue(user.is_active)
        self.assertIsNotNone(user.email_verified_at)
        return user

    def test_signup_requires_an_exact_institutional_domain(self):
        for email in ("test@gmail.com", "test@etu.utbm.fr.example.net", "test@etuutbm.fr"):
            with self.subTest(email=email):
                response = self.signup(email)
                self.assertEqual(response.status_code, 200)
                self.assertFalse(get_user_model().objects.exists())
                self.assertEqual(len(mail.outbox), 0)

    def test_activation_rejects_weak_password_and_leaves_account_pending(self):
        self.signup()
        response = self.activate(password="12345678")
        self.assertEqual(response.status_code, 200)
        user = self.account()
        self.assertFalse(user.is_active)
        self.assertIsNone(user.email_verified_at)
        self.assertFalse(user.has_usable_password())

    def test_signup_normalizes_address_and_waits_for_explicit_activation(self):
        response = self.signup(self.email.upper())
        self.assertRedirects(response, self.account_url("activation_sent"))

        user = self.account()
        self.assertFalse(user.is_active)
        self.assertIsNone(user.email_verified_at)
        self.assertFalse(user.has_usable_password())
        self.assertFalse(user.is_staff)

        self.login(self.email.upper())
        self.assertNotIn("_auth_user_id", self.client.session)

        path = self.email_path("activate")
        self.assertEqual(self.client.get(path).status_code, 200)
        user.refresh_from_db()
        self.assertFalse(user.is_active)

        self.activate(path)
        user.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertIsNotNone(user.email_verified_at)
        self.assertTrue(user.check_password(self.password))
        self.assertNotEqual(user.password, self.password)

        self.assertRedirects(self.login(self.email.upper()), self.account_url("profile"))
        self.assertEqual(self.client.session["_auth_user_id"], str(user.pk))

    def test_login_accepts_same_address_length_as_signup(self):
        domain = f"{'a' * 48}.{'b' * 48}.{'c' * 48}.utbm.fr"
        email = f"camille@{domain}"
        with self.settings(ACCOUNT_EMAIL_DOMAINS=(domain,)):
            self.assertRedirects(self.signup(email), self.account_url("activation_sent"))
            self.activate(self.email_path("activate", email))
            login_page = self.client.get(self.account_url("login"))
            self.assertEqual(login_page.context["form"].fields["username"].widget.attrs["maxlength"], 254)
            self.assertRedirects(self.login(email), self.account_url("profile"))

    def test_duplicate_address_keeps_original_credentials(self):
        user = self.create_verified_account()
        response = self.signup(self.email.upper())
        self.assertLess(response.status_code, 400)
        self.assertEqual(get_user_model().objects.count(), 1)
        user.refresh_from_db()
        self.assertTrue(user.check_password(self.password))
        self.assertTrue(user.is_active)

    def test_modified_activation_token_does_not_activate_account(self):
        self.signup()
        path = self.email_path("activate")
        arguments = resolve(path).kwargs
        token = arguments["token"]
        arguments["token"] = ("a" if token[0] != "a" else "b") + token[1:]
        forged_path = reverse("accounts:activate", kwargs=arguments)
        self.activate(forged_path)
        self.assertFalse(self.account().is_active)
        self.assertIsNone(self.account().email_verified_at)

    @override_settings(PASSWORD_RESET_TIMEOUT=60)
    def test_expired_activation_link_does_not_activate_account(self):
        self.signup()
        path = self.email_path("activate")
        after_expiration = activation_token._now() + timedelta(minutes=2)
        with patch.object(activation_token, "_now", return_value=after_expiration):
            response = self.activate(path)
        self.assertEqual(response.status_code, 400)
        self.assertFalse(self.account().is_active)

    def test_activation_link_is_single_use_and_cannot_unblock_account(self):
        self.signup()
        path = self.email_path("activate")
        self.activate(path)
        user = self.account()
        verified_at = user.email_verified_at
        self.assertIsNotNone(verified_at)

        user.is_active = False
        user.save(update_fields=["is_active"])
        self.activate(path)
        self.login()

        user.refresh_from_db()
        self.assertFalse(user.is_active)
        self.assertEqual(user.email_verified_at, verified_at)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_activation_resend_only_sends_to_pending_account(self):
        self.signup()
        resend = self.account_url("activation_resend")
        response = self.client.post(resend, {"email": self.email.upper()})
        self.assertRedirects(response, self.account_url("activation_sent"))
        self.assertEqual(len(mail.outbox), 2)
        self.activate()

        self.client.post(resend, {"email": self.email})
        self.client.post(resend, {"email": "absent@etu.utbm.fr"})
        self.assertEqual(len(mail.outbox), 2)

    def test_logout_requires_post(self):
        self.create_verified_account()
        self.login()
        logout = self.account_url("logout")
        self.assertEqual(self.client.get(logout).status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)
        self.assertIn(self.client.post(logout).status_code, (200, 302))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_profile_requires_login_and_edits_only_current_student(self):
        for view in ("profile", "profile_edit"):
            path = self.account_url(view)
            response = self.client.get(path)
            self.assertEqual(response.status_code, 302)
            location = urlsplit(response["Location"])
            self.assertEqual(location.path, self.account_url("login"))
            self.assertEqual(parse_qs(location.query)["next"], [path])

        user = self.create_verified_account()
        other = get_user_model().objects.create_user(
            username="autre-etudiant",
            email="autre@etu.utbm.fr",
            password=self.password,
            first_name="Autre",
        )
        self.login()
        response = self.client.post(
            self.account_url("profile_edit"),
            {
                "first_name": "Camille",
                "last_name": "Durand",
                "filiere": "Informatique",
                "diplome_origine": "BUT",
                "semestre": "S3",
                "acquis": "Python",
                "competences": "Analyse",
                "interets": "Données",
                "projet_metier": "Ingénierie",
                "preferences": "Travail en équipe",
                "email": other.email,
                "is_staff": True,
                "user": other.pk,
            },
        )
        self.assertRedirects(response, self.account_url("profile"))
        user.refresh_from_db()
        other.refresh_from_db()
        self.assertEqual(user.first_name, "Camille")
        self.assertEqual(user.email, self.email)
        self.assertFalse(user.is_staff)
        self.assertEqual(other.first_name, "Autre")

        profile = self.client.get(self.account_url("profile"))
        student_profile = profile.context["student_profile"]
        self.assertEqual(student_profile.filiere, "Informatique")
        self.assertEqual(student_profile.projet_metier, "Ingénierie")
        self.assertNotContains(profile, other.email)

    def test_login_ignores_external_next_url(self):
        self.create_verified_account()
        login_url = self.account_url("login")
        response = self.client.post(
            login_url,
            {
                "username": self.email,
                "password": self.password,
                "next": "https://example.net/",
            },
        )
        self.assertRedirects(response, self.account_url("profile"))

    def test_public_actions_use_csrf(self):
        strict_client = Client(enforce_csrf_checks=True)
        for route in ("signup", "login", "logout", "activation_resend", "password_reset"):
            with self.subTest(route=route):
                self.assertEqual(strict_client.post(self.account_url(route)).status_code, 403)

    def test_password_change_keeps_session_and_replaces_password(self):
        user = self.create_verified_account()
        self.login()
        response = self.client.post(
            self.account_url("password_change"),
            {
                "old_password": self.password,
                "new_password1": self.replacement_password,
                "new_password2": self.replacement_password,
            },
        )
        self.assertLess(response.status_code, 400)
        user.refresh_from_db()
        self.assertTrue(user.check_password(self.replacement_password))
        self.assertFalse(user.check_password(self.password))
        self.assertEqual(self.client.session["_auth_user_id"], str(user.pk))

    def test_password_reset_sends_one_use_link_to_active_account(self):
        user = self.create_verified_account()
        request_url = self.account_url("password_reset")
        response = self.client.post(request_url, {"email": self.email.upper()})
        self.assertRedirects(response, self.account_url("password_reset_done"))

        path = self.email_path("password_reset_confirm")
        response = self.client.get(path)
        self.assertEqual(response.status_code, 302)
        change_url = response["Location"]
        self.assertEqual(self.client.get(change_url).status_code, 200)

        response = self.client.post(
            change_url,
            {
                "new_password1": self.replacement_password,
                "new_password2": self.replacement_password,
            },
        )
        self.assertRedirects(response, self.account_url("password_reset_complete"))
        user.refresh_from_db()
        self.assertTrue(user.check_password(self.replacement_password))
        self.assertFalse(user.check_password(self.password))
        self.assertNotEqual(self.client.get(path).status_code, 302)

    def test_password_reset_for_pending_or_unknown_account_does_not_send_email(self):
        self.signup()
        for email in (self.email, "absent@etu.utbm.fr"):
            with self.subTest(email=email):
                response = self.client.post(self.account_url("password_reset"), {"email": email})
                self.assertRedirects(response, self.account_url("password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)

    def test_existing_staff_can_sign_in_to_admin_with_username_or_email(self):
        user = get_user_model().objects.create_superuser(
            username="admin-local",
            email="responsable@utbm.fr",
            password=self.password,
        )
        for identifier in (user.username, user.email.upper()):
            with self.subTest(identifier=identifier):
                client = Client()
                response = client.post(
                    reverse("admin:login"),
                    {"username": identifier, "password": self.password, "next": reverse("admin:index")},
                )
                self.assertRedirects(response, reverse("admin:index"))

    def test_admin_blocks_pending_and_verified_accounts_and_can_delete_student(self):
        pending_email = "en-attente@etu.utbm.fr"
        self.signup(pending_email)
        pending_path = self.email_path("activate", pending_email)
        pending = get_user_model().objects.get(email=pending_email)

        user = self.create_verified_account()
        StudentProfile.objects.create(user=user, filiere="Informatique")
        self.login()

        staff = get_user_model().objects.create_superuser(
            username="administration",
            email="service@utbm.fr",
            password=self.password,
        )
        admin_client = Client()
        admin_client.force_login(staff)
        listing = reverse("admin:accounts_user_changelist")
        edit = reverse("admin:accounts_user_change", args=[user.pk])
        edit_page = admin_client.get(edit)
        self.assertNotIn("email", edit_page.context["adminform"].form.fields)

        response = admin_client.post(
            listing,
            {"action": "block_student_accounts", "_selected_action": [pending.pk, user.pk]},
        )
        self.assertRedirects(response, listing)
        user.refresh_from_db()
        self.assertFalse(user.is_active)
        self.assertEqual(self.client.get(self.account_url("profile")).status_code, 302)
        pending.refresh_from_db()
        self.assertFalse(pending.activation_pending)
        self.assertEqual(self.activate(pending_path).status_code, 400)

        response = admin_client.post(
            listing,
            {"action": "unblock_verified_accounts", "_selected_action": [pending.pk, user.pk]},
        )
        self.assertRedirects(response, listing)
        user.refresh_from_db()
        self.assertTrue(user.is_active)
        pending.refresh_from_db()
        self.assertFalse(pending.is_active)
        self.assertRedirects(self.login(), self.account_url("profile"))

        delete = reverse("admin:accounts_user_delete", args=[user.pk])
        self.assertRedirects(admin_client.post(delete, {"post": "yes"}), listing)
        self.assertFalse(get_user_model().objects.filter(pk=user.pk).exists())
        self.assertFalse(StudentProfile.objects.filter(user_id=user.pk).exists())

