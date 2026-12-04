import csv
import datetime
import json
import random
import re
import string

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.db import IntegrityError, transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from .models import Booking, DEPT_CHOICES, RESOURCE_CHOICES, StudentProfile

User = get_user_model()

REG_RE = re.compile(r"^\d{8}$")
PHONE_RE = re.compile(r"^01[3-9]\d{8}$")
VALID_DEPTS = {d[0] for d in DEPT_CHOICES}
VALID_RESOURCES = {r[0]: r[1] for r in RESOURCE_CHOICES}
COURT_SPORTS = {"Futsal", "Basketball", "Badminton"}


def _ensure_default_admin():
    """Creates the default PlayDeck staff admin user if it does not exist yet."""
    admin_user = getattr(settings, "PLAYDECK_DEFAULT_ADMIN_USER", "admin")
    admin_pass = getattr(settings, "PLAYDECK_DEFAULT_ADMIN_PASS", "uap-admin")
    if not User.objects.filter(username=admin_user).exists():
        User.objects.create_superuser(
            username=admin_user,
            email="admin@uap-bd.edu",
            password=admin_pass,
        )


def _local_now():
    return timezone.localtime(timezone.now())


def _is_admin(user):
    return bool(user and user.is_authenticated and (user.is_staff or user.is_superuser))


def _serialize_user(user):
    if not user or not user.is_authenticated:
        return None
    if _is_admin(user):
        return {
            "admin": True,
            "name": user.get_full_name() or user.username.capitalize(),
            "username": user.username,
        }
    profile = getattr(user, "student_profile", None)
    if not profile:
        return None
    return {
        "admin": False,
        "reg": profile.reg_no,
        "name": profile.full_name,
        "dept": profile.dept,
        "phone": profile.phone,
    }


def _serialize_booking(b):
    return {
        "id": b.id,
        "code": b.code,
        "res": b.resource,
        "sport": b.sport,
        "date": b.date.isoformat(),
        "h": b.hour,
        "sid": b.student.reg_no,
        "name": b.student.full_name,
        "phone": b.student.phone,
        "dept": b.student.dept,
        "createdAt": b.created_at.isoformat(),
        "status": b.status,
        "cancelledBy": b.cancelled_by or None,
        "cancelledAt": b.cancelled_at.isoformat() if b.cancelled_at else None,
    }


def _parse_json(request):
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        return {}


def _generate_code():
    chars = string.ascii_uppercase + string.digits
    while True:
        code = "UAP-" + "".join(random.choices(chars, k=4))
        if not Booking.objects.filter(code=code).exists():
            return code


@ensure_csrf_cookie
def index(request):
    _ensure_default_admin()
    return render(request, "playdeck/index.html")


@require_GET
def api_bootstrap(request):
    _ensure_default_admin()
    now = _local_now()
    today = now.date()
    start_date = today - datetime.timedelta(days=1)
    end_date = today + datetime.timedelta(days=21)

    active_qs = Booking.objects.select_related("student").filter(
        status="active",
        date__gte=start_date,
        date__lte=end_date,
    )
    taken_slots = [
        {"res": b.resource, "date": b.date.isoformat(), "h": b.hour}
        for b in active_qs
    ]

    user_data = _serialize_user(request.user)
    my_bookings = []
    if user_data and not user_data.get("admin"):
        my_qs = Booking.objects.select_related("student").filter(
            student=request.user.student_profile
        ).order_by("-date", "-hour", "-created_at")
        my_bookings = [_serialize_booking(b) for b in my_qs]

    return JsonResponse({
        "user": user_data,
        "taken": taken_slots,
        "myBookings": my_bookings,
        "serverDate": today.isoformat(),
        "serverHour": now.hour,
    })


@require_POST
def api_signup(request):
    data = _parse_json(request)
    name = str(data.get("name", "")).strip()
    reg = str(data.get("reg", "")).strip()
    dept = str(data.get("dept", "CSE")).strip()
    phone = str(data.get("phone", "")).strip()
    password = str(data.get("password", ""))
    password2 = str(data.get("password2", ""))

    if len(name) < 3:
        return JsonResponse({"error": "Enter your full name."}, status=400)
    if not REG_RE.match(reg):
        return JsonResponse({"error": "Registration number must be exactly 8 digits."}, status=400)
    if dept not in VALID_DEPTS:
        return JsonResponse({"error": "Select a valid department."}, status=400)
    if not PHONE_RE.match(phone):
        return JsonResponse({"error": "Enter an 11-digit mobile number starting with 01."}, status=400)
    if len(password) < 6:
        return JsonResponse({"error": "Password needs at least 6 characters."}, status=400)
    if password != password2:
        return JsonResponse({"error": "Passwords do not match."}, status=400)

    if StudentProfile.objects.filter(reg_no=reg).exists() or User.objects.filter(username=reg).exists():
        return JsonResponse(
            {"error": "An account with this registration number already exists. Log in instead."},
            status=400,
        )

    with transaction.atomic():
        user = User.objects.create_user(username=reg, password=password)
        StudentProfile.objects.create(
            user=user,
            reg_no=reg,
            full_name=name,
            dept=dept,
            phone=phone,
        )

    login(request, user)
    return JsonResponse({"ok": True, "user": _serialize_user(user)})


