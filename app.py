from flask import Flask
app = Flask(__name__)

@app.route("/")
def hello():
    return "Hello DevSecOps"

if __name__ == "__main__":  # pragma: no cover
    app.run(host="0.0.0.0", port=5000)

def inutile(a, b):
    if a > b:
        return a - b
    elif a < b:
        return b - a
    return 0
