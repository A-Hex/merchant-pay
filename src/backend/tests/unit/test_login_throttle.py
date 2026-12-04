from app.contexts.identity.infrastructure.login_throttle import LoginThrottle


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_blocks_after_max_failures_and_reopens_after_window():
    clock = Clock()
    t = LoginThrottle(max_per_account=3, max_per_ip=100, window_seconds=60, clock=clock)
    for _ in range(3):
        assert t.retry_after("A@x.dz", "1.1.1.1") is None
        t.record_failure("A@x.dz", "1.1.1.1")
        clock.now += 1
    assert t.retry_after(" a@x.dz ", "1.1.1.1") == 57  # normalised email; oldest failure at 1000, now 1003
    assert t.retry_after("a@x.dz", "2.2.2.2") is None  # other IP unaffected
    clock.now = 1000 + 60
    assert t.retry_after("a@x.dz", "1.1.1.1") is None  # oldest failure expired


def test_success_resets_account_but_not_ip_counter():
    t = LoginThrottle(max_per_account=2, max_per_ip=3, window_seconds=60, clock=Clock())
    t.record_failure("a@x.dz", "ip")
    t.record_failure("a@x.dz", "ip")
    assert t.retry_after("a@x.dz", "ip") is not None
    t.reset("a@x.dz", "ip")
    assert t.retry_after("a@x.dz", "ip") is None
    t.record_failure("b@x.dz", "ip")  # 3rd failure from this IP -> IP limit reached
    assert t.retry_after("c@x.dz", "ip") is not None


def test_concurrent_burst_cannot_overshoot_the_account_limit():
    import threading

    t = LoginThrottle(max_per_account=5, max_per_ip=1000, window_seconds=60, clock=Clock())
    let_through = []
    start = threading.Barrier(40)

    def attempt():
        start.wait()  # all 40 check at once, before any password check finishes
        if t.acquire("a@x.dz", "ip").retry_after is None:
            let_through.append(1)

    threads = [threading.Thread(target=attempt) for _ in range(40)]
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    assert len(let_through) == 5


def test_success_and_abandoned_attempts_release_their_reservation():
    t = LoginThrottle(max_per_account=2, max_per_ip=2, window_seconds=60, clock=Clock())
    a = t.acquire("a@x.dz", "ip")
    t.abandoned("a@x.dz", "ip", a)  # e.g. a DB error: not a failed guess
    b = t.acquire("a@x.dz", "ip")
    t.succeeded("a@x.dz", "ip", b)  # correct password frees the account and the IP slot
    assert t.acquire("a@x.dz", "ip").retry_after is None
    assert t.acquire("b@x.dz", "ip").retry_after is None  # 2nd held slot from this IP
    assert t.acquire("c@x.dz", "ip").retry_after is not None  # IP limit reached by real failures
