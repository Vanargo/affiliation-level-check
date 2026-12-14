"""ALC-01. Model definitions in docs/methodology.md."""
import time
import warnings
import psutil
import numpy as np
from scipy.sparse import hstack
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold

from prepare import normalize, check, dump

WORDS = set('department dept division faculty school laboratory lab unit section кафедра факультет лаборатория département faculté departamento facultad dipartimento fakultät'.split())
METHODS = ['B0', 'B1', 'B2', 'M0', 'M1', 'M2']
SEED = 20261214


def features(raw, name):
    text = normalize(raw)
    t, n = text.split(), normalize(name).split()
    check(t and n, 'Empty words')
    a, b = set(t), set(n)
    common = len(a & b)
    return text, [int(bool(a & WORDS)), min(len(t)/50, 1), min(raw.count(',')/10, 1),
                  common/len(b), common/len(a), common/len(a | b),
                  int(' '+' '.join(n)+' ' in ' '+text+' '), int(bool((a-b) & WORDS))]


def inputs(rows, names):
    text, numbers = zip(*(features(raw, names[key]) for _, raw, key in rows))
    return text, np.array(numbers)


def threshold(j, y):
    # Integer numerator of BA with a common denominator. Largest t wins ties.
    pos = y == 1
    check(pos.any() and (~pos).any(), 'Missing class')
    def quality(t):
        return (j[pos] >= t).sum() * (~pos).sum() + (j[~pos] < t).sum() * pos.sum()
    return max((quality(i/100), i/100) for i in range(102))[1]


def matrices(x, extra):
    return [hstack([x, extra[:, :k]], format='csr') for k in (3, 8)]


def train(rows, names, y):
    text, extra = inputs(rows, names)
    vec = TfidfVectorizer(analyzer='char_wb', ngram_range=(3, 5), lowercase=False, min_df=2)
    a, b = matrices(vec.fit_transform(text), extra)
    models = [LogisticRegression(class_weight='balanced', solver='lbfgs', C=1,
                                 penalty='l2', max_iter=2000, tol=1e-4) for _ in range(2)]
    models.append(RandomForestClassifier(n_estimators=300, min_samples_leaf=3, n_jobs=1,
                                         class_weight='balanced', random_state=SEED))
    with warnings.catch_warnings():
        warnings.simplefilter('error', ConvergenceWarning)
        for model, x in zip(models, [a, b, b]):
            model.fit(x, y)
    return vec, threshold(extra[:, 5], y), models


def snapshot(model, out):
    vec, t, (m0, m1, forest) = model
    obj = dict(version='1.0.0', words=sorted(WORDS), grams=vec.get_feature_names_out().tolist(),
               idf=vec.idf_.tolist(), w=m1.coef_[0].tolist(), bias=float(m1.intercept_[0]))
    dump(out/'model.json', obj)
    dump(out/'other.json', dict(threshold=t, w=m0.coef_[0].tolist(), bias=float(m0.intercept_[0]),
        trees=[{k: getattr(tree.tree_, k).tolist() for k in
                ('children_left', 'children_right', 'feature', 'threshold', 'value')}
               for tree in forest.estimators_]))
    return obj


def predict(model, rows, names, timings=None):
    vec, t, (m0, m1, forest) = model
    text, extra = inputs(rows, names)
    x = vec.transform(text)
    a, b = matrices(x, extra)
    ops = [lambda: np.zeros(len(rows)), lambda: 1-extra[:, 0], lambda: extra[:, 5] >= t,
           lambda: m0.decision_function(a), lambda: m1.decision_function(b),
           lambda: forest.predict_proba(b)[:, 1]]
    pred = []
    for method, op in zip(METHODS, ops):
        start = time.perf_counter()
        values = op()
        if timings is not None:
            timings[method] = [time.perf_counter()-start, psutil.Process().memory_info().rss]
        if method == 'M1':
            score = values
        pred.append((values > (0.5 if method == 'M2' else 0)).astype(int))
    return [[row[0], *p, s, int(nnz == 0)] for row, p, s, nnz in
            zip(rows, np.array(pred).T.tolist(), score.tolist(), x.getnnz(axis=1))]


def fivefold(rows, names, y, groups):
    results = []
    for fold, (a, b) in enumerate(GroupKFold(5).split(rows, y, groups)):
        check(not set(groups[a]) & set(groups[b]), 'Overlapping folds')
        model = train([rows[i] for i in a], names, y[a])
        results.extend([*p, fold] for p in predict(model, [rows[i] for i in b], names))
    return sorted(results)
