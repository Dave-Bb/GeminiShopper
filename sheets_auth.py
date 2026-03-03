"""Google OAuth 2.0 authentication with OS keyring storage."""

import json
import asyncio
import os
import threading
from typing import Optional

import keyring
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.readonly",
]
KEYRING_SERVICE = "GeminiShop"
KEYRING_KEY_TOKEN = "google_oauth_token"
CREDENTIALS_FILE = "credentials.json"


class SheetsAuth:
    """Manages Google OAuth credentials with OS keyring storage.

    Tokens are stored in Windows Credential Manager (or macOS Keychain / Linux
    Secret Service). No plaintext token files are written to disk.
    """

    def __init__(self):
        self._credentials: Optional[Credentials] = None
        self._oauth_server = None  # track the local server for cleanup

    @property
    def is_authenticated(self) -> bool:
        return self._credentials is not None and self._credentials.valid

    @property
    def credentials(self) -> Optional[Credentials]:
        return self._credentials

    def load_from_keyring(self) -> bool:
        """Try to restore credentials from OS keyring. Returns True if valid."""
        try:
            stored = keyring.get_password(KEYRING_SERVICE, KEYRING_KEY_TOKEN)
            if not stored:
                return False
            token_data = json.loads(stored)
            self._credentials = Credentials.from_authorized_user_info(
                token_data, SCOPES
            )
            if self._credentials.expired and self._credentials.refresh_token:
                self._credentials.refresh(Request())
                self._save_to_keyring()
            return self._credentials.valid
        except Exception as e:
            print(f"[SHEETS_AUTH] Failed to load from keyring: {e}")
            self._credentials = None
            return False

    async def authenticate_interactive(self) -> bool:
        """Run the browser-based OAuth flow in a background thread.

        Opens the user's default browser to the Google consent screen.
        The local server uses daemon threads so it won't block app exit.
        Returns True on success.
        """
        if not os.path.exists(CREDENTIALS_FILE):
            print(f"[SHEETS_AUTH] {CREDENTIALS_FILE} not found")
            return False
        try:
            creds = await asyncio.to_thread(self._run_flow)
            if creds:
                self._credentials = creds
                self._save_to_keyring()
                return True
            return False
        except Exception as e:
            print(f"[SHEETS_AUTH] OAuth flow failed: {e}")
            return False

    def sign_out(self):
        """Clear credentials from memory and OS keyring."""
        self._credentials = None
        try:
            keyring.delete_password(KEYRING_SERVICE, KEYRING_KEY_TOKEN)
        except keyring.errors.PasswordDeleteError:
            pass

    def shutdown(self):
        """Stop the OAuth local server if it's still running."""
        if self._oauth_server:
            try:
                self._oauth_server.shutdown()
            except Exception:
                pass
            self._oauth_server = None

    # ------------------------------------------------------------------
    def _run_flow(self) -> Optional[Credentials]:
        """Blocking OAuth flow — opens browser, waits for redirect."""
        flow = InstalledAppFlow.from_client_secrets_file(
            CREDENTIALS_FILE, SCOPES
        )
        # Use run_local_server but grab the wsgiref server so we can
        # shut it down if the app is closed during auth.
        # The open_browser=True default opens the consent URL automatically.
        import wsgiref.simple_server

        _original_make_server = wsgiref.simple_server.make_server
        auth_self = self

        def _patched_make_server(*args, **kwargs):
            server = _original_make_server(*args, **kwargs)
            # Make the server use daemon threads so it won't block exit
            server.daemon_threads = True
            auth_self._oauth_server = server
            return server

        wsgiref.simple_server.make_server = _patched_make_server
        try:
            creds = flow.run_local_server(
                port=8090,
                prompt="consent",
                success_message=(
                    "Authentication successful! You can close this tab and "
                    "return to GeminiShop."
                ),
            )
        finally:
            wsgiref.simple_server.make_server = _original_make_server
            self._oauth_server = None

        return creds

    def _save_to_keyring(self):
        """Persist credentials to OS keyring."""
        if not self._credentials:
            return
        token_data = {
            "token": self._credentials.token,
            "refresh_token": self._credentials.refresh_token,
            "token_uri": self._credentials.token_uri,
            "client_id": self._credentials.client_id,
            "client_secret": self._credentials.client_secret,
            "scopes": list(self._credentials.scopes or SCOPES),
        }
        keyring.set_password(
            KEYRING_SERVICE, KEYRING_KEY_TOKEN, json.dumps(token_data)
        )
