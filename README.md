# Smart Department Timetable Generator

A complete Flask + MongoDB web application for generating conflict-free department timetables.

## Features
- Login / Signup / Logout
- Session-based authentication
- Dashboard-driven timetable configuration
- Manual period timing input
- Working day selection (1-6 days)
- Lunch and break configuration
- Department, classes, subjects, and faculty setup
- Theory and Lab scheduling
- Conflict-aware timetable generation
- Timetable output dashboard with tabs
- Print and PDF export support

## Setup
1. Install Python 3.11+.
2. Start MongoDB locally or configure `mongodb+srv://rasettivijaykumar_db_user:<vijay12345>@cluster0.umh0bgi.mongodb.net/?appName=Cluster0MONGO_URI`.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Run the app:

```bash
python app.py
```

5. Open `http://127.0.0.1:5000/` in your browser.

## Environment
- `SECRET_KEY` optional secret for Flask sessions.
- `MONGO_URI` optional MongoDB connection string.

## MongoDB Collections
The app stores data in these collections:
- `users`
- `departments`
- `classes`
- `faculty`
- `subjects`
- `timetable_config`
- `generated_timetable`

## Notes
- The application stores configuration and generated timetables in MongoDB.
- Use the dashboard to build a complete department timetable and export it as PDF.
