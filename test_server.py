from flask import Flask, request

app = Flask(__name__)

@app.route('/')
def home():
    return "Robot Server Running"

@app.route('/command')
def command():
    cmd = request.args.get('cmd')
    print("Received Command:", cmd)
    return "Command received: " + str(cmd)

app.run(host='0.0.0.0', port=5000)