import os
import requests
from flask import Flask, request, render_template_string, redirect, url_for

app = Flask(__name__)

# URL of the database service (api-pg)
DB_SERVICE_URL = os.environ.get("DB_SERVICE_URL", "http://localhost:6000")

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Color Vault</title>
  <link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;700;900&family=DM+Mono:wght@300;400;500&display=swap" rel="stylesheet"/>
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

    :root {
      --bg: #faf7f2;
      --ink: #1a1a1a;
      --muted: #888;
      --border: #ddd;
      --accent: #c0392b;
      --accent-light: #f9ebe9;
      --surface: #fff;
    }

    body {
      background: var(--bg);
      color: var(--ink);
      font-family: 'DM Mono', monospace;
      min-height: 100vh;
      padding: 3rem 1.5rem;
    }

    .container {
      max-width: 680px;
      margin: 0 auto;
    }

    header {
      margin-bottom: 3rem;
      border-bottom: 2px solid var(--ink);
      padding-bottom: 1.5rem;
      animation: fadeDown 0.5s ease;
    }

    @keyframes fadeDown {
      from { opacity: 0; transform: translateY(-12px); }
      to   { opacity: 1; transform: translateY(0); }
    }

    .tag {
      font-size: 0.6rem;
      letter-spacing: 0.25em;
      text-transform: uppercase;
      color: var(--accent);
      margin-bottom: 0.5rem;
    }

    h1 {
      font-family: 'Playfair Display', serif;
      font-size: 3rem;
      font-weight: 900;
      line-height: 1;
      letter-spacing: -0.02em;
    }

    .subtitle {
      margin-top: 0.5rem;
      font-size: 0.75rem;
      color: var(--muted);
      letter-spacing: 0.05em;
    }

    section { margin-bottom: 2.5rem; animation: fadeUp 0.5s ease 0.1s both; }

    @keyframes fadeUp {
      from { opacity: 0; transform: translateY(16px); }
      to   { opacity: 1; transform: translateY(0); }
    }

    .section-title {
      font-size: 0.6rem;
      letter-spacing: 0.2em;
      text-transform: uppercase;
      color: var(--muted);
      margin-bottom: 1rem;
      display: flex;
      align-items: center;
      gap: 0.75rem;
    }

    .section-title::after {
      content: '';
      flex: 1;
      height: 1px;
      background: var(--border);
    }

    .color-list {
      display: flex;
      flex-direction: column;
      gap: 0.5rem;
    }

    .color-item {
      display: flex;
      align-items: center;
      gap: 1rem;
      background: var(--surface);
      border: 1px solid var(--border);
      padding: 0.9rem 1.25rem;
      transition: border-color 0.2s, transform 0.15s;
      animation: fadeUp 0.4s ease both;
    }

    .color-item:hover {
      border-color: var(--ink);
      transform: translateX(4px);
    }

    .color-swatch {
      width: 28px;
      height: 28px;
      border: 1px solid rgba(0,0,0,0.12);
      flex-shrink: 0;
      background: v-bind(color);
    }

    .color-name {
      font-size: 0.9rem;
      font-weight: 500;
      text-transform: capitalize;
      flex: 1;
    }

    .color-index {
      font-size: 0.6rem;
      color: var(--muted);
      letter-spacing: 0.1em;
    }

    .add-form {
      background: var(--surface);
      border: 1px solid var(--border);
      padding: 1.5rem;
    }

    .input-row {
      display: flex;
      gap: 0.75rem;
    }

    .input-wrap {
      flex: 1;
      display: flex;
      flex-direction: column;
      gap: 0.4rem;
    }

    label {
      font-size: 0.6rem;
      letter-spacing: 0.15em;
      text-transform: uppercase;
      color: var(--muted);
    }

    input[type="text"],
    input[type="color"] {
      background: var(--bg);
      border: 1px solid var(--border);
      color: var(--ink);
      font-family: 'DM Mono', monospace;
      font-size: 0.9rem;
      padding: 0.7rem 0.9rem;
      outline: none;
      width: 100%;
      transition: border-color 0.2s;
    }

    input[type="color"] {
      padding: 0.3rem;
      height: 42px;
      cursor: pointer;
      width: 60px;
    }

    input[type="text"]:focus { border-color: var(--ink); }

    button {
      background: var(--ink);
      color: var(--bg);
      border: none;
      font-family: 'DM Mono', monospace;
      font-size: 0.75rem;
      letter-spacing: 0.1em;
      text-transform: uppercase;
      padding: 0 1.5rem;
      cursor: pointer;
      transition: background 0.2s;
      align-self: flex-end;
      height: 42px;
      margin-top: 1.35rem;
      white-space: nowrap;
    }

    button:hover { background: var(--accent); }

    .alert {
      margin-top: 1rem;
      padding: 0.75rem 1rem;
      font-size: 0.75rem;
      border-left: 3px solid;
    }

    .alert-error { border-color: var(--accent); color: var(--accent); background: var(--accent-light); }
    .alert-info  { border-color: var(--muted); color: var(--muted); }

    .empty {
      padding: 2rem;
      text-align: center;
      color: var(--muted);
      font-size: 0.8rem;
      border: 1px dashed var(--border);
    }

    footer {
      margin-top: 3rem;
      padding-top: 1rem;
      border-top: 1px solid var(--border);
      font-size: 0.6rem;
      color: var(--muted);
      letter-spacing: 0.1em;
      text-transform: uppercase;
    }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div class="tag">api-pg // Service</div>
      <h1>Color Vault</h1>
      <div class="subtitle">Azure Demo — Color Registry</div>
    </header>

    <section>
      <div class="section-title">Known Colors ({{ colors|length }})</div>
      <div class="color-list">
        {% if colors %}
          {% for color in colors %}
          <div class="color-item" style="animation-delay: {{ loop.index0 * 0.05 }}s">
            <div class="color-swatch" style="background: {{ color.hex or color.name }};"></div>
            <span class="color-name">{{ color.name }}</span>
            {% if color.hex %}
            <span class="color-index">{{ color.hex }}</span>
            {% endif %}
          </div>
          {% endfor %}
        {% else %}
          <div class="empty">No colors found. Add one below.</div>
        {% endif %}
      </div>
    </section>

    <section>
      <div class="section-title">Add a Color</div>
      <div class="add-form">
        <form method="POST" action="/add">
          <div class="input-row">
            <div class="input-wrap">
              <label for="name">Color Name</label>
              <input type="text" id="name" name="name" placeholder="e.g. Cobalt Blue" required />
            </div>
            <div class="input-wrap">
              <label for="hex">Pick Color</label>
              <input type="color" id="hex" name="hex" value="#3498db" />
            </div>
            <button type="submit">Add →</button>
          </div>
          {% if message %}
          <div class="alert {{ 'alert-error' if error else 'alert-info' }}">{{ message }}</div>
          {% endif %}
        </form>
      </div>
    </section>

    <footer>Azure Demo · api-pg · DB: {{ db_status }}</footer>
  </div>
