from django import forms
from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm

from .models import StudentProfile, User


class InstitutionalEmailForm(forms.Form):
    email = forms.EmailField(
        label="Adresse e-mail UTBM",
        max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if email.rsplit("@", 1)[1] not in settings.ACCOUNT_EMAIL_DOMAINS:
            raise forms.ValidationError("Utilisez une adresse e-mail de l’UTBM.")
        return email


class EmailLoginForm(AuthenticationForm):
    username = forms.EmailField(
        label="Adresse e-mail",
        max_length=254,
        widget=forms.EmailInput(attrs={"autocomplete": "username"}),
    )


    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        email_field = self.fields["username"]
        email_field.max_length = User._meta.get_field("email").max_length
        email_field.widget.attrs["maxlength"] = email_field.max_length


class AccountPasswordResetForm(PasswordResetForm):
    def get_users(self, email):
        for user in super().get_users(email):
            if user.is_staff or user.email_verified_at is not None:
                yield user


class IdentityForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name"]
        labels = {"first_name": "Prénom", "last_name": "Nom"}
        widgets = {
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name"}),
        }


class StudentProfileForm(forms.ModelForm):
    class Meta:
        model = StudentProfile
        fields = [
            "filiere", "diplome_origine", "semestre", "acquis",
            "competences", "interets", "projet_metier", "preferences",
        ]
        widgets = {
            "acquis": forms.Textarea(attrs={"rows": 3}),
            "competences": forms.Textarea(attrs={"rows": 3}),
            "interets": forms.Textarea(attrs={"rows": 3}),
            "projet_metier": forms.Textarea(attrs={"rows": 3}),
            "preferences": forms.Textarea(attrs={"rows": 3}),
        }
