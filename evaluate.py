"""Independent recount and resampling for docs/experiment-protocol.md."""
import numpy as np
from sklearn.metrics import balanced_accuracy_score, confusion_matrix
from models import METHODS, SEED
from prepare import check


def join(truth, pred):
    a = {r[0]: r[1:] for r in truth}
    b = {r[0]: r[1:7] for r in pred}
    check(len(a) == len(truth) == len(b) == len(pred) and a.keys() == b.keys(), 'Key mismatch')
    check(all(len(x) == 6 and set(x) <= {0, 1} for x in b.values()), 'Invalid prediction')
    return np.array([[i, *a[i], *b[i]] for i in sorted(a)], dtype=int)


def metrics(y, pred):
    check(set(y) == {0, 1}, 'Both classes required')
    tn, fp, fn, tp = [sum(x == a and z == b for x, z in zip(y.tolist(), pred.tolist()))
                      for a in range(2) for b in range(2)]
    re, ra = tp/(tp+fn), tn/(tn+fp)
    ba = (re+ra)/2
    check([tn, fp, fn, tp] == confusion_matrix(y, pred).ravel().tolist() and
          abs(ba-balanced_accuracy_score(y, pred)) < 1e-12, 'Recount failed')
    return dict(tn=tn, fp=fp, fn=fn, tp=tp, BA=ba, exact=re, ancestor=ra,
                accuracy=(tp+tn)/len(y), precision_exact=tp/(tp+fp) if tp+fp else None,
                precision_ancestor=tn/(tn+fn) if tn+fn else None)


def table(data):
    return {name: metrics(data[:, 2], col) for name, col in zip(METHODS, data[:, 4:].T)}


def diff(ba):
    return ba[..., 4] - ba[..., :3].max(axis=-1)


def distribution(data):
    # Each row of counts stores class totals and per-method successes by class.
    g, idx = np.unique(data[:, 1], return_inverse=True)
    counts = np.zeros((len(g), 2, 7), dtype=np.int64)
    for k, row in zip(idx, data):
        y = row[2]
        counts[k, y, 0] += 1
        counts[k, y, 1:] += row[4:] == y

    def scores(c):
        valid = (c[:, :, 0] > 0).all(axis=1)
        return (c[valid, :, 1:]/c[valid, :, :1]).mean(axis=1)

    base = scores(counts.sum(axis=0, keepdims=True))[0]
    omit = diff(scores(counts.sum(axis=0) - counts))
    check(len(omit) == len(g), 'Missing class on deletion')
    rng = np.random.Generator(np.random.PCG64(SEED))
    draws = []
    for _ in range(100):
        sample = rng.integers(0, len(g), (100, len(g)), dtype=np.int64)
        draws.append(scores(counts[sample].sum(axis=1)))
    ba = np.concatenate(draws)
    delta = diff(ba)
    lo, hi = np.quantile(delta, [.025, .975], method='linear')
    d = diff(base)
    def verdict(t):
        if len(ba) < 9900:
            return 'descriptive'
        if d >= t and lo > 0:
            return 'supported'
        return 'below' if hi < t else 'uncertain'
    return dict(D=d, lower=lo, upper=hi, omitted=10000-len(ba),
                decisions={str(t): verdict(t) for t in (0, .03, .05)},
                name_gain=base[4]-base[3], forest_gain=base[5]-base[4],
                deletion_shift=dict(zip(map(str, g), (omit-d).tolist())))


def evaluate(data):
    scores = table(data)
    dist = distribution(data)
    check(abs(diff(np.array([x['BA'] for x in scores.values()]))-dist['D']) < 1e-12,
          'Grouped recount')
    return dict(full=scores, unanimous=table(data[data[:, 3] == 1]), comparison=dist)
