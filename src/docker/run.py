import csv
import json
import subprocess
import time
from pathlib import Path

OUT = Path('/run')
CONFIG = json.loads((OUT / 'config.json').read_text())
REPLICAS = []

def start(command, name):
    with (OUT / f'{name}.log').open('w') as log:
        return subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)

def wait_for(predicate, message):
    while True:
        for i, replica in enumerate(REPLICAS):
            if replica.poll() is not None:
                raise SystemExit(f'Replica {i} code: {replica.returncode}')
        if client.poll() not in (0, None):
            raise SystemExit(f'Cliend code: {client.returncode}')
        if predicate():
            print(message, flush=True)
            return
        if time.monotonic() >= deadline:
            raise SystemExit(f'Timeout: {message}')
        time.sleep(0.1)

def all_logged(marker):
    return all(marker in (OUT / f'replica{i}.log').read_bytes() for i in range(4))

def sent_first():
    path = OUT / 'sent.csv'
    if not path.exists():
        return False
    with path.open() as sent:
        return next(csv.DictReader(sent), None) is not None


try:
    print('Replicas and client: begin statrup', flush=True)
    for i in range(4):
        REPLICAS.append(start([
            'java', '-Dcheckpoint.delivery=true', '-Xms128m', '-Xmx512m', '-jar', '/alea/replica.jar',
            '1', 'alea', str(i), '4', '1', '/run/parties.json', f'/run/replica{i}.results',
        ], f'replica{i}'))
    client = start(['sh', '/workload/run.sh', '/run/input.csv', '/run/sent.csv'], 'client0')
    deadline = time.monotonic() + CONFIG['client_timeout_seconds']
    wait_for(lambda: all_logged(b'Waiting for clients to come up...Done'), 'Client has just started')
    wait_for(lambda: all_logged(b'Waiting for replicas to come up...Done'), 'All replicas hasve just started')
    wait_for(sent_first, 'Requests begin')
    wait_for(lambda: client.poll() == 0, 'Client has just finished')
    with (OUT / 'sent.csv').open() as sent:
        submitted = sum(1 for _ in csv.DictReader(sent))
    if submitted != CONFIG['requests']:
        raise SystemExit(f"Client wrote {submitted} / {CONFIG['requests']}")
    print(f"All requests has sented ({submitted}). Wait time: {CONFIG['drain_seconds']}", flush=True)
    time.sleep(CONFIG['drain_seconds'])
    for i, replica in enumerate(REPLICAS):
        if replica.poll() is not None:
            raise SystemExit(f'Replica {i} ended')
finally:
    for replica in REPLICAS:
        replica.terminate()
    for replica in REPLICAS:
        replica.wait(timeout=15)
