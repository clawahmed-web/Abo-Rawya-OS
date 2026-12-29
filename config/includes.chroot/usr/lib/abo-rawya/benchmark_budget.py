"""Running the benchmark without eating the assistant's allowance.

The benchmark asks a hundred questions at once, and each one costs neurons from the
same free daily allowance the owner's chat needs. So the benchmark gets its own
smaller cap: it stops when its cap is reached, says how much it spent, and leaves
the rest of the day to the chat.

Four rules:

* The benchmark's cap is smaller than the day's allowance, on purpose. The chat
  comes first.
* A task is never started if its likely cost would cross the cap. The run stops
  before the crossing, not after it.
* Nothing is retried to make a number look better. A task that fails is recorded as
  failed and the run moves on.
* Nothing here talks to the gateway. The caller passes the one function that asks,
  so the tests run on canned answers and spend nothing.
"""
BENCHMARK_CAP = 5000
STOPPED_AT_CAP = "البنشمارك وقف عند سقفه عشان يسيب باقي الحصة للشات."


class Budget(object):
    """A cap for one benchmark run, with the count kept as it goes."""

    def __init__(self, cap=BENCHMARK_CAP, expected_cost=None):
        if isinstance(cap, bool) or not isinstance(cap, int) or cap <= 0:
            raise ValueError("a cap is a whole number of neurons")
        if expected_cost is not None:
            if isinstance(expected_cost, bool) or not isinstance(expected_cost, (int, float)) or expected_cost <= 0:
                raise ValueError("an expected cost is a number above zero")
        self.cap = cap
        self.expected = float(expected_cost) if expected_cost is not None else None
        self.spent = 0.0
        self.count = 0

    def remaining(self):
        return max(0.0, self.cap - self.spent)

    def average(self):
        """What a task has cost so far, or nothing before the first one."""
        return self.spent / self.count if self.count else None

    def allows(self, cost=None):
        """Would one more task fit under the cap?

        A cost the caller knows wins. Otherwise the average of what the run has
        spent so far is used, so the cap is not crossed by a task that turns out to
        cost more than what is left. Before the first task there is nothing to go
        on, and the first one is allowed.
        """
        if cost is not None:
            return float(cost) <= self.remaining()
        if self.expected is not None:
            return self.expected <= self.remaining()
        seen = self.average()
        if seen is None:
            return self.remaining() > 0
        return seen <= self.remaining()

    def spend(self, neurons):
        if isinstance(neurons, bool) or not isinstance(neurons, (int, float)) or neurons < 0:
            raise ValueError("a neuron count is a number from zero")
        self.spent += float(neurons)
        self.count += 1
        return self.spent


def run(tasks, budget, ask, model):
    """Ask every task until the cap is reached, then stop and say so."""
    if not isinstance(tasks, (list, tuple)):
        raise ValueError("tasks are a list")
    if not isinstance(budget, Budget):
        raise ValueError("run takes a budget")
    if not callable(ask):
        raise ValueError("ask is the function that sends one task")
    done = []
    skipped = []
    stopped = None
    for task in tasks:
        if not budget.allows():
            stopped = STOPPED_AT_CAP
            skipped.append(task)
            continue
        if stopped:
            skipped.append(task)
            continue
        try:
            answer = ask(model, task)
        except Exception as problem:
            done.append({"task": task, "ok": False, "why": str(problem)[:200]})
            continue
        if not isinstance(answer, dict):
            done.append({"task": task, "ok": False, "why": "the answer was not a report"})
            continue
        budget.spend(answer.get("neurons", 0) or 0)
        done.append({
            "task": task,
            "ok": bool(answer.get("ok")),
            "neurons": float(answer.get("neurons", 0) or 0),
            "ms": answer.get("ms"),
        })
        if not budget.allows():
            stopped = STOPPED_AT_CAP
    return {
        "done": done,
        "skipped": skipped,
        "ran": len(done),
        "skipped_count": len(skipped),
        "spent": budget.spent,
        "remaining": budget.remaining(),
        "cap": budget.cap,
        "stopped": stopped,
    }
