from django.contrib import admin
from .models import Booking, StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("reg_no", "full_name", "dept", "phone", "joined_at")
    search_fields = ("reg_no", "full_name", "phone", "dept")
    list_filter = ("dept",)


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("code", "sport", "resource", "date", "hour", "student", "status", "created_at")
    list_filter = ("status", "resource", "date")
    search_fields = ("code", "sport", "student__reg_no", "student__full_name")
    readonly_fields = ("created_at", "cancelled_at")
