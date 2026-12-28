
import os
import time
import threading
import requests

from collections import deque
from flask import Flask, jsonify, render_template_string

app = Flask(__name__)

API_KEY = os.getenv("GAMEDATA365_API_KEY","gd_HzR-RMHTWLfEyVVn2FaXvTYX1PgNeHYw")

LUCKYJET_URL = os.getenv(
    "LUCKYJET_API_URL",
    "https://api.gamedata365.com/v1/crash/live?game=lucky_jet"
)

AVIATOR_URL = os.getenv("AVIATOR_API_URL", "")

POLL_SECONDS = 3

games = {
    "Aviator": {
        "url": AVIATOR_URL,
        "history": deque(maxlen=30),
        "status": "waiting",
        "message": "Aviator endpoint not configured"
    },
    "Lucky Jet": {
        "url": LUCKYJET_URL,
        "history": deque(maxlen=30),
        "status": "gd_HzR-RMHTWLfEyVVn2FaXvTYX1PgNeHYw"
        "message": "API_KEY = os.getenv("GAMEDATA365_API_KEY",")
    }
}

lock = threading.Lock()


def extract_results(data):
    results = []

    def scan(obj):
        if isinstance(obj, dict):
            for key, value in obj.items():
                if key.lower() in (
                    "multiplier",
                    "crash",
                    "coefficient",
                    "result",
                    "x"
                ):
                    try:
                        number = float(
                            str(value).lower().replace("x", "")
                        )

                        if 1 <= number <= 100000:
                            round_id = (
                                obj.get("round_id")
                                or obj.get("roundId")
                                or obj.get("id")
                            )

                            results.append({
                                "id": str(round_id) if round_id else None,
                                "multiplier": round(number, 2)
                            })

                    except (ValueError, TypeError):
                        pass

                elif isinstance(value, (dict, list)):
                    scan(value)

        elif isinstance(obj, list):
            for item in obj:
                scan(item)

    scan(data)
    return results


def fetch_game(name):
    game = games[name]

    if not API_KEY:
        game["status"] = "error"
        game["message"] = "API Key missing"
        return

    if not game["url"]:
        game["status"] = "not configured"
        game["message"] = "API URL missing"
        return

    try:
        response = requests.get(
            game["url"],
            headers={
                "X-API-Key": API_KEY,
                "Accept": "application/json"
            },
            timeout=150
        )

        response.raise_for_status()
        data = response.json()

        results = extract_results(data)

        with lock:
            for item in results:
                rid = item["id"]

                if rid:
                    if any(
                        old.get("id") == rid
                        for old in game["history"]
                    ):
                        continue

                game["history"].append(item)

            game["status"] = "connected"
            game["message"] = (
                f"{len(results)} results received"
                if results else
                "Connected; no recognized multiplier fields"
            )

    except requests.RequestException:
        game["status"] = "no error"
        game["message"] = "API connection"

    except ValueError:
        game["status"] = "no error"
        game["message"] = "Invalid JSON response"


def background_updates():
    while True:
        for name in games:
            fetch_game(name)

        time.sleep(POLL_SECONDS)


HTML = """
<!DOCTYPE html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CyberJay Aviator Live</title>

<style>
body {
    background:#080d1c;
    color:white;
    font-family:Arial;
    text-align:center;
    padding:20px;
}

.container {
    max-width:500px;
    margin:auto;
}

.card {
    background:#141d32;
    padding:20px;
    margin:15px 0;
    border-radius:16px;
}

h1 {color:#ff354f;}
h2 {color:#00e5a0;}

.item {
    background:#26344f;
    padding:12px;
    margin:7px;
    border-radius:8px;
}

button {
    background:#ff354f;
    color:white;
    border:0;
    padding:14px 22px;
    border-radius:10px;
}
</style>
</head>

<body>
<div class="container">

<h1>CYBERJAY AVIATOR LIVE</h1>
<p>GameData365 API</p>

<div class="card">
<h2>AVIATOR</h2>
<p id="aviatorStatus">Loading...</p>
<div id="aviatorHistory"></div>
</div>

<div class="card">
<h2>LUCKY JET</h2>
<p id="luckyStatus">Loading...</p>
<div id="luckyHistory"></div>
</div>

<button onclick="loadData()">REFRESH</button>

<p>Automatic updates every 2.5 seconds.</p>
<p>Historical results are predictions.</p>

</div>

<script>
async function loadData() {
    try {
        const response = await fetch("/api/live");
        const data = await response.json();

        show("Aviator", data.Aviator, "aviator");
        show("Lucky Jet", data["Lucky Jet"], "lucky");

    } catch(e) {
        console.log(e);
    }
}

function show(name, game, prefix) {
    document.getElementById(prefix + "Status").textContent =
        game.status + " - " + game.message;

    const history =
        document.getElementById(prefix + "History");

    history.replaceChildren();

    [...game.history].reverse().forEach(item => {
        const div = document.createElement("div");
        div.className = "item";
        div.textContent =
            item.multiplier.toFixed(2) + "x";
        history.appendChild(div);
    });
}

loadData();
setInterval(loadData, 10000);
</script>

</body>
</html>
"""


@app.route("/")
def home():
    return render_template_string(HTML)


@app.route("/api/live")
def live():
    with lock:
        return jsonify({
            name: {
                "status": game["status"],
                "message": game["message"],
                "history": list(game["history"])
            }
            for name, game in games.items()
        })


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


# Start automatic API updates once per application process
threading.Thread(
    target=background_updates,
    daemon=True
).start()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 10000))
    )

