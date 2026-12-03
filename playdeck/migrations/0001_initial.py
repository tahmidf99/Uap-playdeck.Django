from django.conf import settings
import django.core.validators
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="StudentProfile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("reg_no", models.CharField(help_text="8-digit UAP registration number", max_length=8, unique=True, validators=[django.core.validators.RegexValidator(message="Registration number must be exactly 8 digits.", regex="^\\d{8}$")])),
                ("full_name", models.CharField(max_length=120)),
                ("dept", models.CharField(choices=[("CSE", "CSE"), ("EEE", "EEE"), ("Civil", "Civil"), ("Architecture", "Architecture"), ("BBA", "BBA"), ("English", "English"), ("Law", "Law"), ("Pharmacy", "Pharmacy"), ("Other", "Other")], default="CSE", max_length=32)),
                ("phone", models.CharField(max_length=15, validators=[django.core.validators.RegexValidator(message="Enter an 11-digit mobile number starting with 01.", regex="^01[3-9]\\d{8}$")])),
                ("joined_at", models.DateTimeField(auto_now_add=True)),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="student_profile", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ["-joined_at"],
            },
        ),
        migrations.CreateModel(
            name="Booking",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("code", models.CharField(db_index=True, max_length=12)),
                ("resource", models.CharField(choices=[("court", "Multi-sport court"), ("tt", "Table tennis"), ("carrom", "Carrom"), ("chess", "Chess"), ("ludo", "Ludo"), ("ps5", "PS5")], max_length=20)),
                ("sport", models.CharField(max_length=40)),
                ("date", models.DateField(db_index=True)),
                ("hour", models.PositiveSmallIntegerField(validators=[django.core.validators.MinValueValidator(9), django.core.validators.MaxValueValidator(16)])),
                ("status", models.CharField(choices=[("active", "Active"), ("cancelled", "Cancelled")], db_index=True, default="active", max_length=12)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("cancelled_by", models.CharField(blank=True, choices=[("student", "Student"), ("admin", "Admin")], default="", max_length=12)),
                ("cancelled_at", models.DateTimeField(blank=True, null=True)),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="bookings", to="playdeck.studentprofile")),
            ],
            options={
                "ordering": ["-date", "-hour", "-created_at"],
            },
        ),
        migrations.AddConstraint(
            model_name="booking",
            constraint=models.UniqueConstraint(condition=models.Q(("status", "active")), fields=("resource", "date", "hour"), name="unique_active_slot_per_resource"),
        ),
    ]
