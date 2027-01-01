# ArtHaven
*Paint your thoughts.*

A privacy-focused mood wall by Art Jhon Apugan (Web Development final project).

Stack: HTML, CSS, JavaScript (fetch), FastAPI, SQLite, JWT.

## Run (Windows)
    py -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python -m uvicorn main:app --reload

Open http://127.0.0.1:8000 (API docs at /docs).

## Features
- Sign up, log in, log out
- Pin, edit and delete color-coded mood notes
- Filter by mood and give hearts

## Security
- Authentication: passwords are salted and hashed with scrypt; login returns a 2-hour JWT.
- Authorization: you can edit or delete only your own notes (others get 403).
