from itertools import permutations


def brute_force(instance):
    # Перебираем все перестановки, фиксируя город 0.
    if instance.n > 9:
        raise ValueError("Перебор только до 9 городов")
    best = min(([0] + list(p) for p in permutations(range(1, instance.n))),
               key=instance.tour_length)
    return best, float(instance.tour_length(best))


def held_karp(instance):
    # dp[(mask, j)] = (длина пути из 0, предыдущий город).
    n = instance.n
    if n > 15:
        raise ValueError("Хелд-Карп только до 15 городов")
    d = instance.distances
    dp = {(1 << j, j): (float(d[0,j]), 0) for j in range(1,n)}
    full = (1 << n) - 2
    for mask in range(2, full+1, 2):
        for j in range(1,n):
            if not mask & (1 << j):
                continue
            prev = mask ^ (1 << j)
            if prev:
                dp[mask,j] = min((dp[prev,k][0] + d[k,j], k)
                                 for k in range(1,n) if prev & (1 << k))
    length, j = min((dp[full,k][0] + d[k,0], k) for k in range(1,n))
    # Восстанавливаем путь по сохраненным предыдущим городам.
    path, mask = [], full
    while j:
        path.append(j)
        k = dp[mask,j][1]
        mask ^= 1 << j
        j = k
    return [0] + path[::-1], float(length)
