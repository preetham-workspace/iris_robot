from flask import Flask, render_template
from flask_socketio import SocketIO

# Create Flask app
app = Flask(__name__)

# Enable realtime communication
socketio = SocketIO(app)

# Main page (opens robot UI)
@app.route("/")
def home():
    return render_template("robot_ui.html")


# Robot UI page (optional second URL)
@app.route("/robot_ui")
def robot_ui():
    return render_template("robot_ui.html")


# Test route to simulate robot speech
@app.route("/test")
def test():
    socketio.emit("robot_speech", "Hello Preetham I am your robot assistant and I am ready to help you")
    return "Speech message sent to UI"


# Run server
if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5000)