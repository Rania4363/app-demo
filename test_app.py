from app import app

def test_hello():
    assert app.test_client().get("/").status_code == 200


def test_security_headers():
    from app import app
    response = app.test_client().get("/")
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
