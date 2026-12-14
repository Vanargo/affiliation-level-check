"""Run ALC-01 in a fresh directory. No result or source file is overwritten."""
import os
for var in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'BLIS_NUM_THREADS'):
    os.environ[var] = '1'

import argparse
import csv
import json
import platform
import subprocess
import sys
import time
from pathlib import Path
import numpy as np
import psutil

from browser import verify
from build import build
from evaluate import table, evaluate, join
from models import METHODS, fivefold, train, predict, snapshot
from prepare import sha, prepare, check, download, dump


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha(path.read_bytes())


def revision():
    return subprocess.check_output(['git','rev-parse','HEAD'], text=True).strip()


def run(args):
    started = time.perf_counter()
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    status = out / 'status.txt'
    status.write_text('incomplete')
    if args.download:
        download(args.inputs)
    names = prepare(args.inputs, out)
    print('Audit complete', flush=True)
    if args.stage == 'prepare':
        return
    rows, ans = [read(out/name) for name in ('inputs0.json','answers0.json')]
    a = np.array(ans)
    dev = fivefold(rows, names, a[:,2], a[:,1])
    dump(out/'folds.json', dev)
    dump(out/'development.json', table(join(ans, dev)))
    trained = train(rows, names, a[:,2])
    model = snapshot(trained, out)
    path = out/'affiliation-level-check.html'
    build(path, names, model, rows, ans)
    reference = predict(trained, rows, names)
    dump(out/'dev.json', reference)
    print('Testing development browser', flush=True)
    browser = verify(path, rows, reference, out, True)
    dump(out/'browser-dev.json', browser)
    files = ['split.csv','inputs0.json','answers0.json','inputs1.json','model.json','other.json',
             'folds.json','dev.json',path.name,'audit.json']
    freeze = dict(commit=revision(), python=platform.python_version(), version='ALC-01',
                  threshold=trained[1], os=platform.system(), machine=platform.machine(),
                  files={f:digest(out/f) for f in files},
                  source={f.as_posix():digest(f) for f in sorted([*Path('.').glob('*.py'),
                       Path('app.js'),Path('page.html'),Path('requirements.txt'),
                       Path('docs/experiment-protocol.md'),Path('docs/methodology.md')])})
    dump(out/'freeze.json',freeze)
    if args.stage == 'dev':
        status.write_text('development only')
        return
    prior = read(args.reference/'freeze.json')
    for key in ('python','files','source','threshold'):
        check(freeze[key] == prior[key], 'Changed since reference: '+key)
    print('Frozen. Predicting held-out rows', flush=True)
    test = read(out/'inputs1.json')
    timings = {}
    predictions = predict(trained, test, names, timings)
    target = out/'predictions.json'
    dump(target,predictions)
    fingerprint = digest(target)
    (out/'predictions.sha256').write_text(fingerprint)
    check(len({p[0] for p in predictions}) == len(predictions) == 366, 'Prediction coverage')
    if args.stage == 'repeat':
        check(digest(args.reference/'predictions.json') == fingerprint, 'Repeat predictions')
    # Only the evaluation stage loads the held-out answers after preparation.
    data = join(read(out/'answers1.json'), read(target))
    check(data[:,2].sum() == 89 and data[:,3].sum() == 341 and
          len(set(data[:,1])) == 242, 'Evaluation denominators')
    with (out/'paired.csv').open('w',newline='',encoding='utf8') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['row','group','truth','unanimous',*METHODS,'version'])
        writer.writerows([*r,'ALC-01-v1'] for r in data)
    result = evaluate(data)
    dump(out/'metrics.json',result)
    if args.stage == 'repeat':
        for name in ('paired.csv','metrics.json','development.json'):
            check(digest(out/name) == digest(args.reference/name), name)
    dump(out/'browser-final.json', verify(path, test, predictions, out))
    mem = psutil.Process().memory_info()
    dump(out/'resources.json',dict(seconds=time.perf_counter()-started,
         peak_process_bytes=getattr(mem,'peak_wset',None),prediction_seconds_and_rss=timings))
    print(result['full'],flush=True)
    status.write_text('complete')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['prepare','dev','final','repeat'])
    parser.add_argument('out',type=Path)
    parser.add_argument('--inputs',type=Path,default=Path('data'))
    parser.add_argument('--reference',type=Path)
    parser.add_argument('--download',action='store_true')
    args = parser.parse_args()
    if args.stage in ('final','repeat') and not args.reference:
        parser.error('Supply --reference pointing to the development or final run')
    run(args)
