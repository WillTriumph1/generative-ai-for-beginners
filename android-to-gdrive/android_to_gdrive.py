#!/usr/bin/env python3
"""
Copy a directory from an Android phone to a Google Drive folder.

Prerequisites:
  1. ADB installed and on PATH (https://developer.android.com/tools/adb)
  2. Android device connected via USB (with USB-debugging enabled) or WiFi ADB
  3. A Google Cloud project with the Drive API enabled and an OAuth 2.0
     Client-ID downloaded as ``credentials.json`` (place it next to this
     script or pass --credentials).

Usage examples:
  # Back up the camera roll to a "Phone Backup/Camera" folder on Drive
  python android_to_gdrive.py /sdcard/DCIM/Camera --drive-folder "Phone Backup/Camera"

  # Copy only .jpg and .mp4 files, skip files already on Drive
  python android_to_gdrive.py /sdcard/DCIM --drive-folder Backup --extensions .jpg .mp4 --skip-existing

  # Target a specific device when multiple are connected
  python android_to_gdrive.py /sdcard/Documents --drive-folder Documents --device SERIAL123
"""

import argparse
import mimetypes
import os
import pickle
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/drive.file"]
TOKEN_PATH = Path(__file__).with_name("token.pickle")


# ---------------------------------------------------------------------------
# ADB helpers
# ---------------------------------------------------------------------------

class ADBClient:
    """Thin wrapper around the ``adb`` command-line tool."""

    def __init__(self, device_id=None):
        self._base = ["adb"]
        if device_id:
            self._base.extend(["-s", device_id])

    def _run(self, args, check=True):
        result = subprocess.run(
            self._base + args,
            capture_output=True,
            text=True,
        )
        if check and result.returncode != 0:
            raise RuntimeError(
                f"adb command failed: {' '.join(self._base + args)}\n"
                f"stderr: {result.stderr.strip()}"
            )
        return result

    def check_connection(self):
        """Raise if no device is reachable."""
        result = self._run(["get-state"], check=False)
        if result.returncode != 0 or "device" not in result.stdout:
            raise RuntimeError(
                "No Android device found. Ensure USB debugging is enabled "
                "and the device is connected."
            )

    def list_files(self, remote_dir):
        """Return a list of absolute file paths under *remote_dir*."""
        result = self._run(
            ["shell", "find", remote_dir, "-type", "f", "2>/dev/null"]
        )
        paths = [
            line.strip()
            for line in result.stdout.splitlines()
            if line.strip()
        ]
        return sorted(paths)

    def pull(self, remote_path, local_path):
        """Pull a single file from the device to *local_path*."""
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        self._run(["pull", remote_path, local_path])


# ---------------------------------------------------------------------------
# Google Drive helpers
# ---------------------------------------------------------------------------

