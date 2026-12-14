"""Reconstruct the frozen AffRoDB split. See docs/data.md."""
import hashlib
import io
import csv
import json
import unicodedata as ud
import urllib.request
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import ijson

ROR = 'v1.40-2024-01-10-ror-data'
INPUTS = {
    'datafile.json': ('15322098', 'dcba6ab8f8f94b4166fb90fe5426866cf7aa6f39953fd31c50afd9d5908f64bd'),
    ROR+'.zip': ('10482057', '0739b3a7cb89ae99988ec299c7b98ec5fd6c93d47be2b0d3173cb27ec4ab4e94')
}
SPLIT = '9513fe96441ee2d464df703ba0811c9ca2254442b5f4dd73db901a58684e2aa3'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dump(path, obj):
    path.write_bytes(json.dumps(obj, ensure_ascii=False, allow_nan=False,
                                separators=(',', ':')).encode())


def download(folder):
    folder.mkdir(exist_ok=True, parents=True)
    for name, (release, digest) in INPUTS.items():
        path = folder / name
        if not path.exists():
            url = f'https://zenodo.org/api/records/{release}/files/{name}/content'
            with urllib.request.urlopen(url, timeout=120) as stream:
                raw = stream.read()
            check(sha(raw) == digest, f'Unexpected download: {name}')
            with path.open('xb') as f:
                f.write(raw)
        check(sha(path.read_bytes()) == digest, f'Wrong file: {name}')


def normalize(text):
    s = ud.normalize('NFKC', text).casefold()
    return ' '.join(''.join(x if x.isalnum() else ' ' for x in s).split())


def registry(path):
    names, active = {}, set()
    with zipfile.ZipFile(path) as z:
        check(sorted(z.namelist()) == [ROR+'.csv', ROR+'.json'], 'Archive structure')
        with z.open(ROR+'.json') as f:
            for obj in ijson.items(f, 'item'):
                key = obj['id']
                check(key not in names and obj['name'].strip(), key)
                names[key] = obj['name']
                if obj['status'] == 'active':
                    active.add(key)
        with z.open(ROR+'.csv') as f:
            other = set()
            for row in csv.DictReader(io.TextIOWrapper(f, encoding='utf-8-sig', newline='')):
                key = row['id']
                check(key not in other and names[key] == row['name'], key)
                other.add(key)
        check(other == names.keys() and len(other) == 107824, 'Registry mismatch')
    return names, active


def labels(obj):
    check(set(obj) == {'exact', 'ancestor'}, 'Unexpected label fields')
    result = []
    for k in ('ancestor', 'exact'):
        a = obj[k]
        check(isinstance(a, list) and all(isinstance(s, str) and s for s in a)
              and len(set(a)) == len(a), 'Bad label list')
        result.append(set(a))
    check(not result[0] & result[1], 'Duplicate ID across labels')
    return result


def expert(obj):
    check(set(obj) in ({'expert_id', 'matches'}, {'expert_id', 'mathces'}), 'Expert keys')
    return labels(obj.get('matches', obj.get('mathces')))


def groups(keys):
    """Walk connected components of the row-key bipartite graph."""
    index = defaultdict(list)
    for i, row in keys.items():
        for key in row:
            index[key].append(i)
    group = {}
    for first in sorted(keys):
        todo = [first]
        while todo:
            i = todo.pop()
            if i not in group:
                group[i] = first
                for key in keys[i]:
                    todo.extend(index.pop(key, ()))
    return group


def prepare(folder, out):
    check(ud.unidata_version == '15.0.0', 'Use Python 3.12 with Unicode 15.0')
    for name, (_, digest) in INPUTS.items():
        check(sha((folder / name).read_bytes()) == digest, f'Wrong input: {name}')
    names, active = registry(folder / (ROR+'.zip'))
    keys, keep, excluded = {}, {}, {}
    counts = Counter()
    with (folder / 'datafile.json').open(encoding='utf8') as f:
        for i, line in enumerate(f, 1):
            try:
                obj = json.loads(line)
                final = labels(obj['final_judgment'])
                votes = [expert(v) for v in obj['experts_judgements']]
                counts['mathces'] += sum('mathces' in v for v in obj['experts_judgements'])
                counts['exact'] += len(final[1])
                counts['ancestor'] += len(final[0])
                ids = final[0] | final[1]
                raw = obj['raw_affiliation_string']
                check(ids and ids <= active and normalize(raw) and len(votes) in (2, 3), 'Data')
                keys[i] = ({('id', k) for k in ids} | {('text', normalize(raw))} |
                           {('doi', k.strip().casefold()) for k in obj['extracted_dois']})
                if len(ids) == 1:
                    keep[i] = (raw, next(iter(ids)), int(bool(final[1])), all(v == final for v in votes))
                else:
                    excluded[i] = f'multiple IDs ({len(ids)})'
            except Exception as exc:
                raise ValueError(f'AffRoDB line {i}: {exc}') from exc
    g = groups(keys)
    check((len(keys), len(set(g.values())), len(excluded), g[1318], g[1319])
          == (1374, 807, 89, 22, 22) and 39 in excluded and 736 in excluded, 'Group totals')
    check(counts == dict(mathces=105, exact=381, ancestor=1103), 'Annotation totals')
    parts = [[], []]
    truth = [[], []]
    seen = [set(), set()]
    lines = []
    for i, (raw, key, y, unanimous) in keep.items():
        p = int(int(sha(f'alc-v1|{g[i]}'.encode()), 16) % 10 < 3)
        seen[p].update(keys[i])
        parts[p].append((i, raw, key))
        truth[p].append((i, g[i], y, unanimous))
        lines.append(f'{i},{g[i]},{p}\n')
    split = ''.join(lines).encode()
    check(sha(split) == SPLIT and split == Path('docs/split.csv').read_bytes(), 'Split mismatch')
    check(not seen[0] & seen[1], 'Shared keys')
    for p, expected in enumerate([(919, 540, 233, 868), (366, 242, 89, 341)]):
        i, group, y, agree = zip(*truth[p])
        check((len(i), len(set(group)), sum(y), sum(agree)) == expected, 'Counts')
        dump(out / f'inputs{p}.json', parts[p])
        dump(out / f'answers{p}.json', truth[p])
    dump(out / 'exclusions.json', excluded)
    dump(out / 'audit.json', dict(counts, registry=len(names), groups=len(set(g.values())),
                                  shared=0, split=SPLIT, files=INPUTS))
    (out / 'split.csv').write_bytes(split)
    return names
