import csv
from collections import Counter, defaultdict
from statistics import median


def check_delivery(run, inputs, errors, check_blocks):
    sends = {}
    replies = defaultdict(dict)
    previous = -1
    try:
        with (run / "client-events.csv").open(newline="") as log:
            reader = csv.reader(log, strict=True)
            if next(reader, []) != ["event", "tid", "replica", "monotonic_ns"]:
                raise ValueError("invalid header")
            for event, raw_tid, raw_replica, raw_stamp in reader:
                tid, replica, stamp = map(int, (raw_tid, raw_replica, raw_stamp))
                if tid not in inputs or replica not in range(4) or stamp < previous:
                    raise ValueError(f"invalid client event at line {reader.line_num}")
                previous = stamp
                if event == "send" and tid not in sends and replica == tid % 4:
                    sends[tid] = stamp
                elif event == "ack" and tid in sends:
                    replies[tid].setdefault(replica, stamp)
                else:
                    raise ValueError(f"unexpected {event} for tid {tid} at line {reader.line_num}")
    except (OSError, ValueError, csv.Error) as error:
        errors.append(f"client-events.csv: {error}")

    rows = []
    confirmed = set()
    for tid in inputs:
        if tid not in sends or len(replies[tid]) < 2:
            errors.append(f"tid {tid}: send or replies from two distinct replicas missing")
            continue
        first, second = list(replies[tid])[:2]
        stamp = replies[tid][second]
        rows.append((tid, sends[tid], first, second, stamp, (stamp - sends[tid]) / 1_000_000))
        confirmed.add(tid)

    with (run / "client-latency.csv").open("w", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("tid", "send_ns", "first_replica", "second_replica", "second_ack_ns", "latency_ms"))
        writer.writerows(rows)

    report = ["", f"Client sends: {len(sends)}. Confirmed by two distinct replicas: {len(confirmed)}."]
    reference = None
    reference_blocks = None
    for replica in range(4):
        name = f"replica{replica}.log"
        try:
            with (run / name).open() as log:
                history = []
                blocks = []
                for line in log:
                    if line.startswith("deliver,"):
                        history.append(int(line.split(",", 1)[1]))
                    elif line.startswith("block,"):
                        _, epoch, tid = line.split(",")
                        blocks.append((int(epoch), int(tid)))
        except (OSError, ValueError) as error:
            errors.append(f"{name}: {error}")
            continue
        if check_blocks:
            epochs = [epoch for epoch, tid in blocks]
            if [tid for epoch, tid in blocks] != history or any(a >= b for a, b in zip(epochs, epochs[1:])):
                errors.append(f"{name}: callbacks differ from increasing Alea block epochs")
            if reference_blocks is None:
                reference_blocks = blocks
            elif blocks != reference_blocks:
                errors.append(f"{name}: epoch/tid sequence differs from replica0.log")
        counts = Counter(history)
        missing = sorted(confirmed - counts.keys())
        if missing:
            errors.append(f"{name}: missing confirmed tids {missing}")
        if counts != inputs:
            errors.append(f"{name}: delivery IDs or multiplicities differ from input")
        if reference is None:
            reference = history
        elif history != reference:
            errors.append(f"{name}: delivery order differs from replica0.log")
        report.append(f"- Replica {replica}: {len(history)} deliveries, {len(missing)} confirmed tids missing.")
    if rows:
        report.append(f"\nMedian client latency: {median(row[-1] for row in rows):.3f} ms.")
    return report
