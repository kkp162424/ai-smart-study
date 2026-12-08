# AI SMART STUDY — Web Edition

A responsive Flask website adapted from the uploaded Tkinter AI SMART STUDY project. It keeps the six original learning areas: AI Personal Tutor, Smart Notes, AI Quiz Generator, Smart Flashcards, Study Planner, and Study Progress Tracker. It also retains student registration/login with password hashing and adds per-student persistent SQLite storage for notes, tasks, and progress.

## Run locally on Windows

1. Install Python 3.10 or newer from https://www.python.org/downloads/ (enable **Add Python to PATH**).
2. Extract this ZIP to a normal folder, for example `C:\AI_SMART_STUDY_WEB`.
3. Open that folder in PyCharm.
4. Open PyCharm Terminal (**View → Tool Windows → Terminal**) and run:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\activate
   pip install -r requirements.txt
   py app.py
   ```

5. Open `http://127.0.0.1:5000` in Chrome. Register a new web account, then log in.
6. To open it from another device on the same Wi-Fi, run `ipconfig`, find your IPv4 address, and visit `http://YOUR-IP:5000` on the phone. Windows Firewall may ask permission. This is local-network access only, not public hosting.

## Deploy to Render

1. Push the extracted project to a GitHub repository.
2. In Render, create **New → Web Service** and connect that repository.
3. Runtime: Python. Build command: `pip install -r requirements.txt`.
4. Start command: `gunicorn app:app`.
5. Add environment variable `SECRET_KEY` with a long random value.
6. Add a persistent disk mounted at `/var/data` and set `DATABASE_PATH=/var/data/study_web.db` so student accounts and study data survive redeploys. Choose a paid/persistent-storage option supported by your Render plan.
7. Deploy, then open the Render URL on your Android phone in Chrome.

## Notes about features

- **Student login/register:** working; passwords are stored as Werkzeug password hashes.
- **Smart Notes:** saves notes to the signed-in student's SQLite records.
- **Study Planner:** adds, completes, and deletes tasks saved per student.
- **Study Progress Tracker:** stores a percentage from 0 to 100 per student.
- **Quiz:** includes the sample-style Python/AI/HTML quiz and checks answers. It is a fixed starter quiz, not AI-generated yet.
- **Flashcards:** includes starter cards with reveal/next controls.
- **AI Personal Tutor:** currently a clearly labelled demo guidance response. The uploaded project itself said a real AI API connection was still needed. To enable live AI answers, integrate an AI provider server-side and store its API key as a private hosting environment variable; never put API keys in browser JavaScript.

## Database migration

The uploaded project included a local `students.db`. It is intentionally **not** copied into this distributable ZIP because it may contain private student records. This web edition starts with a fresh `study_web.db`; students should register again. The original desktop project and its database are not modified.

## Security before public use

Use HTTPS, set a strong `SECRET_KEY`, configure a persistent database, and add CSRF protection/rate limiting before a production launch. The included app is a learning-project starter, not a security-audited school platform.
