"""Verify a running NeuralRank instance against its configured database."""
import argparse
import os
import secrets
import uuid
from urllib.parse import urlparse

import httpx
from app import database


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--require-postgres", action="store_true")
    args = parser.parse_args()
    if args.require_postgres and not database.DATABASE_URL:
        raise SystemExit("DATABASE_URL missing; refusing to test SQLite instead of PostgreSQL.")
    backend = "PostgreSQL" if database.DATABASE_URL else "SQLite"
    username = "nr_smoke_" + uuid.uuid4().hex[:16]
    payload = {"username": username, "password": secrets.token_urlsafe(24),
               "invite": os.getenv("NR_INVITE_CODE", "")}
    user_id = None
    local = urlparse(args.url).hostname in {"127.0.0.1", "localhost", "::1"}
    with httpx.Client(base_url=args.url, headers={"X-NeuralRank-Request": "1"}, timeout=20, trust_env=not local) as client:
        try:
            response = client.get("/healthz")
            response.raise_for_status()
            assert response.json() == {"status": "ok"}
            print("PASS: HTTP /healthz")
            response = client.post("/api/auth/register", json=payload)
            response.raise_for_status()
            user = response.json()["user"]
            assert user["username"] == username
            user_id = user["id"]
            print("PASS: account registration")
            client.post("/api/review/i002").raise_for_status()
            assert "i002" in client.get("/api/progress").json()["reviewed"]
            print("PASS: save and retrieve review")
            client.post("/api/auth/logout").raise_for_status()
            assert client.get("/api/me").json()["user"] is None
            client.post("/api/auth/login", json=payload).raise_for_status()
            assert "i002" in client.get("/api/progress").json()["reviewed"]
            print("PASS: logout, login and persistent review")
            with database.connect() as db:
                row = db.execute("SELECT item FROM reviewed WHERE user_id=? AND item=?", (user_id, "i002")).fetchone()
                assert row is not None, "The running server is not writing to the configured database."
            print(f"PASS: direct {backend} read verifies the HTTP write")
        finally:
            if user_id:
                with database.connect() as db:
                    # Only remove this randomly named smoke-test account and its rows.
                    if db.execute("SELECT id FROM users WHERE id=? AND username=?", (user_id, username)).fetchone():
                        for table in ("reviewed", "submissions", "sessions"):
                            db.execute(f"DELETE FROM {table} WHERE user_id=?", (user_id,))
                        db.execute("DELETE FROM users WHERE id=?", (user_id,))
                print("Smoke-test account cleaned up")


if __name__ == "__main__":
    main()
