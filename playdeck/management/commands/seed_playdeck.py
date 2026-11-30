import datetime
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone
from playdeck.models import Booking, StudentProfile

User = get_user_model()


class Command(BaseCommand):
    help = "Creates the default admin user and optional demo student/bookings for UAP PlayDeck."

    def add_arguments(self, parser):
        parser.add_argument(
            "--with-demo",
            action="store_true",
            help="Also create a demo student account (22101045 / demo1234) and sample bookings.",
        )

    def handle(self, *args, **options):
        admin_user = getattr(settings, "PLAYDECK_DEFAULT_ADMIN_USER", "admin")
        admin_pass = getattr(settings, "PLAYDECK_DEFAULT_ADMIN_PASS", "uap-admin")
        if not User.objects.filter(username=admin_user).exists():
            User.objects.create_superuser(
                username=admin_user,
                email="admin@uap-bd.edu",
                password=admin_pass,
            )
            self.stdout.write(self.style.SUCCESS(f"Created admin user '{admin_user}'."))
        else:
            self.stdout.write(f"Admin user '{admin_user}' already exists.")

        if options["with_demo"]:
            demo_reg = "22101045"
            user, created = User.objects.get_or_create(username=demo_reg)
            if created:
                user.set_password("demo1234")
                user.save()
            profile, _ = StudentProfile.objects.get_or_create(
                user=user,
                defaults={
                    "reg_no": demo_reg,
                    "full_name": "Rafiqul Islam",
                    "dept": "CSE",
                    "phone": "01712345678",
                },
            )
            # Find next open day (Sunday-Thursday)
            d = timezone.localdate()
            while d.weekday() in getattr(settings, "PLAYDECK_CLOSED_PY_WEEKDAYS", [4, 5]):
                d += datetime.timedelta(days=1)

            if not Booking.objects.filter(date=d, resource="court", hour=10, status="active").exists():
                Booking.objects.create(
                    code="UAP-DEMO",
                    resource="court",
                    sport="Futsal",
                    date=d,
                    hour=10,
                    student=profile,
                    status="active",
                )
            self.stdout.write(self.style.SUCCESS("Seeded demo student (22101045 / demo1234) and sample booking."))
