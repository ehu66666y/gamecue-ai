"""Account for observed matcher deadlines in hosted .NET dialogue checks.

Only CI opts in. Each row starts from a new port, and the launch function
runs a whole batch in a new process. Never combine rows from different runs.
The caller still compares the complete, uninterrupted trace to the release
receipt or to every archived field. Normal local replay stays single-pass.
"""

MAX_PASSES = 3
DEADLINE_MS = 20


def require(condition, message):
    if not condition:
        raise ValueError(message)


def stalled(row, frequency, index):
    current = row["reason"] == "timeout"
    previous = row["leadReason"] == "timeout"
    if not current and not previous:
        return False
    require(not (current and previous), f"consecutive timeouts at row {index}")
    # A late measurement alone is not a timeout. Require the reader's explicit
    # signal and the corresponding stopwatch, including on a preceding turn.
    for hit, field in ((current, "ticks"), (previous, "leadTicks")):
        if hit:
            require(type(row[field]) is int and row[field] * 1000 >= DEADLINE_MS * frequency,
                    f"unexplained early timeout at row {index}")
    flags = ("hasToken", "canConfirm", "stale", "accepted", "settled", "repeated")
    require(row["route"] in ("clarify", "cancel") and
            all(row[k] is False for k in flags) and type(row["writes"]) is int and
            row["writes"] == 0 and all(row[k] == "" for k in
            ("verb", "target", "writtenVerb", "writtenTarget")),
            f"unsafe timeout at row {index}")
    if previous:
        require(row["previous"] is False and row["reserved"] is False and
                row["priorVerb"] == row["priorTarget"] == "",
                f"timed out lead retained authority at row {index}")
    return True


def complete_batch(launch, turns, schedules):
    """Require a full exact pass, with no recurring or unsafe deadline event."""
    seen = set()
    interrupted = []
    size = turns * schedules
    require(turns > 0 and schedules > 0, "empty replay")
    for attempt in range(1, MAX_PASSES + 1):
        trace = launch()
        frequency = trace["frequency"]
        rows = trace["rows"]
        require(trace["host"] == "dotnet" and len(rows) == size and
                type(frequency) is int and frequency > 0, "invalid replay")
        affected = set()
        for index, row in enumerate(rows):
            if not stalled(row, frequency, index):
                continue
            turn = index % turns
            print(f"::warning::Matcher deadline, pass {attempt}, row {index}, "
                  f"preceding {row['leadTicks'] * 1000 / frequency:.3f} ms, "
                  f"current {row['ticks'] * 1000 / frequency:.3f} ms, no write", flush=True)
            require(turn not in seen, f"repeated matcher timeout on turn {turn}")
            seen.add(turn)
            affected.add(index)
            # A burst of timeouts is a performance failure, even if safe.
            require(1000 * len(seen) <= size, "more than one timeout per thousand rows")
        if affected:
            interrupted.append((rows, affected))
            continue
        # Preserve every non-timing field on all unaffected requests. For a
        # current-turn timeout the earlier turn must still agree in full.
        for earlier, affected in interrupted:
            for i, (old, new) in enumerate(zip(earlier, rows, strict=True)):
                fields = old.keys() - {"ticks", "leadTicks"}
                if i in affected:
                    fields = () if old["leadReason"] == "timeout" else (
                        "previous", "reserved", "priorVerb", "priorTarget", "leadReason")
                require(old.keys() == new.keys() and
                        all(type(old[k]) is type(new[k]) and old[k] == new[k] for k in fields),
                        f"non-timing change on row {i}")
        print(f"Complete .NET replay, pass {attempt}, {size} rows, "
              f"{len(seen)} earlier matcher deadlines", flush=True)
        return trace
    raise ValueError("no complete replay without timeouts")
