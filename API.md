# API

Все POST принимают JSON и возвращают JSON. Ошибка: HTTP 400, {"error":"текст"}.
Состояние хранится в памяти Flask и связано с cookie сессии.

| Метод | Путь | Вход | Результат |
|---|---|---|---|
| GET | / | — | Страница |
| POST | /api/instance | {"n":20,"seed":42} или {"cities":[[0,0],[1,0],[0,1]]} | cities, nn_length |
| POST | /api/init | n_ants, alpha, beta, rho, q, n_iter, seed, variant | tau, iteration |
| POST | /api/step | {} | Снапшот итерации |
| POST | /api/ant_step | {} | Событие move, tour_done или update |
| POST | /api/run | {"k":5} | snapshot, history |
| POST | /api/ga_step | {} | Снапшот GA |
| POST | /api/reset | {} | ok |

Снапшот ACO: iteration, tau, tours, lengths, iter_best_length, best_tour, best_length, mean_length, time_ms, evaluations.
Событие move: phase, ant, current, partial_tour, candidates (city, p, distance, tau), chosen.
Событие tour_done: phase, ant, partial_tour, length. Событие update: phase, snapshot.
Маршруты — перестановки индексов, возврат к началу подразумевается.
