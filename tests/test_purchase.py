import uuid
import httpx

BASE_URL = "http://localhost:8080/api/v1"


def test_purchase_one_seat():
    client = httpx.Client(base_url=BASE_URL)
    uid = uuid.uuid4().hex[:8]
    email = f"student+{uid}@kvyt.local"
    password = f"Passw0rd!_{uid}"
    booking_id = None

    try:
        # 1. Реєстрація та логін нового користувача
        r = client.post("/auth/register", json={"email": email, "password": password, "full_name": f"Student {uid}"})
        assert r.status_code == 201

        r = client.post("/auth/login", json={"email": email, "password": password})
        assert r.status_code == 200
        client.headers["Authorization"] = "Bearer " + r.json()["access_token"]

        # 2. Подія → сеанс → вільне місце
        event_id = client.get("/events").json()["items"][0]["id"]
        session_id = client.get(f"/events/{event_id}/sessions").json()[0]["id"]
        seats = client.get(f"/sessions/{session_id}/seats").json()["seats"]
        seat = next(place for place in seats if place["state"] == "available")

        # 3. Бронь
        r = client.post("/bookings", json={"session_id": session_id, "seat_ids": [seat["id"]]})
        assert r.status_code == 201
        booking = r.json()
        booking_id = booking["id"]
        assert booking["status"] == "HELD"
        assert booking["total_uah"] == seat["price_uah"]

        # 4. Підтвердження
        r = client.post(f"/bookings/{booking_id}/confirm")
        assert r.status_code == 200
        confirmed = r.json()
        assert confirmed["status"] == "CONFIRMED"
        assert confirmed["total_uah"] == seat["price_uah"]

        # 5. Бронь у моєму списку, місце продане
        my_ids = [my_booking["id"] for my_booking in client.get("/bookings").json()]
        assert booking_id in my_ids
        seats = client.get(f"/sessions/{session_id}/seats").json()["seats"]
        assert next(place for place in seats if place["id"] == seat["id"])["state"] == "sold"

    finally:
        # 6. Прибирання
        if booking_id:
            client.post(f"/bookings/{booking_id}/cancel")
        client.close()