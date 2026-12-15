from dataclasses import dataclass
from time import perf_counter
import random


@dataclass
class GAParams:
    population: int = 50
    mutation: float = 0.1
    crossover: float = 0.9
    n_iter: int = 50
    seed: int = 42


def order_crossover(a, b, rng):
    # Копируем отрезок первого родителя, остальные города берем из второго.
    n = len(a)
    left, right = sorted(rng.sample(range(n), 2))
    child = [-1] * n
    child[left:right+1] = a[left:right+1]
    used = set(child[left:right+1])
    pos = (right + 1) % n
    for city in b[right+1:] + b[:right+1]:
        if city not in used:
            child[pos] = city
            pos = (pos + 1) % n
    return child


def mutate(tour, rng):
    # Разворачиваем случайный участок, города не пропадают и не повторяются.
    a, b = sorted(rng.sample(range(len(tour)), 2))
    tour[a:b+1] = tour[a:b+1][::-1]
    return tour


class GA:
    def __init__(self, instance, params):
        if params.population < 2 or not 0 <= params.mutation <= 1 or not 0 <= params.crossover <= 1:
            raise ValueError("Неверные параметры GA")
        self.instance = instance
        self.params = params
        self.rng = random.Random(params.seed)
        self.population = [self.rng.sample(range(instance.n), instance.n) for _ in range(params.population)]
        self.best_tour = []
        self.best_length = float("inf")
        self.iteration = 0
        self.evaluations = 0
        self.history = []

    def step(self):
        # Оцениваем популяцию и запоминаем самый короткий маршрут.
        t = perf_counter()
        lengths = [float(self.instance.tour_length(x)) for x in self.population]
        self.evaluations += len(lengths)
        k = min(range(len(lengths)), key=lambda i: lengths[i])
        if lengths[k] < self.best_length:
            self.best_length = lengths[k]
            self.best_tour = self.population[k].copy()
        self.iteration += 1
        mean = sum(lengths) / len(lengths)
        self.history.append({"iteration": self.iteration, "best_length": self.best_length, "mean_length": mean})
        snapshot = {"iteration": self.iteration, "tours": self.population, "lengths": lengths,
                    "best_tour": self.best_tour.copy(), "best_length": self.best_length,
                    "iter_best_length": lengths[k], "mean_length": mean, "evaluations": self.evaluations}
        # Турнирная селекция, скрещивание, мутация. Лучший переходит без изменений.
        def parent():
            ids = self.rng.sample(range(len(lengths)), min(3, len(lengths)))
            return self.population[min(ids, key=lambda i: lengths[i])]
        next_pop = [self.population[k].copy()]
        while len(next_pop) < self.params.population:
            a, b = parent(), parent()
            child = order_crossover(a, b, self.rng) if self.rng.random() < self.params.crossover else a.copy()
            if self.rng.random() < self.params.mutation:
                mutate(child, self.rng)
            next_pop.append(child)
        self.population = next_pop
        snapshot["time_ms"] = (perf_counter()-t)*1000
        return snapshot

    def run(self, n_iter=None):
        result = None
        for _ in range(self.params.n_iter if n_iter is None else n_iter):
            result = self.step()
        return result