</body>
</html>
"""

def get_colors():
    try:
        url = f"{DB_SERVICE_URL}/colors"
        print(f"DEBUG: Calling {url}", flush=True)
        resp = requests.get(url, timeout=5)
        resp.raise_for_status()
        return resp.json(), "connected"
    except Exception as e:
        print(f"DEBUG: Error - {e}", flush=True)
        return [], f"unreachable ({e})"

def add_color(name, hex_value):
    resp = requests.post(
        f"{DB_SERVICE_URL}/colors",
        json={"name": name, "hex": hex_value},
        timeout=5,
        headers={"Content-Type": "application/json"}
    )
    resp.raise_for_status()
    return resp.json()

@app.route("/")
def index():
    colors, db_status = get_colors()
    return render_template_string(HTML, colors=colors, db_status=db_status,
                                  message=None, error=False)

@app.route("/add", methods=["POST"])
def add():
    name = request.form.get("name", "").strip()
    hex_value = request.form.get("hex", "#000000").strip()
    message = None
    error = False

    if not name:
        message = "Color name cannot be empty."
        error = True
    else:
        try:
            add_color(name, hex_value)
            message = f"'{name}' added successfully."
        except Exception as e:
            message = f"Failed to save color: {e}"
            error = True

    colors, db_status = get_colors()
    return render_template_string(HTML, colors=colors, db_status=db_status,
                                  message=message, error=error)

@app.route("/health")
def health():
    _, db_status = get_colors()
    return {"status": "ok", "service": "colors", "db": db_status}, 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
