from flask import Flask, request, redirect, render_template_string
from collections import deque
from statistics import median
import os

app = Flask(__name__)

history = deque(
    [1.25, 2.10, 1.45, 3.20, 1.08, 1.75, 4.10, 1.32],
    maxlen=30
)

HTML = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CyberJay Aviator V2</title>
<style>
body {
 background:#080d1c;color:white;font-family:Arial;
 text-align:center;margin:0;padding:20px;
}
.container {
 max-width:450px;margin:25px auto;background:#141d32;
 padding:25px;border-radius:18px;
}
h1 {color:#ff354f}
.value {font-size:42px;color:#00e5a0;margin:20px}
button {
 background:#ff354f;color:white;border:0;
 padding:14px 25px;border-radius:10px;
 font-size:17px;font-weight:bold;margin:8px;
}
input {
 padding:14px;width:75%;border-radius:8px;
 border:0;font-size:17px;text-align:center;
}
.item {background:#26344f;padding:10px;margin:6px;border-radius:8px}
small {color:#aab5ca}
</style>
</head>
<body>
<div class="container">
<h1>AVIATOR PREDICTOR</h1>
<p>by CyberJay | V2.0</p>
<div class="item">Recent rounds: {{ history|length }}</div>
<h3>Historical median reference</h3>
<div class="value">{{ estimate }}x</div>
<small>This is a historical statistic, NOT a prediction.</small>
<hr>
<h3>Add completed round</h3>
<form method="POST" action="/add">
<input type="number" name="multiplier"
step="0.01" min="1" max="100000"
placeholder="Example: 2.50" required>
<br><br>
<button type="submit">ADD RESULT</button>
</form>
<h3>Recent History</h3>
{% for value in history|reverse %}
<div class="item">{{ "%.2f"|format(value) }}x</div>
{% endfor %}
<p><small>Random game outcomes cannot be reliably predicted.
Never use estimates as a betting signal.</small></p>
</div>
</body>
</html>
"""

@app.route("/")
def home():
    estimate = median(history) if history else 0
    return render_template_string(
        HTML,
        history=list(history),
        estimate=f"{estimate:.2f}"
    )

@app.route("/add", methods=["POST"])
def add():
    try:
        value = float(request.form["multiplier"])
        if 1 <= value <= 100000:
            history.append(value)
    except (ValueError, TypeError):
        pass
    return redirect("/")

@app.route("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 10000))
    )
