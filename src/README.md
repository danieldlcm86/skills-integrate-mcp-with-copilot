# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Teacher login to sign students up for and unregister students from activities

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Run the application:

   ```
   python app.py
   ```

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| POST   | `/auth/login`                                                     | Log in as a teacher                                                 |
| GET    | `/auth/status`                                                    | Check whether the current browser is logged in as a teacher         |
| POST   | `/auth/logout`                                                    | Log out                                                             |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | (Teacher only) Sign up for an activity                              |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | (Teacher only) Unregister a student                                |

## Teacher accounts

Create a teacher account from the repository root. You will be prompted for a
password twice; only a PBKDF2 password hash and its random salt are written to
`src/teacher_credentials.json`, which is excluded from Git:

```
python -m src.manage_teachers add teacher-username
```

Passwords must be at least 12 characters long. Restart the application after
adding or changing accounts. To use a different credentials file, set
`TEACHER_CREDENTIALS_FILE` before starting the app.

The login cookie is HTTP-only, signed, and expires after eight hours. Set a
stable, random `SESSION_SECRET` in the environment so logins remain valid after
app restarts. For an HTTPS deployment, also set `COOKIE_SECURE=true`; leave it
unset for local HTTP development. Without `SESSION_SECRET`, the app generates
a temporary key and logs a warning.

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

All data is stored in memory, which means data will be reset when the server restarts.
