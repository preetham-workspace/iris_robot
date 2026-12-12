from flask import Flask, jsonify, render_template, request
from flask_cors import CORS

app = Flask(__name__, template_folder="templates", static_folder="static")
CORS(app)

state = {
    "mode": "sleep",
    "question": "",
    "answer": "",
    "speak_id": 0,
}


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/state")
def get_state():
    return jsonify(state)


@app.route("/update", methods=["POST"])
def update():
    data = request.get_json(silent=True) or {}

    if "mode" in data:
        state["mode"] = data["mode"]

    if "question" in data:
        state["question"] = data["question"]

    if "answer" in data:
        state["answer"] = data["answer"]

    if data.get("speak"):
        state["speak_id"] += 1

    return jsonify({"status": "ok", "speak_id": state["speak_id"]})


if __name__ == "__main__":
    print("UI running at http://0.0.0.0:5000")
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
