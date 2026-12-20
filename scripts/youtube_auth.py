"""Run ONCE on your own computer to get a YouTube refresh token for GitHub Secrets.

    pip install google-auth-oauthlib
    python scripts/youtube_auth.py path/to/client_secret.json

A browser opens: sign in with the Google account that owns the channel and allow access.
The script prints the three values to store as repository secrets. Don't commit them.
"""
import json
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl"]


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    secrets_file = sys.argv[1]
    flow = InstalledAppFlow.from_client_secrets_file(secrets_file, SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    client = json.load(open(secrets_file))["installed"]
    print("\nAdd these as GitHub repository secrets (Settings → Secrets and variables → Actions):\n")
    print(f"YT_CLIENT_ID      = {client['client_id']}")
    print(f"YT_CLIENT_SECRET  = {client['client_secret']}")
    print(f"YT_REFRESH_TOKEN  = {creds.refresh_token}")


if __name__ == "__main__":
    main()
