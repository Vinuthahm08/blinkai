# server.py
from flask import Flask, Response, send_from_directory, jsonify
from events import get_event, is_calibrated
import time

app = Flask(__name__)

@app.route("/")
def home():
    return send_from_directory(".", "home.html")

@app.route("/water.html")
def water():
    return send_from_directory(".", "water.html")

@app.route("/food.html")
def food():
    return send_from_directory(".", "food.html")

@app.route("/personal.html")
def personal():
    return send_from_directory(".", "personal.html")

@app.route("/entertainment.html")
def entertainment():
    return send_from_directory(".", "entertainment.html")

@app.route("/script.js")
def script_js():
    return send_from_directory(".", "script.js")

@app.route("/style.css")
def style_css():
    return send_from_directory(".", "style.css")

@app.route("/calib_status")
def calib_status():
    return jsonify({"calibrated": is_calibrated()})

@app.route("/blink_stream")
def blink_stream():
    def gen():
        print("[SSE] client connected")
        try:
            while True:
                e = get_event()
                if e:
                    yield f"data: {e}\n\n"
                time.sleep(0.03)
        except GeneratorExit:
            print("[SSE] client disconnected")
    return Response(gen(), mimetype="text/event-stream")

if __name__ == "__main__":
    print("Starting server on http://0.0.0.0:5000")
    app.run(debug=True, host="0.0.0.0")