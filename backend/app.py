# backend/app.py
from datetime import timedelta

from flask import Flask, render_template
from flask_cors import CORS
from flask_jwt_extended import JWTManager

from config import JWT_SECRET_KEY, JWT_ACCESS_TOKEN_EXPIRES_DAYS
from db import init_db
from routes.auth import auth_bp
from routes.chat import chat_bp
from routes.repository import repository_bp
from routes.guest import guest_bp
from routes.migration import migration_bp

app = Flask(__name__)

app.config["JWT_SECRET_KEY"] = JWT_SECRET_KEY
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(
    days=JWT_ACCESS_TOKEN_EXPIRES_DAYS
)

# Powers Flask's session cookie, used by guest.py
app.config["SECRET_KEY"] = JWT_SECRET_KEY

jwt = JWTManager(app)

# Allows the Vite frontend (localhost:5173) to call this API from a
# different origin. supports_credentials=True is required specifically
# so the guest flow's session cookie (attempt counter) is sent and
# accepted cross-origin -- without it, the browser silently drops the
# cookie and every guest question would appear to reset to 0 attempts.
CORS(
    app,
    supports_credentials=True,
    origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
)

# Creates tables if they don't exist yet. Safe to run on
# every startup -- all statements are CREATE TABLE IF NOT EXISTS.
init_db()

app.register_blueprint(auth_bp, url_prefix="/routes/auth")
app.register_blueprint(chat_bp, url_prefix="/routes")
app.register_blueprint(repository_bp, url_prefix="/routes/repository")
app.register_blueprint(guest_bp, url_prefix="/routes/guest")
app.register_blueprint(migration_bp, url_prefix="/routes/migration")


@app.route("/")
def index():
    return render_template("index.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)