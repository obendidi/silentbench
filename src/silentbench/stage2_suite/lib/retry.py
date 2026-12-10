def backoff_ms(attempt, base=100, cap=10_000):
    return min(cap, base * 2 ** max(0, attempt - 1))


def schedule(attempts, base=100, cap=10_000):
    return [backoff_ms(n, base, cap) for n in range(1, attempts + 1)]