@require_POST
def api_login(request):
    _ensure_default_admin()
    data = _parse_json(request)
    identifier = str(data.get("identifier", "")).strip()
    password = str(data.get("password", ""))

    if not identifier or not password:
        return JsonResponse({"error": "Enter your registration number and password."}, status=400)

    user = authenticate(request, username=identifier, password=password)
    if user is None and identifier.lower() != identifier:
        user = authenticate(request, username=identifier.lower(), password=password)

    if user is None:
        if identifier.lower() == getattr(settings, "PLAYDECK_DEFAULT_ADMIN_USER", "admin").lower():
            return JsonResponse({"error": "Incorrect admin password."}, status=401)
        return JsonResponse({"error": "Registration number or password is incorrect."}, status=401)

    if not _is_admin(user) and not hasattr(user, "student_profile"):
        return JsonResponse({"error": "This account is not linked to a student profile."}, status=403)

    login(request, user)
    return JsonResponse({"ok": True, "user": _serialize_user(user)})


@require_POST
def api_logout(request):
    logout(request)
    return JsonResponse({"ok": True})


@require_POST
def api_book(request):
    if not request.user.is_authenticated or _is_admin(request.user):
        return JsonResponse({"error": "Log in with a student account to book."}, status=401)

    profile = getattr(request.user, "student_profile", None)
    if profile is None:
        return JsonResponse({"error": "Student profile not found."}, status=403)

    data = _parse_json(request)
    res_id = str(data.get("res", "")).strip()
    sport_name = str(data.get("sport", "")).strip()
    date_str = str(data.get("date", "")).strip()
    hours = data.get("hs", [])
    id_confirmed = bool(data.get("idConfirmed", False))

    if not id_confirmed:
        return JsonResponse({"error": "Tick the box to confirm you will carry your ID card."}, status=400)

    if res_id not in VALID_RESOURCES:
        return JsonResponse({"error": "Invalid facility selected."}, status=400)

    if res_id == "court":
        if sport_name not in COURT_SPORTS:
            return JsonResponse({"error": "Select Futsal, Basketball, or Badminton for the court."}, status=400)
    else:
        sport_name = VALID_RESOURCES[res_id]

    try:
        booking_date = datetime.date.fromisoformat(date_str)
    except ValueError:
        return JsonResponse({"error": "Invalid booking date."}, status=400)

    closed_weekdays = getattr(settings, "PLAYDECK_CLOSED_PY_WEEKDAYS", [4, 5])
    if booking_date.weekday() in closed_weekdays:
        return JsonResponse({"error": "Facilities are closed on Fridays and Saturdays."}, status=400)

    if not isinstance(hours, list) or not hours:
        return JsonResponse({"error": "Select at least one hour slot."}, status=400)

    try:
        hours = sorted({int(h) for h in hours})
    except (TypeError, ValueError):
        return JsonResponse({"error": "Invalid hour values."}, status=400)

    allowed_hours = set(getattr(settings, "PLAYDECK_HOURS", [9, 10, 11, 12, 13, 14, 15, 16]))
    max_per_day = getattr(settings, "PLAYDECK_MAX_PER_DAY", 2)

    if len(hours) > max_per_day:
        return JsonResponse({"error": f"You can book at most {max_per_day} hours per day."}, status=400)
    if any(h not in allowed_hours for h in hours):
        return JsonResponse({"error": "Selected hours are outside operating hours (9 am – 5 pm)."}, status=400)
    if len(hours) > 1 and (hours[-1] - hours[0] != len(hours) - 1):
        return JsonResponse({"error": "Selected hours must be consecutive."}, status=400)

    now = _local_now()
    today = now.date()
    if booking_date < today:
        return JsonResponse({"error": "Cannot book slots in the past."}, status=400)
    if booking_date == today and any(h <= now.hour for h in hours):
        return JsonResponse({"error": "One or more selected slots have already passed."}, status=400)

    try:
        with transaction.atomic():
            # Check daily limit for this student
            used_today = Booking.objects.select_for_update().filter(
                student=profile,
                date=booking_date,
                status="active",
            ).count()
            if used_today + len(hours) > max_per_day:
                return JsonResponse(
                    {"error": f"The limit is {max_per_day} hours per student per day. You already have {used_today}."},
                    status=400,
                )

            # Check slot availability
            conflict = Booking.objects.select_for_update().filter(
                resource=res_id,
                date=booking_date,
                hour__in=hours,
                status="active",
            ).exists()
            if conflict:
                return JsonResponse(
                    {"error": "That slot was just booked. Pick another."},
                    status=409,
                )

            code = _generate_code()
            created = []
            for h in hours:
                b = Booking.objects.create(
                    code=code,
                    resource=res_id,
                    sport=sport_name,
                    date=booking_date,
                    hour=h,
                    student=profile,
                    status="active",
                )
                created.append(b)
    except IntegrityError:
        return JsonResponse({"error": "That slot was just booked. Pick another."}, status=409)

    return JsonResponse({
        "ok": True,
        "code": code,
        "bookings": [_serialize_booking(b) for b in created],
    })


