from fastapi.responses import HTMLResponse
import random

INCIDENTS = [
    "Server CPU usage is 95% - possible overload",
    "Database connection timeout - users cannot login",
    "Memory leak detected in backend service",
    "High error rate in API responses",
]

@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <html>
    <head>
        <title>Cloud Incident Response</title>
        <style>
            body {
                font-family: Arial;
                background: #0f172a;
                color: white;
                text-align: center;
                padding: 40px;
            }
            button {
                padding: 10px 20px;
                margin: 10px;
                border: none;
                background: #22c55e;
                color: white;
                font-size: 16px;
                cursor: pointer;
            }
            textarea {
                width: 60%;
                height: 100px;
                margin-top: 10px;
            }
            .box {
                margin-top: 20px;
            }
        </style>
    </head>
    <body>

        <h1>🚀 Cloud Incident Response Simulator</h1>

        <button onclick="generateIncident()">Generate Incident</button>

        <div class="box">
            <h3 id="incident"></h3>
        </div>

        <textarea id="response" placeholder="Write your response..."></textarea>

        <br>

        <button onclick="evaluate()">Evaluate</button>

        <div class="box">
            <h2 id="score"></h2>
        </div>

        <script>
            let currentIncident = "";

            async function generateIncident() {
                const res = await fetch("/incident");
                const data = await res.json();
                currentIncident = data.incident;
                document.getElementById("incident").innerText = currentIncident;
            }

            async function evaluate() {
                const response = document.getElementById("response").value;
                const res = await fetch("/evaluate", {
                    method: "POST",
                    headers: {"Content-Type": "application/json"},
                    body: JSON.stringify({response: response})
                });
                const data = await res.json();
                document.getElementById("score").innerText = "Score: " + data.score;
            }
        </script>

    </body>
    </html>
    """
    from fastapi import Body

@app.get("/incident")
def get_incident():
    return {"incident": random.choice(INCIDENTS)}


@app.post("/evaluate")
def evaluate(data: dict = Body(...)):
    response = data.get("response", "").lower()

    score = 0.0

    if "restart" in response:
        score += 0.3
    if "scale" in response:
        score += 0.3
    if "monitor" in response:
        score += 0.4

    return {"score": round(score, 2)}