import os
import psycopg2
import psycopg2.extras
from flask import Flask, request, jsonify

# ------------------------
# Flask app + trusted hosts
# ------------------------
app = Flask(__name__)


# ------------------------
# Database configuration
# ------------------------
DB_HOST = os.environ.get("POSTGRES_HOST", "localhost")
DB_PORT = os.environ.get("POSTGRES_PORT", "5432")
DB_NAME = os.environ.get("POSTGRES_DB", "colorsdb")
DB_USER = os.environ.get("POSTGRES_USER", "colorsuser")
DB_PASS = os.environ.get("POSTGRES_PASSWORD", "colorspass")

def get_conn():
    return psycopg2.connect(
        host=DB_HOST, port=DB_PORT,
        dbname=DB_NAME, user=DB_USER, password=DB_PASS
    )

# ------------------------
# Initialize DB
# ------------------------
def init_db():
    """Create table and seed initial colors if empty."""
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS colors (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(100) NOT NULL UNIQUE,
                    hex VARCHAR(20) NOT NULL DEFAULT '#000000',
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                );
            """)
            cur.execute("SELECT COUNT(*) FROM colors;")
            count = cur.fetchone()[0]
            if count == 0:
                cur.execute("""
                    INSERT INTO colors (name, hex) VALUES
                    ('Black', '#000000'),
                    ('White', '#ffffff')
                    ON CONFLICT DO NOTHING;
                """)
        conn.commit()

try:
    init_db()
    print("Database initialized successfully.")
except Exception as e:
    print(f"WARNING: Could not initialize DB on startup: {e}")

# ------------------------
# Routes
# ------------------------
@app.route("/colors", methods=["GET"])
def list_colors():
    try:
        with get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("SELECT id, name, hex, created_at FROM colors ORDER BY created_at;")
                rows = cur.fetchall()
        return jsonify([dict(r) for r in rows]), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/colors", methods=["POST"])
def add_color():
    data = request.get_json(force=True) if request.is_json else request.form
    name = (data.get("name") or "").strip()
    hex_val = (data.get("hex") or "#000000").strip()

    if not name:
        return jsonify({"error": "name is required"}), 400

    try:
        with get_conn() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(
                    "INSERT INTO colors (name, hex) VALUES (%s, %s) RETURNING id, name, hex, created_at;",
                    (name, hex_val)
                )
                row = cur.fetchone()
            conn.commit()
        return jsonify(dict(row)), 201
    except psycopg2.errors.UniqueViolation:
        return jsonify({"error": f"Color '{name}' already exists"}), 409
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/colors/<int:color_id>", methods=["DELETE"])
def delete_color(color_id):
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM colors WHERE id = %s;", (color_id,))
                deleted = cur.rowcount
            conn.commit()
        if deleted == 0:
            return jsonify({"error": "Not found"}), 404
        return jsonify({"deleted": color_id}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/health")
def health():
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
        return jsonify({"status": "ok", "service": "api-pg", "db": "connected"}), 200
    except Exception as e:
        return jsonify({"status": "degraded", "error": str(e)}), 503

# ------------------------
# Run server
# ------------------------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=6000)