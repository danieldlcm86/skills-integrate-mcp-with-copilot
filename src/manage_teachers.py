import argparse
import getpass
import json
import os
from pathlib import Path
import tempfile

from .teacher_auth import hash_password, load_teacher_credentials


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create or update a teacher login for the activities app."
    )
    parser.add_argument("username", help="Teacher username")
    args = parser.parse_args()

    if not args.username.strip() or args.username != args.username.strip():
        parser.error("Username must not be empty or have surrounding whitespace")

    password = getpass.getpass("Teacher password: ")
    if len(password) < 12:
        parser.error("Password must be at least 12 characters")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        parser.error("Passwords do not match")

    credentials_path = Path(
        os.environ.get(
            "TEACHER_CREDENTIALS_FILE",
            Path(__file__).parent / "teacher_credentials.json",
        )
    )
    credentials_path.parent.mkdir(parents=True, exist_ok=True)
    credentials = load_teacher_credentials(credentials_path)
    credentials[args.username] = hash_password(password)

    with tempfile.NamedTemporaryFile(
        "w",
        encoding="utf-8",
        dir=credentials_path.parent,
        delete=False,
    ) as credentials_file:
        json.dump(credentials, credentials_file, indent=2)
        credentials_file.write("\n")
        temporary_path = Path(credentials_file.name)

    os.chmod(temporary_path, 0o600)
    temporary_path.replace(credentials_path)
    print(f"Teacher account saved to {credentials_path}. Restart the app to load it.")


if __name__ == "__main__":
    main()