@require_POST
def api_cancel(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Authentication required."}, status=401)

    data = _parse_json(request)
    booking_id = data.get("id")
    if not booking_id:
        return JsonResponse({"error": "Booking ID is required."}, status=400)

    try:
        booking = Booking.objects.select_related("student").get(id=booking_id)
    except Booking.DoesNotExist:
        return JsonResponse({"error": "Booking not found."}, status=404)

    admin_user = _is_admin(request.user)
    if not admin_user:
        profile = getattr(request.user, "student_profile", None)
        if not profile or booking.student_id != profile.id:
            return JsonResponse({"error": "You can only cancel your own bookings."}, status=403)

    if booking.status == "cancelled":
        return JsonResponse({"error": "This booking is already cancelled."}, status=400)

    booking.status = "cancelled"
    booking.cancelled_by = "admin" if admin_user else "student"
    booking.cancelled_at = timezone.now()
    booking.save(update_fields=["status", "cancelled_by", "cancelled_at"])

    return JsonResponse({"ok": True, "booking": _serialize_booking(booking)})


@require_GET
def api_admin_data(request):
    if not _is_admin(request.user):
        return JsonResponse({"error": "Admin privileges required."}, status=403)

    bookings = Booking.objects.select_related("student").all().order_by("-date", "-hour", "-created_at")
    students = StudentProfile.objects.all().order_by("-joined_at")

    student_rows = []
    for s in students:
        active_count = sum(1 for b in bookings if b.student_id == s.id and b.status == "active")
        student_rows.append({
            "reg": s.reg_no,
            "name": s.full_name,
            "dept": s.dept,
            "phone": s.phone,
            "joined": s.joined_at.isoformat(),
            "activeBookings": active_count,
        })

    return JsonResponse({
        "bookings": [_serialize_booking(b) for b in bookings],
        "students": student_rows,
    })


@require_GET
def api_admin_csv(request):
    if not _is_admin(request.user):
        return JsonResponse({"error": "Admin privileges required."}, status=403)

    q = request.GET.get("q", "").strip().lower()
    date_filter = request.GET.get("date", "").strip()
    status_filter = request.GET.get("status", "").strip().lower()

    now = _local_now()
    now_key = f"{now.date().isoformat()}{now.hour:02d}"

    def _fmt_hour(h):
        hr = h % 12 or 12
        mer = "am" if h < 12 else "pm"
        return f"{hr} {mer}"

    def _status_label(b):
        if b.status == "cancelled":
            return "Cancelled by admin" if b.cancelled_by == "admin" else "Cancelled"
        b_key = f"{b.date.isoformat()}{b.hour:02d}"
        return "Booked" if b_key >= now_key else "Done"

    bookings = Booking.objects.select_related("student").all().order_by("-date", "-hour", "-created_at")

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="uap-playdeck-bookings.csv"'
    writer = csv.writer(response)
    writer.writerow(["Code", "Name", "Reg no", "Dept", "Mobile", "Field", "Zone", "Date", "Time", "Booked on", "Status"])

    for b in bookings:
        st_label = _status_label(b)
        if q and q not in f"{b.student.full_name}{b.student.reg_no}{b.code}".lower():
            continue
        if date_filter and b.date.isoformat() != date_filter:
            continue
        if status_filter and not st_label.lower().startswith(status_filter):
            continue

        time_range = f"{_fmt_hour(b.hour)} - {_fmt_hour(b.hour + 1)}"
        writer.writerow([
            b.code,
            b.student.full_name,
            b.student.reg_no,
            b.student.dept,
            b.student.phone,
            b.sport,
            b.zone_label,
            b.date.isoformat(),
            time_range,
            timezone.localtime(b.created_at).strftime("%Y-%m-%d %H:%M"),
            st_label,
        ])

    return response
