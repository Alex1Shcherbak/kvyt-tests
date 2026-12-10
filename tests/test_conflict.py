from helpers import new_customer, free_seat


def test_booking_conflict():
    client_1 = new_customer()
    client_2 = new_customer()
    booking_1_id = None
    booking_2_id = None

    try:
        session_id, seat = free_seat(client_1)

        # 1. Перший покупець бронює місце
        r = client_1.post("/bookings", json={"session_id": session_id, "seat_ids": [seat["id"]]})
        assert r.status_code == 201
        booking_1 = r.json()
        booking_1_id = booking_1["id"]
        assert booking_1["status"] == "HELD"

        # 2. Другий покупець намагається забронювати те саме місце → 409 і error.code
        r = client_2.post("/bookings", json={"session_id": session_id, "seat_ids": [seat["id"]]})
        if r.status_code == 201:
            booking_2_id = r.json().get("id")

        assert r.status_code == 409
        assert r.json()["error"]["code"] == "seat_already_held"

    finally:
        # 3. Прибирання
        if booking_1_id:
            client_1.post(f"/bookings/{booking_1_id}/cancel")
        if booking_2_id:
            client_2.post(f"/bookings/{booking_2_id}/cancel")
        client_1.close()
        client_2.close()