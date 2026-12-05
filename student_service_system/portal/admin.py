from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from portal.models import AuditLog, Category, Comment, KnowledgeArticle, SLARule, Ticket, User


@admin.register(User)
class PortalUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Portal role", {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Portal role", {"fields": ("role",)}),
    )
    list_display = ("username", "email", "first_name", "last_name", "role", "is_staff")
    list_filter = ("role", "is_staff", "is_active")


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "status", "priority", "student", "assignee", "due_date")
    list_filter = ("status", "priority", "category")
    search_fields = ("title", "description", "student__username", "assignee__username")
    readonly_fields = ("created_at", "updated_at", "due_date")


@admin.register(SLARule)
class SLARuleAdmin(admin.ModelAdmin):
    list_display = ("priority", "resolution_hours")
    ordering = ("resolution_hours",)


admin.site.register(Category)
admin.site.register(Comment)
admin.site.register(AuditLog)
admin.site.register(KnowledgeArticle)
