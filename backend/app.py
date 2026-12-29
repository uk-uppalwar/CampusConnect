import os
from uuid import UUID

from flask import Flask, jsonify, request
from postgrest import APIError
from supabase import Client, create_client
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

supabase_url = os.environ.get("SUPABASE_URL")
supabase_key = os.environ.get("SUPABASE_PUBLISHABLE_KEY")
if not supabase_url or not supabase_key:
    raise RuntimeError("SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY must be set")

supabase: Client = create_client(supabase_url, supabase_key)


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    response.headers["Access-Control-Max-Age"] = "86400"
    return response


def api_error(error, status=500):
    return jsonify({"error": str(getattr(error, "message", error))}), status


def valid_uuid(value):
    try:
        return str(UUID(str(value)))
    except (ValueError, TypeError, AttributeError):
        return None


@app.get("/api/events")
def list_events():
    try:
        result = supabase.table("events").select("*").execute()
        return jsonify(result.data), 200
    except APIError as error:
        return api_error(error)


@app.get("/api/events/<event_id>")
def get_event(event_id):
    event_id = valid_uuid(event_id)
    if not event_id:
        return jsonify({"error": "event id must be a valid UUID"}), 400
    try:
        result = (
            supabase.table("events")
            .select("*")
            .eq("id", event_id)
            .maybe_single()
            .execute()
        )
        if not result.data:
            return jsonify({"error": "event not found"}), 404
        return jsonify(result.data), 200
    except APIError as error:
        return api_error(error)


@app.post("/api/registrations")
def create_registration():
    body = request.get_json(silent=True) or {}
    user_id = valid_uuid(body.get("user_id"))
    event_id = valid_uuid(body.get("event_id"))
    if not user_id or not event_id:
        return jsonify({"error": "user_id and event_id must be valid UUIDs"}), 400

    try:
        event_result = (
            supabase.table("events")
            .select("id,capacity,status")
            .eq("id", event_id)
            .maybe_single()
            .execute()
        )
        if not event_result.data:
            return jsonify({"error": "event not found"}), 404

        existing = (
            supabase.table("registrations")
            .select("id")
            .eq("user_id", user_id)
            .eq("event_id", event_id)
            .limit(1)
            .execute()
        )
        if existing.data:
            return jsonify({"error": "user is already registered for this event"}), 409

        capacity = event_result.data.get("capacity")
        if capacity is not None:
            count_result = (
                supabase.table("registrations")
                .select("id", count="exact")
                .eq("event_id", event_id)
                .execute()
            )
            if count_result.count is not None and count_result.count >= capacity:
                return jsonify({"error": "event is full"}), 409

        result = (
            supabase.table("registrations")
            .insert({"user_id": user_id, "event_id": event_id})
            .execute()
        )
        registration = result.data[0] if result.data else None
        return jsonify(registration), 201
    except APIError as error:
        # A unique constraint, if configured, is the final guard against concurrent duplicates.
        if getattr(error, "code", None) == "23505":
            return api_error("user is already registered for this event", 409)
        return api_error(error)


@app.get("/api/me/registrations")
def my_registrations():
    user_id = valid_uuid(request.args.get("user_id"))
    if not user_id:
        return jsonify({"error": "provide a valid user_id query parameter"}), 400
    try:
        result = (
            supabase.table("registrations")
            .select("*, events(*)")
            .eq("user_id", user_id)
            .execute()
        )
        return jsonify(result.data), 200
    except APIError as error:
        return api_error(error)


@app.get("/api/events/<event_id>/registrations")
def event_registrations(event_id):
    event_id = valid_uuid(event_id)
    if not event_id:
        return jsonify({"error": "event id must be a valid UUID"}), 400
    try:
        event_result = (
            supabase.table("events")
            .select("id")
            .eq("id", event_id)
            .maybe_single()
            .execute()
        )
        if not event_result.data:
            return jsonify({"error": "event not found"}), 404
        result = (
            supabase.table("registrations")
            .select("*, users(id,email)")
            .eq("event_id", event_id)
            .execute()
        )
        return jsonify(result.data), 200
    except APIError as error:
        return api_error(error)


@app.get("/health")
def health():
    return jsonify({"status": "ok"}), 200


@app.route("/api/<path:_path>", methods=["OPTIONS"])
def api_preflight(_path):
    return "", 204


if __name__ == "__main__":
    app.run(debug=True)


