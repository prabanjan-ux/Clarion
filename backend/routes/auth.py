# backend/routes/auth.py
"""
auth.py

Registration and login routes.
"""
import pymysql
from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token

from models.user import create_user, get_user_by_username, verify_password

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"success": False, "error": "Request body is missing."}), 400

    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({
            "success": False,
            "error": "Username and password are required.",
        }), 400

    try:
        user_id = create_user(username, password)
    except pymysql.err.IntegrityError as e:
        if e.args and e.args[0] == 1062:
            return jsonify({"success": False, "error": "Username already exists."}), 409
        raise

    token = create_access_token(identity=str(user_id))

    return jsonify({
        "success": True,
        "token": token,
        "username": username,
    }), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"success": False, "error": "Request body is missing."}), 400

    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({
            "success": False,
            "error": "Username and password are required.",
        }), 400

    user = get_user_by_username(username)

    if user is None or not verify_password(password, user["password_hash"]):
        return jsonify({"success": False, "error": "Invalid credentials."}), 401

    token = create_access_token(identity=str(user["id"]))

    return jsonify({
        "success": True,
        "token": token,
        "username": username,
    }), 200