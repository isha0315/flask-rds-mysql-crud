import os
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

# Load database credentials safely from environment variables (no hard-coded secrets)
DB_USER = os.getenv("RDS_USER", "admin")
DB_PASSWORD = os.getenv("RDS_PASSWORD", "")
DB_HOST = os.getenv("RDS_HOST", "localhost")
DB_NAME = os.getenv("RDS_DB_NAME", "flaskdb")

app.config["SQLALCHEMY_DATABASE_URI"] = (
    f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}/{DB_NAME}"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# User model (uses SQLAlchemy ORM to prevent SQL injection)
class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False, unique=True)
    email = db.Column(db.String(150), nullable=False, unique=True)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
        }


def init_db():
    """Create tables once safely without wiping existing data."""
    with app.app_context():
        db.create_all()


@app.route("/")
def home():
    return jsonify({"message": "Flask + AWS RDS MySQL CRUD App is running!"})


# CREATE
@app.route("/users", methods=["POST"])
def create_user():
    data = request.get_json() or {}
    username = data.get("username", "").strip()
    email = data.get("email", "").strip()

    if not username or not email:
        return jsonify({"error": "Both username and email are required"}), 400

    new_user = User(username=username, email=email)
    db.session.add(new_user)
    db.session.commit()  # Explicit commit instead of global autocommit
    return jsonify({
        "message": f"User {username} added successfully",
        "user": new_user.to_dict(),
    }), 201


# READ (All or Search safely with parameterized ORM query)
@app.route("/users", methods=["GET"])
def get_users():
    keyword = request.args.get("search", "").strip()
    if keyword:
        # Safe parameterized LIKE query
        users = User.query.filter(User.username.ilike(f"%{keyword}%")).all()
    else:
        users = User.query.all()
    return jsonify([user.to_dict() for user in users])


# READ (Single)
@app.route("/users/<int:user_id>", methods=["GET"])
def get_user(user_id):
    user = User.query.get_or_404(user_id)
    return jsonify(user.to_dict())


# UPDATE
@app.route("/users/<int:user_id>", methods=["PUT"])
def update_user(user_id):
    user = User.query.get_or_404(user_id)
    data = request.get_json() or {}

    if "username" in data:
        user.username = data["username"].strip()
    if "email" in data:
        user.email = data["email"].strip()

    db.session.commit()  # Explicit commit
    return jsonify({
        "message": f"User {user.id} updated successfully",
        "user": user.to_dict(),
    })


# DELETE
@app.route("/users/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()  # Explicit commit
    return jsonify({"message": f"User {user_id} deleted successfully"})


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=False)
