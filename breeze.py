"""One synchronous cycle; run on the panel worker, never on the UI thread."""

import json
import time
from time import monotonic as clock

import boost as b

LIMIT = 14
TARGET = min(b.LEVEL, LIMIT)
UP = 12
DOWN = 15
TOTAL = b.DURATION
STEPS = (1, 2, 4, 6, 8, 9, 10)
receipt = b.DATA / "cycle.json"


def remember(old, level, previous=None):
    tmp = receipt.with_suffix(".new")
    tmp.write_text(json.dumps([old, level, previous]))
    tmp.replace(receipt)


def finish(d, old):
    s = b.status(d)
    if s["power"] == "on" and s["mode"] == "favorite":
        d.set_mode("auto")
        s = b.confirm(d, lambda x: x["mode"] == "auto")
    if (
        s["mode"] == "auto"
        and s["power"] == "on"
        and old != s["favorite_level"]
        and 0 <= old <= LIMIT
    ):
        d.set_favorite_level(old)
        s = b.confirm(d, lambda x: x["mode"] == "auto" and x["favorite_level"] == old)
    receipt.unlink(missing_ok=True)
    return s


def recover(d):
    s = b.status(d)
    if receipt.exists():
        old, *pending = json.loads(receipt.read_text())
        if s["mode"] == "auto" or (s["mode"] == "favorite" and s["favorite_level"] in pending):
            return finish(d, old)
        receipt.unlink(missing_ok=True)
    return s


def cycle(cancel, emit, total=None):
    total = TOTAL if total is None else total
    d = b.connect()
    s = recover(d)
    old = int(s["favorite_level"])
    if cancel.is_set():
        return s
    # Start near the measured automatic speed if the room is already dusty.
    rpm = s.get("motor1_speed") or 0
    estimates = dict(zip(STEPS, (700, 744, 851, 1171, 1401, 1550, 1700)))
    start = min(STEPS, key=lambda x: abs(estimates[x] - rpm))
    levels = [n for n in STEPS if start <= n <= TARGET] or [TARGET]
    level = levels[0]
    remember(old, level)
    if s["power"] == "off":
        d.set_power(True)
    d.set_favorite_level(level)
    d.set_mode("favorite")

    def read():
        return b.confirm(
            d,
            lambda x: (
                x["mode"] == "favorite" and x["favorite_level"] == level and x["power"] == "on"
            ),
        )

    s = read()
    t0 = clock()
    end = t0 + total

    def step(n, phase):
        nonlocal level, s
        if n != level:
            remember(old, n, level)
            d.set_favorite_level(n)
            level = n
            s = read()
        emit(phase, end, s)

    for i, n in enumerate(levels):
        if cancel.wait(max(0, t0 + UP * i / max(1, len(levels) - 1) - clock())):
            break
        step(n, "up" if n != TARGET else "hold")
    while not cancel.is_set() and clock() < end - DOWN:
        if cancel.wait(min(12, max(0, end - DOWN - clock()))):
            break
        s = b.status(d)
        if s["power"] != "on" or s["mode"] != "favorite" or s["favorite_level"] != level:
            receipt.unlink(missing_ok=True)
            return s
        emit("hold", end, s)
    t = clock()
    end = min(end, t + DOWN)
    s = b.status(d)
    if s["power"] != "on" or s["mode"] != "favorite" or s["favorite_level"] != level:
        receipt.unlink(missing_ok=True)
        return s
    back = [n for n in reversed(STEPS) if n <= level]
    for i, n in enumerate(back):
        time.sleep(max(0, t + (end - t) * i / len(back) - clock()))
        if clock() >= end:
            break
        step(n, "down")
    time.sleep(max(0, end - clock()))
    return finish(d, old)