class DriveUploader:
    """Upload files to Google Drive, creating folders as needed."""

    FOLDER_MIME = "application/vnd.google-apps.folder"

    def __init__(self, credentials_file):
        self._service = self._authenticate(credentials_file)
        self._folder_id_cache = {}

    # -- auth ---------------------------------------------------------------

    def _authenticate(self, credentials_file):
        creds = None
        if TOKEN_PATH.exists():
            with open(TOKEN_PATH, "rb") as f:
                creds = pickle.load(f)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not Path(credentials_file).exists():
                    raise FileNotFoundError(
                        f"OAuth credentials file not found: {credentials_file}\n"
                        "Download it from the Google Cloud Console "
                        "(APIs & Services ▸ Credentials ▸ OAuth 2.0 Client IDs)."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(
                    credentials_file, SCOPES
                )
                creds = flow.run_local_server(port=0)
            with open(TOKEN_PATH, "wb") as f:
                pickle.dump(creds, f)

        return build("drive", "v3", credentials=creds)

    # -- folders ------------------------------------------------------------

    def get_or_create_folder(self, name, parent_id=None):
        """Return the Drive ID of *name* under *parent_id*, creating it if
        it does not yet exist.  Results are cached for the session."""
        cache_key = (name, parent_id)
        if cache_key in self._folder_id_cache:
            return self._folder_id_cache[cache_key]

        query = (
            f"name = '{name}' and mimeType = '{self.FOLDER_MIME}' "
            f"and trashed = false"
        )
        if parent_id:
            query += f" and '{parent_id}' in parents"

        results = (
            self._service.files()
            .list(q=query, spaces="drive", fields="files(id)")
            .execute()
        )
        files = results.get("files", [])

        if files:
            folder_id = files[0]["id"]
        else:
            metadata = {"name": name, "mimeType": self.FOLDER_MIME}
            if parent_id:
                metadata["parents"] = [parent_id]
            folder = (
                self._service.files()
                .create(body=metadata, fields="id")
                .execute()
            )
            folder_id = folder["id"]

        self._folder_id_cache[cache_key] = folder_id
        return folder_id

    def ensure_folder_path(self, path_parts):
        """Create (or look up) a nested folder chain and return the leaf ID.

        *path_parts* is a list like ``["Phone Backup", "Camera"]``.
        """
        parent_id = None
        for part in path_parts:
            parent_id = self.get_or_create_folder(part, parent_id)
        return parent_id

    # -- files --------------------------------------------------------------

    def file_exists(self, name, parent_id):
        """Return True if a file with *name* already exists in *parent_id*."""
        query = (
            f"name = '{name}' and '{parent_id}' in parents "
            f"and trashed = false "
            f"and mimeType != '{self.FOLDER_MIME}'"
        )
        results = (
            self._service.files()
            .list(q=query, spaces="drive", fields="files(id)", pageSize=1)
            .execute()
        )
        return len(results.get("files", [])) > 0

    def upload_file(self, local_path, parent_id, filename=None):
        """Upload *local_path* into the Drive folder *parent_id*."""
        name = filename or os.path.basename(local_path)
        mime_type, _ = mimetypes.guess_type(local_path)
        mime_type = mime_type or "application/octet-stream"

        metadata = {"name": name, "parents": [parent_id]}
        media = MediaFileUpload(local_path, mimetype=mime_type, resumable=True)

        request = self._service.files().create(
            body=metadata, media_body=media, fields="id,name,size"
        )

        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                pct = int(status.progress() * 100)
                print(f"    uploading {name}: {pct}%", end="\r")

        size = response.get("size", "?")
        print(f"    ✓ {name} ({_human_size(int(size) if size != '?' else 0)})")
        return response["id"]


# ---------------------------------------------------------------------------
# Main logic
# ---------------------------------------------------------------------------

def _human_size(nbytes):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if nbytes < 1024:
            return f"{nbytes:.1f} {unit}"
        nbytes /= 1024
    return f"{nbytes:.1f} PB"


def copy_directory(
    android_path,
    drive_folder,
    device_id=None,
    credentials_file="credentials.json",
    extensions=None,
    skip_existing=False,
    dry_run=False,
):
    """Pull *android_path* from the connected device and upload it to
    *drive_folder* on Google Drive, preserving the sub-directory structure.
    """
    adb = ADBClient(device_id)
    print("Checking device connection …")
    adb.check_connection()

    print(f"Listing files under {android_path} …")
    remote_files = adb.list_files(android_path)
    if not remote_files:
        print("No files found on the device at that path.")
        return

    if extensions:
        ext_set = {e if e.startswith(".") else f".{e}" for e in extensions}
        remote_files = [
            f for f in remote_files
            if PurePosixPath(f).suffix.lower() in ext_set
        ]

    print(f"Found {len(remote_files)} file(s) to copy.")

    if dry_run:
        for f in remote_files:
            print(f"  [dry-run] {f}")
        return

    drive = DriveUploader(credentials_file)

    drive_parts = [p for p in drive_folder.replace("\\", "/").split("/") if p]
    base_folder_id = drive.ensure_folder_path(drive_parts)

    android_base = PurePosixPath(android_path)
    tmp_dir = tempfile.mkdtemp(prefix="android2gdrive_")

    try:
        for i, remote_file in enumerate(remote_files, 1):
            rel = PurePosixPath(remote_file).relative_to(android_base)
            print(f"[{i}/{len(remote_files)}] {rel}")

            sub_parts = list(rel.parent.parts)
            if sub_parts:
                parent_id = drive.ensure_folder_path(
                    drive_parts + list(sub_parts)
                )
            else:
                parent_id = base_folder_id

            filename = rel.name

            if skip_existing and drive.file_exists(filename, parent_id):
                print(f"    ⏭ already exists on Drive, skipping")
                continue

            local_path = os.path.join(tmp_dir, *rel.parts)
            adb.pull(remote_file, local_path)
            drive.upload_file(local_path, parent_id, filename)

    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    print("\nDone — all files copied to Google Drive.")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Copy a directory from an Android phone to Google Drive.",
    )
    parser.add_argument(
        "android_path",
        help="Absolute path on the Android device (e.g. /sdcard/DCIM/Camera)",
    )
    parser.add_argument(
        "--drive-folder",
        required=True,
        help='Destination folder path on Google Drive (e.g. "Phone Backup/Camera")',
    )
    parser.add_argument(
        "--device",
        default=None,
        help="ADB device serial (for when multiple devices are connected)",
    )
    parser.add_argument(
        "--credentials",
        default="credentials.json",
        help="Path to the Google OAuth2 client-secrets JSON file (default: credentials.json)",
    )
    parser.add_argument(
        "--extensions",
        nargs="+",
        default=None,
        help="Only copy files with these extensions (e.g. .jpg .mp4)",
    )
    parser.add_argument(
        "--skip-existing",
        action="store_true",
        help="Skip files that already exist in the Drive destination",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List files that would be copied without actually copying them",
    )
    args = parser.parse_args()

    try:
        copy_directory(
            android_path=args.android_path,
            drive_folder=args.drive_folder,
            device_id=args.device,
            credentials_file=args.credentials,
            extensions=args.extensions,
            skip_existing=args.skip_existing,
            dry_run=args.dry_run,
        )
    except KeyboardInterrupt:
        print("\nAborted.")
        sys.exit(130)
    except Exception as exc:
        print(f"\nError: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
