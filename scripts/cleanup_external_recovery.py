#!/usr/bin/env python3
"""Remove only the tagged December 2026 ordinary-player recovery QA account.

Runs in trusted CI with SUPABASE_SECRET_KEY; refuses to delete any account
whose ID, exact email, and QA metadata marker do not all match.
"""
import os
import requests

URL = "https://tqjlcetusgtoaawkrzbq.supabase.co"
TARGET = "6de84613-1631-4497-9450-048c717787bc"
EMAIL = "pollackelliott@gmail.com"
MARKER = "big_ten_basketball_2027_external_recovery_qa"


def request(method, path, key):
    return requests.request(
        method,
        URL + path,
        headers={
            "apikey": key,
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
            "User-Agent": "big-ten-basketball-qa-cleanup/1.0",
        },
        timeout=25,
    )


def main():
    secret = os.environ["SUPABASE_SECRET_KEY"]
    assert secret.startswith("sb_secret_"), "Expected CI-only secret key"

    user = request("GET", f"/auth/v1/admin/users/{TARGET}", secret)
    assert user.status_code == 200, f"Fetch tagged user HTTP {user.status_code}"
    record = user.json()
    assert record.get("id") == TARGET, "Unexpected Auth id"
    assert record.get("email") == EMAIL, "Wrong email; refusing deletion"
    assert record.get("user_metadata", {}).get("qa_marker") == MARKER, (
        "Wrong metadata marker; refusing deletion"
    )

    picks = request(
        "GET", f"/rest/v1/picks?player_id=eq.{TARGET}&select=id", secret
    )
    assert picks.status_code == 200 and picks.json() == [], (
        "Refusing to delete a player with picks"
    )
    admins = request(
        "GET", f"/rest/v1/admins?user_id=eq.{TARGET}&select=user_id", secret
    )
    assert admins.status_code == 200 and admins.json() == [], (
        "Refusing to delete an admin"
    )

    deleted = request("DELETE", f"/auth/v1/admin/users/{TARGET}", secret)
    assert deleted.status_code in (200, 204), (
        f"Delete tagged user HTTP {deleted.status_code}"
    )
    print("PASS: exact tagged recovery test Auth account deleted")
    remaining = request(
        "GET", f"/rest/v1/players?id=eq.{TARGET}&select=id", secret
    )
    assert remaining.status_code == 200 and remaining.json() == [], (
        "Orphaned QA player profile remains"
    )
    print("PASS: cascading QA player profile deleted; no picks existed")


if __name__ == "__main__":
    main()
