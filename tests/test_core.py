import random
import numpy as np
import pytest
from core.instance import TSPInstance
from core.aco import ACO, ACOParams, construct_tour
from core.pheromone import PheromoneMatrix
from core.ga import GA, GAParams, order_crossover, mutate
from core.exact import held_karp, brute_force


def test_distance_matrix():
    d = TSPInstance.random(10, 42).distances
    assert np.allclose(d, d.T) and np.allclose(d.diagonal(), 0)


def test_square():
    x = TSPInstance([(0,0),(1,0),(1,1),(0,1)])
    assert x.tour_length([0,1,2,3]) == 4


def test_tour():
    x = TSPInstance.random(10, 42)
    assert x.is_valid_tour(construct_tour(np.ones((10,10)), x.distances, np.random.default_rng(42)))


def test_seed():
    x = TSPInstance.random(10, 42)
    assert ACO(x, ACOParams()).step()["tours"] == ACO(x, ACOParams()).step()["tours"]


def test_evaporate():
    p = PheromoneMatrix(4, 2)
    p.evaporate(0.25)
    assert np.allclose(p.tau, 1.5)


def test_deposit():
    p = PheromoneMatrix(4, 1)
    p.deposit([0,1,2,3], 2)
    assert p.get(0,1) == p.get(1,0) == 3
    assert p.get(0,3) == 3 and p.get(0,2) == 1


def test_mmas():
    a = ACO(TSPInstance.random(10, 42), ACOParams(variant="MMAS"))
    a.step()
    assert a.pheromone.tau.min() >= a.tmin
    assert a.pheromone.tau.max() <= a.tmax


def test_best():
    a = ACO(TSPInstance.random(10,42), ACOParams())
    a.run(4)
    h = [x["best_length"] for x in a.history]
    assert h == sorted(h, reverse=True)


def test_ant_steps():
    a = ACO(TSPInstance.random(5,42), ACOParams(n_ants=3))
    events = list(a.ant_steps())
    assert sum(e["phase"] == "move" for e in events) == 12
    assert events[-1]["phase"] == "update"


def test_mixed_steps():
    x = TSPInstance.random(5,42)
    a, b = ACO(x, ACOParams()), ACO(x, ACOParams())
    a.ant_step()
    assert a.step()["tours"] == b.step()["tours"]


def test_exact():
    x = TSPInstance.random(7,42)
    tour, length = held_karp(x)
    assert x.is_valid_tour(tour)
    assert length == pytest.approx(brute_force(x)[1])


def test_ga():
    rng = random.Random(42)
    for _ in range(100):
        a,b = rng.sample(range(10),10),rng.sample(range(10),10)
        child = order_crossover(a,b,rng)
        assert sorted(child) == list(range(10))
        assert sorted(mutate(child,rng)) == list(range(10))
    g = GA(TSPInstance.random(10,42), GAParams())
    assert g.step()["best_length"] >= g.step()["best_length"]
