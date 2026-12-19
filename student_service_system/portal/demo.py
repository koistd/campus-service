import os

from django.conf import settings


DEMO_PASSWORD = "CampusDemo!2026"
DEMO_STAFF_PASSWORD = "user@1234"

DEMO_ACCOUNTS = (
    {"label": "Student", "username": "student.demo", "role": "STUDENT"},
)

DEMO_USERS = (
    ("student.demo", "Jordan", "Taylor", "student.demo@campus.example", "STUDENT"),
    ("staff.demo", "Morgan", "Lee", "staff.demo@campus.example", "STAFF"),
    ("admin.demo", "Casey", "Morgan", "admin.demo@campus.example", "ADMIN"),
)


def get_demo_admin_password():
    return os.environ.get("DEMO_ADMIN_PASSWORD") or (
        "12345678" if settings.DEBUG else None
    )


DEMO_TICKETS = (
    {
        "title": "Campus Wi-Fi connection issue",
        "description": "The student Wi-Fi network disconnects in the library study area.",
        "category": "IT Support",
        "priority": "HIGH",
        "status": "NEW",
        "age_hours": 5,
    },
    {
        "title": "Student ID card access update",
        "description": "My updated course schedule is not reflected on my campus access card.",
        "category": "Student Records",
        "priority": "MEDIUM",
        "status": "ASSIGNED",
        "age_hours": 14,
    },
    {
        "title": "Residence hall desk lamp repair",
        "description": "The desk lamp in my room has stopped working and needs inspection.",
        "category": "Facilities",
        "priority": "LOW",
        "status": "IN_PROGRESS",
        "age_hours": 36,
    },
    {
        "title": "Tuition payment receipt",
        "description": "Please help me locate the receipt for my latest tuition payment.",
        "category": "Finance",
        "priority": "MEDIUM",
        "status": "RESOLVED",
        "resolution_note": "A copy of the receipt was sent to the student's campus email.",
        "age_hours": 10,
    },
)

DEMO_ARTICLES = (
    (
        "Getting connected to campus Wi-Fi",
        "Connect to the campus student network using your university account. "
        "If the sign-in page does not appear, forget the saved network and reconnect. "
        "If the issue continues, submit an IT Support request and include your device type "
        "and the building where you are connecting.",
    ),
    (
        "Replacing or updating a student ID card",
        "For a lost, damaged, or incorrect student ID, submit a Student Records request. "
        "Include the type of update you need, but never include a password or full payment "
        "card details. Bring a photo ID when collecting a replacement card.",
    ),
    (
        "What happens after you submit a request?",
        "Your request appears in My requests with its current status and due date. "
        "Campus staff may assign it, ask a follow-up question, or add a resolution note. "
        "Open the request at any time to review its activity and add a comment.",
    ),
)
