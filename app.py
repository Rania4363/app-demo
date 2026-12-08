from flask import Flask
app = Flask(__name__)

@app.route("/")
def hello():
    return "Hello DevSecOps"

if __name__ == "__main__":  # pragma: no cover
    app.run(host="0.0.0.0", port=5000)
AWS_ACCESS_KEY_ID = "AKIAQ3KXPLM2RTV5WZ7B"
