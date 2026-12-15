from web.app import create_app


def client():
    app = create_app()
    app.testing = True
    c = app.test_client()
    c.post("/api/instance", json={"n": 5, "seed": 42})
    c.post("/api/init", json={"n_ants": 2, "n_iter": 3})
    return c


def test_instance():
    c = client()
    assert len(c.post("/api/instance", json={"n": 10}).json["cities"]) == 10
    assert c.post("/api/instance", json={"n": 51}).status_code == 400


def test_snapshot():
    r = client().post("/api/step", json={})
    assert r.status_code == 200
    assert len(r.json["tau"]) == 5
    assert sorted(r.json["best_tour"]) == list(range(5))


def test_ant():
    c = client()
    phases = [c.post("/api/ant_step", json={}).json["phase"] for _ in range(11)]
    assert phases.count("move") == 8
    assert phases[-1] == "update"


def test_invalid_params():
    assert client().post("/api/init", json={"rho": 0}).status_code == 400


def test_run_and_reset():
    c = client()
    assert c.post("/api/run", json={"k": 2}).json["snapshot"]["iteration"] == 2
    assert c.post("/api/reset", json={}).status_code == 200
    assert c.post("/api/step", json={}).status_code == 400
