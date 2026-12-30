"""Synthetic specification checks only. No live evidence or authorization."""
from dataclasses import dataclass, replace, fields
from itertools import product


@dataclass(frozen=True)
class Scope:
    source: str
    controller: str
    port: str
    device: str
    consumer: str
    incarnation: str
    epoch: str
    generation: int


def observe(expected, received, emitted, now, held, domain, event):
    # Synthetic ticks, same clock. No product validity window is selected here.
    valid = (expected == received and 0 <= now - emitted < 10
             and domain == "guest" and event == "key-up")
    return ("observed" if valid else "unknown", held)


def check():
    current = Scope("host", "xhci0", "p", "keyboard", "guest", "vm1", "E2", 7)
    variants = [current]
    for field in fields(current):
        variants.append(replace(current, **{field.name: 8 if field.name == "generation" else "other"}))
    cases = 0
    for scope, tick, held, domain, event in product(
            variants, [89, 90, 91, 100, 101], [True, False],
            ["guest", "controller"], ["key-up", "key-down"]):
        expected = "observed" if (scope is current and tick in (91, 100)
                                  and domain == "guest" and event == "key-up") else "unknown"
        if observe(current, scope, tick, 100, held, domain, event) != (expected, held):
            raise RuntimeError((scope, tick, held, domain, event))
        cases += 1
    print("SYNTHETIC_WITNESS_CASES_PASS", cases, "LIVE_PROOF_NOT_TESTED")


if __name__ == "__main__":
    check()
