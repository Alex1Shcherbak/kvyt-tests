import uuid
import httpx

BASE_URL = "http://localhost:8080/api/v1"


def test_booking_conflict():
    client_1 = httpx.Client(base_url=BASE_URL)
    client_2 = httpx.Client(base_url=BASE_URL)

    uid_1 = uuid.uuid4().hex[:8]
    email_1 = f"buyer1+{uid_1}@kvyt.local"
    password_1 = f"Passw0rd!_{uid_1}"

    uid_2 = uuid.uuid4().hex[:8]
    email_2 = f"buyer2+{uid_2}@kvyt.local"
    password_2 = f"Passw0rd!_{uid_2}"

    booking_1_id = None
    booking_2_id = None

    try:
        # 1. Реєстрація та логін двох незалежних покупців
        r = client_1.post("/auth/register", json={"email": email_1, "password": password_1, "full_name": f"Buyer {uid_1}"})
        assert r.status_code == 201
        r = client_1.post("/auth/login", json={"email": email_1, "password": password_1})
        assert r.status_code == 200
        client_1.headers["Authorization"] = "Bearer " + r.json()["access_token"]

        r = client_2.post("/auth/register", json={"email": email_2, "password": password_2, "full_name": f"Buyer {uid_2}"})
        assert r.status_code == 201
        r = client_2.post("/auth/login", json={"email": email_2, "password": password_2})
        assert r.status_code == 200
        client_2.headers["Authorization"] = "Bearer " + r.json()["access_token"]

        # 2. Подія → сеанс → вільне місце
        event_id = client_1.get("/events").json()["items"][0]["id"]
        session_id = client_1.get(f"/events/{event_id}/sessions").json()[0]["id"]
        seats = client_1.get(f"/sessions/{session_id}/seats").json()["seats"]
        seat = next(place for place in seats if place["state"] == "available")

        # 3. Перший покупець бронює місце
        r = client_1.post("/bookings", json={"session_id": session_id, "seat_ids": [seat["id"]]})
        assert r.status_code == 201
        booking_1 = r.json()
        booking_1_id = booking_1["id"]
        assert booking_1["status"] == "HELD"

        # 4. Другий покупець намагається забронювати те саме місце → 409 і error.code
        r = client_2.post("/bookings", json={"session_id": session_id, "seat_ids": [seat["id"]]})
        if r.status_code == 201:
            booking_2_id = r.json().get("id")

        assert r.status_code == 409
        assert r.json()["error"]["code"] == "seat_already_held"

    finally:
        # 5. Прибирання
        if booking_1_id:
            client_1.post(f"/bookings/{booking_1_id}/cancel")
        if booking_2_id:
            client_2.post(f"/bookings/{booking_2_id}/cancel")
        client_1.close()
        client_2.close()