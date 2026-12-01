#!/usr/bin/env python3
"""One-shot, tightly scoped live Auth/RLS QA. Creates then removes its own test user.

Run only in a trusted CI runner with SUPABASE_SECRET_KEY set. Public registration
and Survivor Week 1 must remain closed. Never use an existing player's account.
"""

import os
import re
import secrets
import uuid
from pathlib import Path

import requests


SUPABASE_URL = "https://tqjlcetusgtoaawkrzbq.supabase.co"


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def api(method, path, *, key, token=None, data=None, expected=(200,)):
    headers = {
        "apikey": key,
        "Authorization": "Bearer " + (token or key),
        "Content-Type": "application/json",
        "User-Agent": "big-ten-survivor-ci-auth-qa/1.0",
    }
    response = requests.request(
        method,
        SUPABASE_URL + path,
        headers=headers,
        json=data,
        timeout=25,
    )
    require(
        response.status_code in expected,
        f"{method} {path.split('?')[0]}: unexpected HTTP {response.status_code}",
    )
    try:
        return response.json()
    except ValueError:
        return {}


def main():
    secret = os.environ["SUPABASE_SECRET_KEY"]
    require(secret.startswith("sb_secret_"), "Expected a new-format secret key")
    config = Path("app-config.js").read_text(encoding="utf-8")
    key_match = re.search(r"sb_publishable_[A-Za-z0-9_-]+", config)
    require(key_match is not None, "Missing public key in app config")
    public_key = key_match.group(0)

    # Enforce the no-launch boundary before doing anything persistent.
    weeks = api(
        "GET", "/rest/v1/weeks?week=eq.1&select=opens_at",
        key=public_key,
    )
    require(len(weeks) == 1 and weeks[0]["opens_at"] is None,
            "Week 1 must remain closed for this QA")

    marker = uuid.uuid4().hex[:12]
    email = f"qa-bten-{marker}@example.invalid"
    password = secrets.token_urlsafe(32)
    player_name = f"QA Temporary {marker}"
    created_id = None
    try:
        # Admin creation bypasses the intentionally disabled public signup.
        created = api(
            "POST", "/auth/v1/admin/users", key=secret,
            data={
                "email": email,
                "password": password,
                "email_confirm": True,
                "user_metadata": {"name": player_name, "fan_of": "Northwestern"},
            },
            expected=(200, 201),
        )
        created_id = created.get("id")
        require(bool(created_id), "Auth admin creation returned no user ID")

        token_response = api(
            "POST", "/auth/v1/token?grant_type=password", key=public_key,
            data={"email": email, "password": password},
        )
        user_token = token_response.get("access_token")
        require(bool(user_token), "Real password login did not return a session")
        require(token_response.get("user", {}).get("id") == created_id,
                "Real password login returned the wrong identity")

        profile = api("POST", "/rest/v1/rpc/get_my_profile",
                      key=public_key, token=user_token, data={})
        require(len(profile) == 1, "Profile trigger did not create a player")
        require(profile[0]["player_id"] == created_id,
                "Player profile does not belong to the Auth user")
        require(profile[0]["player_name"] == player_name,
                "Name metadata was not stored in player profile")
        require(profile[0]["fan_of"] == "Northwestern",
                "Fandom metadata was not stored in player profile")

        mine = api("POST", "/rest/v1/rpc/get_my_picks",
                   key=public_key, token=user_token, data={})
        require(mine == [], "Temporary account unexpectedly has picks")

        # Verify the actual Data API/RPC perimeter, not just SQL GRANTs.
        api("GET", "/rest/v1/players?select=id", key=public_key,
            expected=(401, 403))
        api("GET", "/rest/v1/picks?select=id", key=public_key,
            token=user_token, expected=(401, 403))
        api("GET", "/rest/v1/admins?select=user_id", key=public_key,
            token=user_token, expected=(401, 403))
        api("POST", "/rest/v1/rpc/submit_pick", key=public_key,
            data={"p_week": 1, "p_team": "Illinois"}, expected=(401, 403))

        # This real user must not be able to pick before the approved opening.
        locked = api(
            "POST", "/rest/v1/rpc/submit_pick", key=public_key,
            token=user_token, data={"p_week": 1, "p_team": "Illinois"},
            expected=(400, 403),
        )
        require("picks are not open" in locked.get("message", ""),
                "Week 1 protection did not reject an authenticated pick")

        admin_denied = api(
            "POST", "/rest/v1/rpc/admin_get_all_picks", key=public_key,
            token=user_token, data={}, expected=(400, 403),
        )
        require("not authorized" in admin_denied.get("message", ""),
                "Non-commissioner obtained admin access")

        public_list = api("POST", "/rest/v1/rpc/get_public_players",
                          key=public_key, data={})
        require(not any(p["player_id"] == created_id for p in public_list),
                "An account without a Week 1 pick appeared on the public board")
        print("PASS: real login, profile trigger, fandom, own-pick read, ")
        print("      closed-week rejection, anonymous access, and admin denial")
    finally:
        if created_id is not None:
            api("DELETE", f"/auth/v1/admin/users/{created_id}", key=secret,
                expected=(200, 204))
            # ON DELETE CASCADE must remove our profile as well.
            remaining = api(
                "GET", f"/rest/v1/players?id=eq.{created_id}&select=id",
                key=secret,
            )
            require(remaining == [], "Test profile was not removed; investigate")
            print("PASS: temporary Auth account and profile removed")


if __name__ == "__main__":
    main()
