from flask import Flask, render_template, request, jsonify, session
from uuid import uuid4
import secrets
from core.instance import TSPInstance
from core.aco import ACO, ACOParams
from core.ga import GA, GAParams
from core.heuristics import compute_nn_tour_length
import numpy as np


def create_app():
    app = Flask(__name__)
    app.secret_key = secrets.token_hex(32)
    states = {}

    def state():
        # У каждой браузерной сессии свои города и алгоритм.
        if "id" not in session:
            session["id"] = uuid4().hex
        return states.setdefault(session["id"], {})

    def body():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValueError("Ожидается JSON-объект")
        return data

    @app.errorhandler(ValueError)
    @app.errorhandler(TypeError)
    @app.errorhandler(KeyError)
    @app.errorhandler(OverflowError)
    def bad_request(error):
        return jsonify(error=str(error)), 400

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.post("/api/instance")
    def instance():
        data = body()
        if "cities" in data:
            cities = np.array(data["cities"], dtype=float)
            if cities.ndim != 2 or cities.shape[1] != 2 or not 3 <= len(cities) <= 50:
                raise ValueError("Нужно от 3 до 50 пар координат")
            if not np.isfinite(cities).all() or np.abs(cities).max() > 1e9:
                raise ValueError("Координаты должны быть конечными числами")
            x = TSPInstance(cities.tolist())
        else:
            n, seed = data.get("n", 20), data.get("seed", 42)
            if type(n) is not int or not 3 <= n <= 50:
                raise ValueError("Количество городов от 3 до 50")
            if type(seed) is not int or seed < 0:
                raise ValueError("Seed должен быть неотрицательным целым")
            x = TSPInstance.random(n, seed)
        s = state()
        s.clear()
        s["instance"] = x
        return jsonify(**x.to_dict(), nn_length=float(compute_nn_tour_length(x.distances)))

    @app.post("/api/init")
    def init():
        s = state()
        if "instance" not in s:
            raise ValueError("Сначала создайте города")
        data = body()
        p = ACOParams(**data)
        if p.n_ants > 100 or p.n_iter > 2000:
            raise ValueError("Не более 100 муравьев и 2000 итераций")
        s["aco"] = ACO(s["instance"], p)
        s["ga"] = GA(s["instance"], GAParams(population=max(2,p.n_ants), seed=p.seed, n_iter=p.n_iter))
        return jsonify(tau=s["aco"].pheromone.to_list(), iteration=0)

    def engine():
        a = state().get("aco")
        if a is None:
            raise ValueError("Сначала нажмите Подготовить")
        if a.iteration >= a.params.n_iter:
            raise ValueError("Все итерации завершены. Нажмите Сброс")
        return a

    @app.post("/api/step")
    def step():
        return jsonify(engine().step())

    @app.post("/api/ant_step")
    def ant_step():
        return jsonify(engine().ant_step())

    @app.post("/api/run")
    def run():
        a = engine()
        k = body().get("k",1)
        if type(k) is not int or not 1 <= k <= 20:
            raise ValueError("k должно быть от 1 до 20")
        before = len(a.history)
        snap = a.run(min(k, a.params.n_iter-a.iteration))
        return jsonify(snapshot=snap, history=a.history[before:])

    @app.post("/api/ga_step")
    def ga_step():
        g = state().get("ga")
        if g is None or g.iteration >= g.params.n_iter:
            raise ValueError("Подготовьте задачу или сбросьте сравнение")
        return jsonify(g.step())

    @app.post("/api/reset")
    def reset():
        s = state()
        s.pop("aco", None)
        s.pop("ga", None)
        return jsonify(ok=True)

    return app


if __name__ == "__main__":
    create_app().run()
