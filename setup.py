"""
setup.py — one-time setup script for the multi-agent productivity system.

Run this before starting the app for the first time:
    python setup.py

What it does:
  1. Creates the credentials/ directory
  2. Copies .env.example → .env (if .env doesn't exist)
  3. Initialises the SQLite database (tasks table)
  4. Verifies required .env variables are set
  5. Prints next steps
"""

import os
import shutil
import sys


def check(condition: bool, message: str):
    symbol = "✓" if condition else "✗"
    print(f"  {symbol}  {message}")
    return condition


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    print("\n=== Multi-Agent Productivity System — Setup ===\n")

    # 1. Create directories
    os.makedirs(os.path.join(base, "credentials"), exist_ok=True)
    check(True, "credentials/ directory ready")

    # 2. Copy .env.example → .env
    env_example = os.path.join(base, ".env.example")
    env_file = os.path.join(base, ".env")
    if not os.path.exists(env_file):
        shutil.copy(env_example, env_file)
        check(True, ".env created from .env.example — fill in your keys")
    else:
        check(True, ".env already exists")

    # 3. Initialise SQLite database
    try:
        from dotenv import load_dotenv
        load_dotenv(env_file)
        from database.init_db import init_db
        init_db()
        check(True, "SQLite database initialised (productivity.db)")
    except Exception as e:
        check(False, f"Database init failed: {e}")

    # 4. Verify .env keys
    from dotenv import load_dotenv
    load_dotenv(env_file)

    print("\n--- Checking .env configuration ---")
    keys_ok = True
    required_keys = [
        ("GCP_PROJECT_ID", "Your GCP project ID (GCP Console → project selector)"),
        ("GOOGLE_CLOUD_PROJECT", "Same GCP project ID (used by ADK for Vertex AI)"),
    ]
    for key, hint in required_keys:
        val = os.getenv(key, "")
        ok = bool(val) and not val.startswith("your_") and not val.endswith("_here")
        if not check(ok, f"{key} — {hint}"):
            keys_ok = False

    # Warn about credential files
    print("\n--- Checking credential files ---")
    cred_files = [
        ("GOOGLE_CREDENTIALS_PATH", "Google Calendar OAuth client JSON"),
    ]
    for env_var, label in cred_files:
        path = os.getenv(env_var, "")
        exists = bool(path) and os.path.exists(os.path.join(base, path))
        check(exists, f"{label} ({path})")

    # Check ADC
    adc_path = os.path.expandvars(r"%APPDATA%\gcloud\application_default_credentials.json")
    adc_ok = os.path.exists(adc_path) or bool(os.getenv("GOOGLE_APPLICATION_CREDENTIALS"))
    check(adc_ok, "Application Default Credentials (run: gcloud auth application-default login)")

    # 5. Print next steps
    print("\n--- Next Steps ---")
    if not keys_ok:
        print("  1. Edit .env and fill in GCP_PROJECT_ID and GOOGLE_CLOUD_PROJECT")
    print("  2. Run once: gcloud auth application-default login  (covers Vertex AI + Firestore)")
    print("  3. Enable APIs in GCP Console: Vertex AI API, Cloud Firestore API, Google Calendar API")
    print("  4. Create a Firestore database: GCP Console → Firestore → Create database (Native mode)")
    print("  5. Place credentials/credentials.json (Google Calendar OAuth 2.0 client JSON)")
    print("  6. Run:  .venv\\Scripts\\adk web --no-reload")
    print("     Then open:  http://localhost:8000\n")
    print("  First calendar tool call will open a browser for one-time OAuth consent.")
    print("  Token is saved to credentials/token.json automatically.\n")


if __name__ == "__main__":
    main()
