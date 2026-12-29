# CampusConnect API

Flask API for CampusConnect event and registration data, backed by Supabase.

## Local setup

1. Create and activate a Python 3.12 virtual environment in `backend`.
2. Install dependencies with `pip install -r requirements.txt`.
3. Copy `backend/.env.example` to `backend/.env` and set your Supabase project URL and publishable key.
4. Start the development server from `backend` with `python app.py`.

The API expects Supabase tables and access policies for `events`, `registrations`, and `users` to be configured in the Supabase project.

## Render deployment

The root `render.yaml` defines a Python web service rooted at `backend`. Connect this GitHub repository to Render as a Blueprint and provide `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` as service environment variables when prompted. Render installs `backend/requirements.txt` and serves `app:app` with Gunicorn.

Do not commit `.env` files, virtual environments, or Supabase credentials. The `.env.example` file contains placeholders only.
