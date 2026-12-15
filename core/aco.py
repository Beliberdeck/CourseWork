from dataclasses import dataclass
from time import perf_counter
import numpy as np
from core.pheromone import PheromoneMatrix
from core.heuristics import compute_nn_tour_length


@dataclass
class ACOParams:
    n_ants: int = 20
    alpha: float = 1
    beta: float = 3
    rho: float = 0.5
    q: float = 1
    n_iter: int = 50
    seed: int = 42
    variant: str = "AS"

    def __post_init__(self):
        if not all(np.isfinite(v) for v in (self.alpha, self.beta, self.rho, self.q)):
            raise ValueError("Параметры должны быть конечными числами")
        if not all(type(v) is int and v >= 1 for v in (self.n_ants, self.n_iter)):
            raise ValueError("Число муравьев и итераций должно быть целым положительным")
        if type(self.seed) is not int or self.seed < 0:
            raise ValueError("Seed должен быть неотрицательным целым")
        if self.alpha < 0 or self.beta < 0 or not 0 < self.rho <= 1 or self.q <= 0:
            raise ValueError("Неверные alpha, beta, rho или Q")
        if self.variant not in ("AS", "MMAS"):
            raise ValueError("Вариант должен быть AS или MMAS")


def compute_choice_info(tau, eta, alpha, beta):
    # Вес ребра: феромон в степени alpha умножаем на эвристику в степени beta.
    with np.errstate(over="ignore", invalid="ignore"):
        weights = tau ** alpha * eta ** beta
    return np.nan_to_num(weights, nan=0.0, posinf=0.0, neginf=0.0)


def choose_city(weights, candidates, rng):
    # Нормируем веса и случайно выбираем город по полученным вероятностям.
    w = weights[candidates]
    maximum = w.max()
    if maximum > 0:
        w = w / maximum
        p = w / w.sum()
    else:
        p = np.full(len(candidates), 1 / len(candidates))
    index = min(int(np.searchsorted(np.cumsum(p), rng.random(), side="right")), len(candidates)-1)
    return int(candidates[index]), p


def construct_tour(choice_info, distances, rng, start=None):
    # Принимает матрицу весов и генератор случайных чисел, возвращает маршрут.
    n = len(choice_info)
    tour = [int(rng.integers(n)) if start is None else int(start)]
    remaining = [i for i in range(n) if i != tour[0]]
    while remaining:
        city, _ = choose_city(choice_info[tour[-1]], remaining, rng)
        tour.append(city)
        remaining.remove(city)
    return tour


class ACO:
    def __init__(self, instance, params):
        self.instance = instance
        self.params = params
        self.rng = np.random.default_rng(params.seed)
        d = instance.distances
        self.eta = np.divide(1, d, out=np.zeros_like(d), where=d > 0)
        nn = float(compute_nn_tour_length(d))
        if nn <= 0:
            raise ValueError("Длина маршрута должна быть положительной")
        tau0 = params.n_ants * params.q / nn
        if params.variant == "MMAS":
            tau0 = params.q / (params.rho * nn)
        self.pheromone = PheromoneMatrix(instance.n, tau0)
        self.best_tour = []
        self.best_length = float("inf")
        self.iteration = 0
        self.evaluations = 0
        self.history = []
        self._generator = None
        self._elapsed = 0.0

    def ant_steps(self):
        # Строим маршруты всех муравьев. yield позволяет остановиться после каждого перехода.
        p = self.params
        start_time = perf_counter()
        weights = compute_choice_info(self.pheromone.tau, self.eta, p.alpha, p.beta)
        tours, lengths = [], []
        for ant in range(p.n_ants):
            tour = [int(self.rng.integers(self.instance.n))]
            remaining = [i for i in range(self.instance.n) if i != tour[0]]
            while remaining:
                current = tour[-1]
                chosen, probabilities = choose_city(weights[current], remaining, self.rng)
                candidates = [{"city": j, "p": float(prob),
                               "distance": float(self.instance.distances[current,j]),
                               "tau": self.pheromone.get(current,j)}
                              for j, prob in zip(remaining, probabilities)]
                tour.append(chosen)
                remaining.remove(chosen)
                yield {"phase": "move", "ant": ant, "current": current,
                       "partial_tour": tour.copy(), "candidates": candidates, "chosen": chosen}
            length = float(self.instance.tour_length(tour))
            self.evaluations += 1
            tours.append(tour)
            lengths.append(length)
            yield {"phase": "tour_done", "ant": ant, "partial_tour": tour.copy(), "length": length}

        # Запоминаем лучший маршрут и обновляем феромон после завершения всех маршрутов.
        k = int(np.argmin(lengths))
        if lengths[k] < self.best_length:
            self.best_length = lengths[k]
            self.best_tour = tours[k].copy()
        self.pheromone.evaporate(p.rho)
        if p.variant == "AS":
            for tour, length in zip(tours, lengths):
                self.pheromone.deposit(tour, p.q / length)
        else:
            self.pheromone.deposit(self.best_tour, p.q / self.best_length)
            self.tmax = p.q / (p.rho * self.best_length)
            self.tmin = self.tmax / (2 * self.instance.n)
            self.pheromone.clamp(self.tmin, self.tmax)
        self.iteration += 1
        mean = float(np.mean(lengths))
        self.history.append({"iteration": self.iteration, "best_length": self.best_length, "mean_length": mean})
        snapshot = {"iteration": self.iteration, "tau": self.pheromone.to_list(),
                    "tours": tours, "lengths": lengths, "iter_best_length": lengths[k],
                    "best_tour": self.best_tour.copy(), "best_length": self.best_length,
                    "mean_length": mean, "time_ms": (perf_counter()-start_time)*1000,
                    "evaluations": self.evaluations}
        yield {"phase": "update", "snapshot": snapshot}

    def ant_step(self):
        # Один вызов возвращает одно событие, не теряя состояние текущей итерации.
        if self._generator is None:
            self._generator = self.ant_steps()
            self._elapsed = 0.0
        start = perf_counter()
        event = next(self._generator)
        self._elapsed += perf_counter() - start
        if event["phase"] == "update":
            event["snapshot"]["time_ms"] = self._elapsed * 1000
            self._generator = None
        return event

    def step(self):
        # Если итерация уже начата вручную, доводим ее до конца.
        while True:
            event = self.ant_step()
            if event["phase"] == "update":
                return event["snapshot"]

    def run(self, n_iter=None):
        result = None
        for _ in range(self.params.n_iter if n_iter is None else n_iter):
            result = self.step()
        return result
