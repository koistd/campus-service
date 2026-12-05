from django.contrib.auth.views import LogoutView
from django.urls import path

from portal.views import audit, auth, knowledge, reporting, staff, student

urlpatterns = [
    path("", auth.home, name="home"),
    path("accounts/login/", auth.PortalLoginView.as_view(), name="login"),
    path("accounts/logout/", LogoutView.as_view(), name="logout"),
    path("accounts/register/", auth.register, name="register"),
    path("tickets/", student.my_tickets, name="my_tickets"),
    path("tickets/new/", student.submit_ticket, name="submit_ticket"),
    path("tickets/<int:pk>/", student.ticket_detail, name="ticket_detail"),
    path("staff/queue/", staff.staff_queue, name="staff_queue"),
    path("staff/tickets/<int:pk>/update/", staff.update_ticket_status, name="update_ticket_status"),
    path("manager/dashboard/", reporting.manager_dashboard, name="manager_dashboard"),
    path("manager/audit/", audit.audit_log_view, name="audit_log"),
    path("knowledge/", knowledge.knowledge_list, name="knowledge_list"),
    path("knowledge/new/", knowledge.knowledge_create, name="knowledge_create"),
    path("knowledge/<int:pk>/edit/", knowledge.knowledge_update, name="knowledge_update"),
    path("knowledge/<int:pk>/delete/", knowledge.knowledge_delete, name="knowledge_delete"),
]
