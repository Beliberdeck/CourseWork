import numpy as np


class PheromoneMatrix:
    # Хранит количество феромона на каждом ребре графа.
    def __init__(self, n, tau0):
        self.tau = np.full((n, n), tau0, dtype=float)

    def evaporate(self, rho):
        # Уменьшаем старые следы на всех ребрах.
        self.tau *= 1 - rho

    def deposit(self, tour, amount):
        # Принимает маршрут и добавку. Учитываем возврат в начало.
        for i in range(len(tour)):
            a, b = tour[i], tour[(i + 1) % len(tour)]
            self.tau[a, b] += amount
            self.tau[b, a] += amount

    def clamp(self, tmin, tmax):
        np.clip(self.tau, tmin, tmax, out=self.tau)

    def get(self, i, j):
        return float(self.tau[i, j])

    def row(self, i):
        return self.tau[i].copy()

    def normalized(self):
        maximum = self.tau.max()
        return self.tau / maximum if maximum else self.tau.copy()

    def to_list(self, digits=8):
        return self.tau.round(digits).tolist()
