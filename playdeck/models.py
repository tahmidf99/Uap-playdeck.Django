from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models


DEPT_CHOICES = [
    ("CSE", "CSE"),
    ("EEE", "EEE"),
    ("Civil", "Civil"),
    ("Architecture", "Architecture"),
    ("BBA", "BBA"),
    ("English", "English"),
    ("Law", "Law"),
    ("Pharmacy", "Pharmacy"),
    ("Other", "Other"),
]

ZONE_CHOICES = [
    ("yard", "Front yard"),
    ("indoor", "Indoor games room"),
]

RESOURCE_CHOICES = [
    ("court", "Multi-sport court"),
    ("tt", "Table tennis"),
    ("carrom", "Carrom"),
    ("chess", "Chess"),
    ("ludo", "Ludo"),
    ("ps5", "PS5"),
]

STATUS_CHOICES = [
    ("active", "Active"),
    ("cancelled", "Cancelled"),
]

CANCELLED_BY_CHOICES = [
    ("student", "Student"),
    ("admin", "Admin"),
]

reg_validator = RegexValidator(
    regex=r"^\d{8}$",
    message="Registration number must be exactly 8 digits.",
)

phone_validator = RegexValidator(
    regex=r"^01[3-9]\d{8}$",
    message="Enter an 11-digit mobile number starting with 01.",
)


class StudentProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    reg_no = models.CharField(
        max_length=8,
        unique=True,
        validators=[reg_validator],
        help_text="8-digit UAP registration number",
    )
    full_name = models.CharField(max_length=120)
    dept = models.CharField(max_length=32, choices=DEPT_CHOICES, default="CSE")
    phone = models.CharField(max_length=15, validators=[phone_validator])
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-joined_at"]

    def __str__(self):
        return f"{self.full_name} ({self.reg_no})"


class Booking(models.Model):
    code = models.CharField(max_length=12, db_index=True)
    resource = models.CharField(max_length=20, choices=RESOURCE_CHOICES)
    sport = models.CharField(max_length=40)
    date = models.DateField(db_index=True)
    hour = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(9), MaxValueValidator(16)]
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    status = models.CharField(
        max_length=12,
        choices=STATUS_CHOICES,
        default="active",
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    cancelled_by = models.CharField(
        max_length=12,
        choices=CANCELLED_BY_CHOICES,
        blank=True,
        default="",
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-date", "-hour", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["resource", "date", "hour"],
                condition=models.Q(status="active"),
                name="unique_active_slot_per_resource",
            )
        ]

    @property
    def zone_label(self):
        return "Indoor games room" if self.resource != "court" else "Front yard"

    def __str__(self):
        return f"{self.code} | {self.sport} | {self.date} {self.hour}:00 ({self.status})"
