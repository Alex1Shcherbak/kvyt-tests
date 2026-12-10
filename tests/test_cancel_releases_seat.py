from helpers import new_customer, free_seat


def test_cancel_booking_releases_seat():
    client = new_customer()
    booking_id = None
    is_cancelled = False

    try:
        session_id, seat = free_seat(client)

        # 1. Бронь (HELD) і перевірка, що місце стало 'held'
        r = client.post("/bookings", json={"session_id": session_id, "seat_ids": [seat["id"]]})
        assert r.status_code == 201
        booking = r.json()
        booking_id = booking["id"]
        assert booking["status"] == "HELD"

        seats = client.get(f"/sessions/{session_id}/seats").json()["seats"]
        assert next(place for place in seats if place["id"] == seat["id"])["state"] == "held"

        # 2. Скасування броні (CANCELLED)
        r = client.post(f"/bookings/{booking_id}/cancel")
        assert r.status_code == 200
        assert r.json()["status"] == "CANCELLED"
        is_cancelled = True

        # 3. Місце знову вільне ('available'), статус броні в списку — CANCELLED
        seats = client.get(f"/sessions/{session_id}/seats").json()["seats"]
        assert next(place for place in seats if place["id"] == seat["id"])["state"] == "available"

        my_bookings = client.get("/bookings").json()
        my_booking = next((b for b in my_bookings if b["id"] == booking_id), None)
        assert my_booking is not None
        assert my_booking["status"] == "CANCELLED"

    finally:
        # 4. Прибирання, якщо тест упав до скасування
        if booking_id and not is_cancelled:
            client.post(f"/bookings/{booking_id}/cancel")
        client.close()