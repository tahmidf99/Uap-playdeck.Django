import datetime
import json
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone
from .models import Booking, StudentProfile


class PlayDeckTests(TestCase):
    def setUp(self):
        self.client = Client()

    def _next_open_date(self):
        d = timezone.localdate() + datetime.timedelta(days=1)
        while d.weekday() in (4, 5):  # skip Friday & Saturday
            d += datetime.timedelta(days=1)
        return d.isoformat()

    def test_signup_book_and_cancel_flow(self):
        # 1. Sign up
        resp = self.client.post(
            reverse("playdeck:api_signup"),
            data=json.dumps({
                "name": "Amina Rahman",
                "reg": "22101099",
                "dept": "CSE",
                "phone": "01711223344",
                "password": "password123",
                "password2": "password123",
            }),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(StudentProfile.objects.filter(reg_no="22101099").exists())

        # 2. Book 2 consecutive hours on the shared court
        target_date = self._next_open_date()
        resp = self.client.post(
            reverse("playdeck:api_book"),
            data=json.dumps({
                "res": "court",
                "sport": "Futsal",
                "date": target_date,
                "hs": [10, 11],
                "idConfirmed": True,
            }),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 200)
        payload = resp.json()
        self.assertEqual(len(payload["bookings"]), 2)

        # 3. Attempting to book Basketball on the same court & hour fails (shared court)
        resp2 = self.client.post(
            reverse("playdeck:api_book"),
            data=json.dumps({
                "res": "court",
                "sport": "Basketball",
                "date": target_date,
                "hs": [10],
                "idConfirmed": True,
            }),
            content_type="application/json",
        )
        self.assertEqual(resp2.status_code, 400)  # daily limit hit first

        # 4. Cancel one slot
        first_id = payload["bookings"][0]["id"]
        resp3 = self.client.post(
            reverse("playdeck:api_cancel"),
            data=json.dumps({"id": first_id}),
            content_type="application/json",
        )
        self.assertEqual(resp3.status_code, 200)
        self.assertEqual(Booking.objects.get(id=first_id).status, "cancelled")
