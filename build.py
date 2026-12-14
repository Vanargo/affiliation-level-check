"""Produce a self-contained HTML file using Python's Unicode tables."""
import json
from pathlib import Path


def build(path, names, model, records, answers):
    demo = [[f'demo-{i}', text, key, ['ancestor','exact'][a[2]]]
            for (i, text, key), a in zip(records, answers) if i in (38,127)]
    fold, ranges = {}, []
    start = None
    for i in range(0x110000):
        c = chr(i)
        if c.casefold() != c:
            fold[c] = c.casefold()
        if c.isalnum():
            if start is None:
                start = c
        elif start is not None:
            ranges.append(start+'-'+chr(i-1))
            start = None
    payload = json.dumps(dict(model=model, names=names, fold=fold, demo=demo,
                              ranges=''.join(ranges)), ensure_ascii=False).replace('<',r'\u003c')
    html = Path('page.html').read_text('utf8').replace('__SCRIPT__', Path('app.js').read_text('utf8'))
    path.write_bytes(html.replace('__DATA__', payload).encode())
