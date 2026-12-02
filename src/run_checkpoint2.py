import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


parser = argparse.ArgumentParser()
parser.add_argument('--input', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
args = parser.parse_args()

out = args.out.resolve()
out.mkdir(parents=True)
print(f'Run directory: {out}', flush=True)
src = Path(__file__).resolve().parent
workload = src / 'workload'
shutil.copyfile(args.input, out / 'input.csv')
with (out / 'input.csv').open() as source:
    count = sum(1 for _ in csv.DictReader(source))

revision = '543786ef199a'
image = json.loads(subprocess.check_output(['docker', 'image', 'inspect', f'alea-bft:{revision}']))[0]
config = {
    'measurement_version': 3, 'faults': 0, 'confirmation_threshold': 2,
    'replica_dispatch': 'serialized input and message handling',
    'source_sha256': {path: hashlib.sha256((src / path).read_bytes()).hexdigest() for path in
                      ('build.sh', 'docker/Dockerfile', 'docker/delivery.patch', 'docker/confirmed.patch',
                       'docker/run.py', 'run_checkpoint2.py', 'workload/client.py', 'workload/run.sh',
                       'analysis/validate.py', 'analysis/delivery.py')},
    'revision': revision, 'image_id': image['Id'], 'platform': 'linux/amd64',
    'protocol': 'alea', 'replicas': 4, 'client_id': 0, 'batch_size': 1,
    'requests': count, 'requests_per_second': 10, 'payload_bytes': 128,
    'drain_seconds': 5, 'client_timeout_seconds': 60 + (count + 9) // 10,
}
(out / 'config.json').write_text(json.dumps(config, indent=2) + '\n')
parties = {'replicas': ['127.0.0.1'] * 4, 'clients': ['127.0.0.1']}
(out / 'parties.json').write_text(json.dumps(parties) + '\n')

container = subprocess.check_output([
    'docker', 'create', '--platform', config['platform'], '--user', f'{os.getuid()}:{os.getgid()}',
    '--mount', f'type=bind,src={out},dst=/run',
    '--mount', f'type=bind,src={workload},dst=/workload,readonly',
    image['Id'], 'python3', '/alea/run.py',
], text=True).strip()
try:
    with (out / 'stand.log').open('w') as log, subprocess.Popen(
        ['docker', 'start', '-a', container], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    ) as process:
        for line in process.stdout:
            print(line, end='', flush=True)
            log.write(line)
        if process.wait():
            raise SystemExit(process.returncode)
finally:
    subprocess.run(['docker', 'rm', '-f', container], check=True, stdout=subprocess.DEVNULL)

sys.exit(subprocess.call([sys.executable, src / 'analysis/validate.py', out]))
