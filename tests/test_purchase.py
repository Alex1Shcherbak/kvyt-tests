from helpers import new_customer, free_seat


def test_purchase_one_seat():
    client = new_customer()
    booking_id = None

    try:
        session_id, seat = free_seat(client)

        # 1. Бронь
        r = client.post("/bookings", json={"session_id": session_id, "seat_ids": [seat["id"]]})
        assert r.status_code == 201
        booking = r.json()
        booking_id = booking["id"]
        assert booking["status"] == "HELD"
        assert booking["total_uah"] == seat["price_uah"]

        # 2. Підтвердження
        r = client.post(f"/bookings/{booking_id}/confirm")
        assert r.status_code == 200
        confirmed = r.json()
        assert confirmed["status"] == "CONFIRMED"
        assert confirmed["total_uah"] == seat["price_uah"]

        # 3. Бронь у моєму списку, місце продане
        my_ids = [my_booking["id"] for my_booking in client.get("/bookings").json()]
        assert booking_id in my_ids
        seats = client.get(f"/sessions/{session_id}/seats").json()["seats"]
        assert next(place for place in seats if place["id"] == seat["id"])["state"] == "sold"

    finally:
        # 4. Прибирання
        if booking_id:
            client.post(f"/bookings/{booking_id}/cancel")
        client.close()