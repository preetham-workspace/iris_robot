import os
import threading
import time

from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
import serial

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HTML_DIR = os.path.join(BASE_DIR, "../html")
JS_DIR = os.path.join(BASE_DIR, "../js")
CSS_DIR = os.path.join(BASE_DIR, "../css")

SERIAL_PORT = os.environ.get("PRIYA_SERIAL_PORT", "/dev/ttyACM0")
SERIAL_BAUD = int(os.environ.get("PRIYA_SERIAL_BAUD", "115200"))
CONTROLLER_PORT = int(os.environ.get("IDEAL_CONTROLLER_PORT", "5001"))

serial_lock = threading.Lock()

try:
    ser = serial.Serial(SERIAL_PORT, SERIAL_BAUD, timeout=1)
    time.sleep(2)
    print(f"✅ Arduino connected on {SERIAL_PORT} @ {SERIAL_BAUD}")
except Exception as exc:
    ser = None
    print(f"❌ Arduino NOT connected ({exc})")


def send_command(cmd):
    if not ser:
        print("⚠️ No Arduino connection")
        return False
    try:
        with serial_lock:
            print("➡️ Sending:", cmd)
            ser.write(cmd.encode())
        return True
    except Exception as exc:
        print(f"❌ Serial write error: {exc}")
        return False


@app.route("/")
def home():
    return send_from_directory(HTML_DIR, "manual.html")


@app.route("/html/<path:file>")
def html_files(file):
    return send_from_directory(HTML_DIR, file)


@app.route("/js/<path:file>")
def js_files(file):
    return send_from_directory(JS_DIR, file)


@app.route("/css/<path:file>")
def css_files(file):
    return send_from_directory(CSS_DIR, file)


@app.route("/move/forward", methods=["POST"])
def forward():
    send_command("f")
    return jsonify({"status": "forward"})


@app.route("/move/backward", methods=["POST"])
def backward():
    send_command("b")
    return jsonify({"status": "backward"})


@app.route("/move/left", methods=["POST"])
def left():
    send_command("l")
    return jsonify({"status": "left"})


@app.route("/move/right", methods=["POST"])
def right():
    send_command("r")
    return jsonify({"status": "right"})


@app.route("/move/stop", methods=["POST"])
def stop():
    send_command("s")
    return jsonify({"status": "stop"})


@app.route("/move/rotate_left", methods=["POST"])
def rotate_left():
    send_command("q")
    return jsonify({"status": "rotate left"})


@app.route("/move/rotate_right", methods=["POST"])
def rotate_right():
    send_command("e")
    return jsonify({"status": "rotate right"})


@app.route("/auto/start", methods=["POST"])
def auto_start():
    send_command("g")
    return jsonify({"status": "auto start"})


@app.route("/auto/stop", methods=["POST"])
def auto_stop():
    send_command("s")
    return jsonify({"status": "auto stop"})


@app.route("/speed/up", methods=["POST"])
def speed_up():
    send_command("+")
    return jsonify({"status": "speed up"})


@app.route("/speed/down", methods=["POST"])
def speed_down():
    send_command("-")
    return jsonify({"status": "speed down"})


@app.route("/pid/toggle", methods=["POST"])
def toggle_pid():
    send_command("k")
    return jsonify({"status": "pid toggled"})


if __name__ == "__main__":
    print(f"IDEALCONTROLLER running at http://0.0.0.0:{CONTROLLER_PORT}")
    app.run(host="0.0.0.0", port=CONTROLLER_PORT, threaded=True)
