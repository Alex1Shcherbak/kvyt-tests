import uuid
import httpx

BASE_URL = "http://localhost:8080/api/v1"


def test_cancel_booking_releases_seat():
    client = httpx.Client(base_url=BASE_URL)
    uid = uuid.uuid4().hex[:8]
    email = f"student+{uid}@kvyt.local"
    password = f"Passw0rd!_{uid}"
    booking_id = None
    is_cancelled = False

    try:
        # 1. Реєстрація та логін нового користувача
        r = client.post(
            "/auth/register",
            json={"email": email, "password": password, "full_name": f"Student {uid}"},
        )
        assert r.status_code == 201

        r = client.post("/auth/login", json={"email": email, "password": password})
        assert r.status_code == 200
        client.headers["Authorization"] = "Bearer " + r.json()["access_token"]

        # 2. Подія → сеанс → вільне місце
        event_id = client.get("/events").json()["items"][0]["id"]
        session_id = client.get(f"/events/{event_id}/sessions").json()[0]["id"]
        seats = client.get(f"/sessions/{session_id}/seats").json()["seats"]
        seat = next(place for place in seats if place["state"] == "available")

        # 3. Бронь (HELD) і перевірка, що місце стало 'held'
        r = client.post("/bookings", json={"session_id": session_id, "seat_ids": [seat["id"]]})
        assert r.status_code == 201
        booking = r.json()
        booking_id = booking["id"]
        assert booking["status"] == "HELD"

        seats = client.get(f"/sessions/{session_id}/seats").json()["seats"]
        assert next(place for place in seats if place["id"] == seat["id"])["state"] == "held"

        # 4. Скасування броні (CANCELLED)
        r = client.post(f"/bookings/{booking_id}/cancel")
        assert r.status_code == 200
        assert r.json()["status"] == "CANCELLED"
        is_cancelled = True

        # 5. Місце знову вільне ('available'), статус броні в списку — CANCELLED
        seats = client.get(f"/sessions/{session_id}/seats").json()["seats"]
        assert next(place for place in seats if place["id"] == seat["id"])["state"] == "available"

        my_bookings = client.get("/bookings").json()
        my_booking = next((b for b in my_bookings if b["id"] == booking_id), None)
        assert my_booking is not None
        assert my_booking["status"] == "CANCELLED"

    finally:
        # 6. Прибирання, якщо тест упав до скасування
        if booking_id and not is_cancelled:
            client.post(f"/bookings/{booking_id}/cancel")
        client.close()