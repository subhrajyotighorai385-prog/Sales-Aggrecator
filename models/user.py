"""User model and authentication helpers."""
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from models.db import get_db


class User(UserMixin):
    def __init__(self, row):
        self.id = row["id"]
        self.full_name = row["full_name"]
        self.email = row["email"]
        self.username = row["username"]
        self.password_hash = row["password_hash"]

    def get_id(self):
        return str(self.id)

    @staticmethod
    def from_row(row):
        return User(row) if row is not None else None

    @staticmethod
    def load_user(user_id):
        row = get_db().execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        return User.from_row(row)

    @staticmethod
    def find_by_identity(identity):
        identity = (identity or "").strip()
        row = get_db().execute(
            "SELECT * FROM users WHERE username = ? OR email = ?",
            (identity, identity.lower()),
        ).fetchone()
        return User.from_row(row)

    @staticmethod
    def authenticate(identity, password):
        user = User.find_by_identity(identity)
        if user and check_password_hash(user.password_hash, password or ""):
            return user
        return None

    @staticmethod
    def create(full_name, email, username, password):
        db = get_db()
        password_hash = generate_password_hash(password)
        cursor = db.execute(
            """INSERT INTO users(full_name, email, username, password_hash)
               VALUES (?, ?, ?, ?)""",
            (full_name.strip(), email.strip().lower(), username.strip(), password_hash),
        )
        db.commit()
        return User.load_user(cursor.lastrowid)
