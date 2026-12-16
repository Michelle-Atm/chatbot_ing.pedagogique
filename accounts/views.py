from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import SetPasswordForm
from django.contrib.auth.views import PasswordChangeView
from django.contrib.messages.views import SuccessMessageMixin
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.http import urlsafe_base64_decode
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_http_methods

from .activation import activation_token, eligible_account, register_pending_account, send_activation
from .forms import IdentityForm, InstitutionalEmailForm, StudentProfileForm
from .models import StudentProfile, User


@never_cache
@require_http_methods(["GET", "POST"])
def signup(request):
    if request.user.is_authenticated:
        return redirect("accounts:profile")
    form = InstitutionalEmailForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        user = register_pending_account(form.cleaned_data["email"])
        if user is not None:
            send_activation(request, user)
        return redirect("accounts:activation_sent")
    return render(request, "accounts/signup.html", {
        "form": form,
        "allowed_domains": settings.ACCOUNT_EMAIL_DOMAINS,
    })


@never_cache
@require_http_methods(["GET", "POST"])
def activation_resend(request):
    if request.user.is_authenticated:
        return redirect("accounts:profile")
    form = InstitutionalEmailForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        user = eligible_account(form.cleaned_data["email"]).filter(
            activation_pending=True, is_active=False
        ).first()
        if user is not None:
            send_activation(request, user)
        return redirect("accounts:activation_sent")
    return render(request, "accounts/activation_resend.html", {
        "form": form,
        "allowed_domains": settings.ACCOUNT_EMAIL_DOMAINS,
    })


@sensitive_post_parameters()
@never_cache
@require_http_methods(["GET", "POST"])
def activate(request, uidb64, token):
    try:
        user_id = int(urlsafe_base64_decode(uidb64))
    except (ValueError, OverflowError):
        return render(request, "accounts/activation_invalid.html", status=400)

    user = User.objects.filter(
        pk=user_id, activation_pending=True, is_active=False,
    ).first()
    if user is None or not activation_token.check_token(user, token):
        return render(request, "accounts/activation_invalid.html", status=400)

    form = SetPasswordForm(user, request.POST if request.method == "POST" else None)
    if form.is_valid():
        previous_password = user.password
        form.save(commit=False)
        activated = User.objects.filter(
            pk=user.pk,
            email=user.email,
            password=previous_password,
            activation_pending=True,
            is_active=False,
        ).update(
            password=user.password,
            activation_pending=False,
            is_active=True,
            email_verified_at=timezone.now(),
        )
        if not activated:
            return render(request, "accounts/activation_invalid.html", status=400)
        messages.success(request, "Votre compte est activé. Vous pouvez vous connecter.")
        return redirect("accounts:login")
    return render(request, "accounts/activate.html", {
        "form": form,
        "activation_email": user.email,
    })


@login_required
@never_cache
def profile(request):
    return render(request, "accounts/profile.html", {
        "student_profile": getattr(request.user, "student_profile", None),
    })


@login_required
@never_cache
@require_http_methods(["GET", "POST"])
def profile_edit(request):
    student_profile = getattr(request.user, "student_profile", None)
    data = request.POST if request.method == "POST" else None
    identity_form = IdentityForm(data, instance=request.user)
    form = StudentProfileForm(data, instance=student_profile)
    if request.method == "POST":
        identity_valid = identity_form.is_valid()
        profile_valid = form.is_valid()
        if identity_valid and profile_valid:
            with transaction.atomic():
                # Ne réécrit que les champs modifiables depuis cet écran.
                User.objects.filter(pk=request.user.pk).update(**identity_form.cleaned_data)
                StudentProfile.objects.update_or_create(
                    user=request.user, defaults=form.cleaned_data,
                )
            messages.success(request, "Votre profil a été mis à jour.")
            return redirect("accounts:profile")
    return render(request, "accounts/profile_edit.html", {
        "identity_form": identity_form,
        "form": form,
    })

class AccountPasswordChangeView(SuccessMessageMixin, PasswordChangeView):
    success_message = "Votre mot de passe a été modifié."
