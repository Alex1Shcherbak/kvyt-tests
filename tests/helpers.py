import uuid
import httpx

BASE_URL = "http://localhost:8080/api/v1"


def new_customer():
    client = httpx.Client(base_url=BASE_URL)
    uid = uuid.uuid4().hex[:8]
    email = f"student+{uid}@kvyt.local"
    password = f"Passw0rd!_{uid}"

    r = client.post(
        "/auth/register",
        json={"email": email, "password": password, "full_name": f"Student {uid}"},
    )
    assert r.status_code == 201

    r = client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200
    client.headers["Authorization"] = "Bearer " + r.json()["access_token"]
    return client


def free_seat(client):
    event_id = client.get("/events").json()["items"][0]["id"]
    session_id = client.get(f"/events/{event_id}/sessions").json()[0]["id"]
    seats = client.get(f"/sessions/{session_id}/seats").json()["seats"]
    return session_id, next(place for place in seats if place["state"] == "available")