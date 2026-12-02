import csv
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def check(source, edit, expected):
    with tempfile.TemporaryDirectory() as tmp:
        run = Path(tmp) / "run"
        shutil.copytree(source, run)
        edit(run)
        result = subprocess.run([sys.executable, Path(__file__).with_name("validate.py"), run],
                                capture_output=True, text=True)
        if result.returncode != 1 or expected not in result.stdout:
            raise AssertionError(f"{edit.__name__}: {result.stdout}{result.stderr}")
        print(f"{edit.__name__}: exit 1 | {expected}")


def swap_deliveries(run):
    path = run / "replica1.log"
    lines = path.read_text().splitlines(keepends=True)
    a, b = [i for i, line in enumerate(lines) if line.startswith("deliver,")][:2]
    lines[a], lines[b] = lines[b], lines[a]
    path.write_text("".join(lines))


def drop_delivery(run):
    path = run / "replica2.log"
    lines = path.read_text().splitlines(keepends=True)
    index = next(i for i, line in enumerate(lines) if line.startswith("deliver,"))
    del lines[index]
    path.write_text("".join(lines))


def repeat_sender(run):
    path = run / "client-events.csv"
    with path.open(newline="") as file:
        rows = list(csv.reader(file))
    first_tid = next(row[1] for row in rows if row[0] == "send")
    acks = [row for row in rows if row[:2] == ["ack", first_tid]]
    for row in acks[1:]:
        row[2] = acks[0][2]
    with path.open("w", newline="") as file:
        csv.writer(file).writerows(rows)


if __name__ == "__main__":
    source = Path(sys.argv[1])
    check(source, swap_deliveries, "replica1.log: delivery order differs")
    check(source, drop_delivery, "replica2.log: missing confirmed tids")
    check(source, repeat_sender, "send or replies from two distinct replicas missing")
