import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median


def read_rows(path, errors):
    try:
        with path.open(newline="") as file:
            reader = csv.reader(file, strict=True)
            if path.suffix == ".csv" and next(reader, []) != ["tid", "replica"]:
                raise ValueError("ожидался заголовок tid,replica")
            for fields in reader:
                if path.suffix == ".results" and fields[:1] in (["init"], ["status"]):
                    continue
                yield fields
    except (OSError, ValueError, csv.Error) as error:
        errors.append(f"{path.name}: {error}")


def requests(run, name, errors):
    counts = Counter()
    for fields in read_rows(run / name, errors):
        try:
            raw_tid, raw_replica = fields
            tid = int(raw_tid)
        except ValueError:
            errors.append(f"{name}: неверная строка {fields}")
            continue
        counts[tid] += 1
        try:
            correct = int(raw_replica) == tid % 4
        except ValueError:
            correct = False
        if not correct:
            errors.append(f"{name}: ID {tid}: адресат {raw_replica}, ожидался {tid % 4}")
    return counts


def validate(run):
    errors = []
    inputs = requests(run, "input.csv", errors)
    sent = requests(run, "sent.csv", errors)
    if not inputs:
        errors.append("input.csv: пустой вход")
    for tid, count in inputs.items():
        if count != 1:
            errors.append(f"input.csv: ID {tid} повторён")
        if sent[tid] != 1:
            errors.append(f"sent.csv: ID {tid}: отправок {sent[tid]}, ожидалась 1")
    for tid in sent.keys() - inputs.keys():
        errors.append(f"sent.csv: посторонний ID {tid}")

    rows = []
    pairs = Counter()
    for replica in range(4):
        name = f"replica{replica}.results"
        events = defaultdict(list)
        for fields in read_rows(run / name, errors):
            try:
                kind, raw_stamp, raw_tid = fields
                tid = int(raw_tid)
            except ValueError:
                errors.append(f"{name}: неверная строка {fields}")
                continue
            if tid not in inputs:
                errors.append(f"{name}: посторонний ID {tid}")
            elif tid % 4 != replica:
                errors.append(f"{name}: ID {tid}: ожидалась реплика {tid % 4}")
            try:
                stamp = int(raw_stamp)
            except ValueError:
                errors.append(f"{name}: ID {tid}: неверное время {raw_stamp}")
                continue
            events[tid].append((kind, stamp))

        for tid in inputs:
            if tid % 4 != replica:
                continue
            record = events[tid]
            kinds = [kind for kind, stamp in record]
            if kinds != ["in", "out"]:
                actual = ", ".join(kinds) or "нет событий"
                errors.append(f"{name}: ID {tid}: ожидались in, out; получено {actual}")
                continue
            start, end = record[0][1], record[1][1]
            if end < start:
                errors.append(f"{name}: ID {tid}: out_ms меньше in_ms")
                continue
            rows.append((tid, replica, start, end, end - start))
            pairs[replica] += 1

    with (run / "summary.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["tid", "replica", "in_ms", "out_ms", "processing_ms"])
        writer.writerows(sorted(rows))
    report = ["# Проверка", "", f"Отправки (ожидалось / получено): {len(inputs)} / {sum(sent.values())}.", ""]
    expected = Counter(tid % 4 for tid in inputs)
    for replica in range(4):
        report.append(f"- Реплика {replica}, пары: {expected[replica]} / {pairs[replica]}.")
    if errors:
        report.extend(["", "Проверка не пройдена.", ""])
        report.extend(f"- {error}" for error in errors)
    else:
        report.extend(["", f"Проверка пройдена. Медиана: {median(row[-1] for row in rows)} мс."])
    result = "\n".join(report) + "\n"
    (run / "validation.md").write_text(result)
    print(result, end="")
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(validate(Path(sys.argv[1])))
