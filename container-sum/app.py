from flask import Flask, request, render_template_string

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Sum Machine</title>
  <link href="https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Syne:wght@400;700;800&display=swap" rel="stylesheet"/>
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

    :root {
      --bg: #0d0d0d;
      --surface: #161616;
      --border: #2a2a2a;
      --accent: #e8ff3c;
      --accent2: #ff3c6e;
      --text: #f0f0f0;
      --muted: #888;
    }

    body {
      background: var(--bg);
      color: var(--text);
      font-family: 'Space Mono', monospace;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      padding: 2rem;
      position: relative;
      overflow: hidden;
    }

    body::before {
      content: '';
      position: fixed;
      inset: 0;
      background:
        repeating-linear-gradient(0deg, transparent, transparent 40px, rgba(255,255,255,0.015) 40px, rgba(255,255,255,0.015) 41px),
        repeating-linear-gradient(90deg, transparent, transparent 40px, rgba(255,255,255,0.015) 40px, rgba(255,255,255,0.015) 41px);
      pointer-events: none;
    }

    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      padding: 3rem 2.5rem;
      width: 100%;
      max-width: 480px;
      position: relative;
      animation: slideUp 0.5s ease forwards;
    }

    .card::before {
      content: '';
      position: absolute;
      top: -2px; left: -2px; right: -2px;
      height: 3px;
      background: linear-gradient(90deg, var(--accent), var(--accent2));
    }

    @keyframes slideUp {
      from { opacity: 0; transform: translateY(24px); }
      to   { opacity: 1; transform: translateY(0); }
    }

    .label-tag {
      font-family: 'Space Mono', monospace;
      font-size: 0.65rem;
      letter-spacing: 0.2em;
      color: var(--accent);
      text-transform: uppercase;
      margin-bottom: 0.5rem;
    }

    h1 {
      font-family: 'Syne', sans-serif;
      font-size: 2.4rem;
      font-weight: 800;
      line-height: 1.1;
      margin-bottom: 2rem;
      letter-spacing: -0.02em;
    }

    h1 span { color: var(--accent); }

    .fields {
      display: grid;
      grid-template-columns: 1fr auto 1fr;
      align-items: center;
      gap: 0.75rem;
      margin-bottom: 1.5rem;
    }

    .plus {
      font-size: 1.5rem;
      color: var(--accent);
      font-weight: 700;
      text-align: center;
      padding-top: 1.4rem;
    }

    .field-wrap { display: flex; flex-direction: column; }

    label {
      font-size: 0.65rem;
      letter-spacing: 0.15em;
      text-transform: uppercase;
      color: var(--muted);
      margin-bottom: 0.4rem;
    }

    input[type="number"] {
      background: var(--bg);
      border: 1px solid var(--border);
      color: var(--text);
      font-family: 'Space Mono', monospace;
      font-size: 1.4rem;
      padding: 0.75rem 1rem;
      width: 100%;
      outline: none;
      transition: border-color 0.2s;
      -moz-appearance: textfield;
    }

    input[type="number"]::-webkit-outer-spin-button,
    input[type="number"]::-webkit-inner-spin-button { -webkit-appearance: none; }

    input[type="number"]:focus { border-color: var(--accent); }

    button {
      width: 100%;
      background: var(--accent);
      color: #000;
      border: none;
      font-family: 'Syne', sans-serif;
      font-size: 1rem;
      font-weight: 700;
      letter-spacing: 0.05em;
      padding: 1rem;
      cursor: pointer;
      text-transform: uppercase;
      transition: background 0.2s, transform 0.1s;
    }

    button:hover { background: #f5ff6e; }
    button:active { transform: scale(0.99); }

    .result-box {
      margin-top: 1.5rem;
      border: 1px solid var(--border);
      padding: 1.25rem 1.5rem;
      background: var(--bg);
      display: flex;
      align-items: baseline;
      gap: 1rem;
      animation: fadeIn 0.3s ease;
    }

    @keyframes fadeIn {
      from { opacity: 0; transform: translateY(8px); }
      to   { opacity: 1; transform: translateY(0); }
    }

    .result-label {
      font-size: 0.65rem;
      letter-spacing: 0.15em;
      text-transform: uppercase;
      color: var(--muted);
      flex-shrink: 0;
    }

    .result-value {
      font-family: 'Syne', sans-serif;
      font-size: 2rem;
      font-weight: 800;
      color: var(--accent);
    }

    .error-box {
      margin-top: 1.5rem;
      border: 1px solid var(--accent2);
      padding: 1rem 1.5rem;
      color: var(--accent2);
      font-size: 0.8rem;
    }

    .footer {
      margin-top: 2rem;
      font-size: 0.65rem;
      color: var(--muted);
      letter-spacing: 0.1em;
      text-transform: uppercase;
      text-align: center;
    }
  </style>
</head>
<body>
  <div class="card">
    <div class="label-tag">SUM // Service</div>
    <h1>Sum<br/><span>Machine</span></h1>

    <form method="POST" action="/">
      <div class="fields">
        <div class="field-wrap">
          <label for="a">Value A</label>
          <input type="number" id="a" name="a" step="any"
                 value="{{ a if a is not none else '' }}" required />
        </div>
        <div class="plus">+</div>
        <div class="field-wrap">
          <label for="b">Value B</label>
          <input type="number" id="b" name="b" step="any"
                 value="{{ b if b is not none else '' }}" required />
        </div>
      </div>
      <button type="submit">Calculate →</button>
    </form>

    {% if error %}
      <div class="error-box">{{ error }}</div>
    {% elif result is not none %}
      <div class="result-box">
        <span class="result-label">Result</span>
        <span class="result-value">{{ result }}</span>
      </div>
    {% endif %}

    <div class="footer">Azure Demo · Sum</div>
  </div>
</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    error = None
    a = None
    b = None

    if request.method == "POST":
        try:
            a = request.form.get("a", "").strip()
            b = request.form.get("b", "").strip()
            num_a = float(a)
            num_b = float(b)
            result = num_a + num_b
            # Show as int if whole number
            if result == int(result):
                result = int(result)
        except (ValueError, TypeError):
            error = "Please enter valid numbers in both fields."

    return render_template_string(HTML, result=result, error=error, a=a, b=b)

@app.route("/health")
def health():
    return {"status": "ok", "service": "sum"}, 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
