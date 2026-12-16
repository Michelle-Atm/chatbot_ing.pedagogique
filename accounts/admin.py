from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class AccountAdmin(UserAdmin):
    list_display = ("email", "username", "last_name", "first_name", "account_status", "is_staff")
    list_filter = ("is_staff", "is_active", "activation_pending")
    readonly_fields = ("email_verified_at", "activation_pending")
    fieldsets = (*UserAdmin.fieldsets, (
        "Vérification de l’adresse",
        {"fields": ("email_verified_at", "activation_pending")},
    ))
    actions = ("block_student_accounts", "unblock_verified_accounts")

    def get_readonly_fields(self, request, obj=None):
        readonly_fields = super().get_readonly_fields(request, obj)
        if obj and (obj.email_verified_at is not None or obj.activation_pending):
            return (*readonly_fields, "email")
        return readonly_fields

    @admin.display(description="État")
    def account_status(self, user):
        if user.activation_pending:
            return "Activation en attente"
        return "Actif" if user.is_active else "Bloqué"

    @admin.action(description="Bloquer les comptes étudiants sélectionnés", permissions=["change"])
    def block_student_accounts(self, request, queryset):
        count = queryset.filter(is_staff=False, is_superuser=False).update(
            is_active=False, activation_pending=False,
        )
        self.message_user(request, f"Comptes étudiants bloqués : {count}.")

    @admin.action(description="Réactiver les comptes vérifiés sélectionnés", permissions=["change"])
    def unblock_verified_accounts(self, request, queryset):
        count = queryset.filter(
            is_staff=False, is_superuser=False, is_active=False, email_verified_at__isnull=False,
        ).update(is_active=True)
        self.message_user(request, f"Comptes vérifiés réactivés : {count}.")
