from flask import Flask
app = Flask(__name__)

@app.after_request
def add_security_headers(response):
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response

@app.route("/")
def hello():
    return "Hello DevSecOps"

if __name__ == "__main__":  # pragma: no cover
    app.run(host="0.0.0.0", port=5000)
