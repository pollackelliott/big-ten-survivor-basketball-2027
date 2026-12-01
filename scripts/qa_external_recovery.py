#!/usr/bin/env python3
"""One-shot external recovery-email QA. Run only in trusted GitHub Actions.

Creates a tagged temporary Auth user at the commissioner's approved dotless
Gmail alias, requests exactly one recovery email, and leaves the account
available for a real reset-link/password-change test. No picks are submitted.
"""
import os
import re
import secrets
from pathlib import Path
from urllib.parse import quote

import requests

URL = "https://tqjlcetusgtoaawkrzbq.supabase.co"
REDIRECT = "https://pollackelliott.github.io/big-ten-survivor-basketball-2027/"
EMAIL = "pollackelliott@gmail.com"
MARKER = "big_ten_basketball_2027_external_recovery_qa"


def request(method, path, key, *, data=None):
    response = requests.request(
        method,
        URL + path,
        headers={
            "apikey": key,
            "Authorization": "Bearer " + key,
            "Content-Type": "application/json",
            "User-Agent": "big-ten-basketball-recovery-qa/1.0",
        },
        json=data,
        timeout=25,
    )
    return response


def main():
    secret = os.environ["SUPABASE_SECRET_KEY"]
    assert secret.startswith("sb_secret_"), "Expected Supabase secret key in CI"
    config = Path("app-config.js").read_text(encoding="utf-8")
    match = re.search(r"sb_publishable_[A-Za-z0-9_-]+", config)
    assert match, "Browser-safe publishable key missing"
    public = match.group(0)

    weeks = request("GET", "/rest/v1/weeks?week=eq.1&select=opens_at", public)
    assert weeks.status_code == 200, f"Read-only week check HTTP {weeks.status_code}"
    assert len(weeks.json()) == 1 and weeks.json()[0]["opens_at"] is None, (
        "Refusing to run: Week 1 is not closed"
    )

    test_user_id = None
    recovery_requested = False
    try:
        created = request(
            "POST", "/auth/v1/admin/users", secret,
            data={
                "email": EMAIL,
                "password": secrets.token_urlsafe(32),
                "email_confirm": True,
                "user_metadata": {
                    "name": "QA Password Recovery - Temporary",
                    "fan_of": "Northwestern",
                    "qa_marker": MARKER,
                },
            },
        )
        assert created.status_code in (200, 201), (
            f"Test Auth account create HTTP {created.status_code}"
        )
        test_user_id = created.json().get("id")
        assert test_user_id, "No Auth user id returned"

        reset = request(
            "POST",
            "/auth/v1/recover?redirect_to=" + quote(REDIRECT, safe=""),
            public,
            data={"email": EMAIL},
        )
        assert reset.status_code == 200, (
            f"Recovery request HTTP {reset.status_code}"
        )
        recovery_requested = True
        print("PASS: ordinary-user reset requested, HTTP 200")
        print("QA account id: " + test_user_id)
        print("QA recipient: " + EMAIL)
        print("Redirect requested: " + REDIRECT)
        print("Account intentionally retained pending actual inbox/link test.")
        print("Receipt and password update are NOT verified by HTTP 200.")
    finally:
        if test_user_id and not recovery_requested:
            removed = request(
                "DELETE", "/auth/v1/admin/users/" + test_user_id, secret
            )
            assert removed.status_code in (200, 204), (
                f"Test account cleanup HTTP {removed.status_code}"
            )
            print("PASS: failed-send test account removed")


if __name__ == "__main__":
    main()
