"""Small independent examples from docs/verification-plan.md."""
import zipfile
import numpy as np
import pytest
from prepare import labels, expert, groups, normalize, prepare, registry, ROR
from models import threshold, features, predict, train
from evaluate import join, metrics, distribution


def test_bad_files(tmp_path):
    (tmp_path/'datafile.json').write_bytes(b'x')
    with pytest.raises(ValueError, match='Wrong input'):
        prepare(tmp_path, tmp_path)
    with zipfile.ZipFile(tmp_path/'bad.zip','w') as z:
        z.writestr(ROR+'.json','[]')
    with pytest.raises(ValueError, match='Archive structure'):
        registry(tmp_path/'bad.zip')


def test_labels():
    obj = dict(exact=['a','b'],ancestor=[])
    assert labels(obj) == [set(), {'a','b'}]
    assert expert(dict(expert_id=1,matches=obj)) == expert(dict(expert_id=1,mathces=dict(exact=['b','a'],ancestor=[])))
    assert labels(dict(exact=[],ancestor=[])) == [set(),set()]
    for bad in (dict(matches=obj,mathces=obj),dict(match=obj),dict(matches=dict(exact=['a'])),
                dict(matches=dict(exact=['a','a'],ancestor=[])),dict(matches=dict(exact=['b'],ancestor=['b']))):
        with pytest.raises(ValueError):
            expert(dict(expert_id=1,**bad))


def test_bridge():
    assert groups({1:{'doi'},3:{'id'},2:{'doi','id','id2'},4:{'x'}}) == {1:1,2:1,3:1,4:4}


def test_features():
    _, f = features('department of physics north university','north university')
    assert f == [1,.1,0,1,.4,.4,1,1]
    assert features('School school, school','school')[1] == [1,.06,.1,1,1,1,1,0]
    assert normalize('  КАФЕДРА__Straße  e\u0301') == 'кафедра strasse é'
    assert threshold(np.array([.4,.39]),np.array([1,0])) == .4
    assert threshold(np.array([.4,.4]),np.array([1,0])) == 1.01
    with pytest.raises(ValueError):
        features('___','a')


def test_linear():
    rows = [[1,'Alpha','x'],[2,'department alpha','x']]*3
    names = {'x':'Alpha'}
    model = train(rows,names,np.array([1,0]*3))
    vec, _, (_, m, _) = model
    assert 'zzz' not in vec.vocabulary_
    assert predict(model,[[3,'zzzz','x']],names)[0][-1] == 1
    terms = [m.coef_[0,i] * v for i,v in enumerate(vec.transform(['alpha']).toarray()[0])]
    terms += [a*b for a,b in zip(m.coef_[0,-8:], [0,.02,0,1,1,1,1,0])]
    assert predict(model,rows,names)[0][7] == pytest.approx(sum(terms)+m.intercept_[0])
    m.coef_.fill(0)
    m.intercept_.fill(0)
    assert predict(model,rows,names)[0][5] == 0


def test_scores():
    y = np.array([1]*4+[0]*8)
    p = np.array([1]*3+[0]+[1]*4+[0]*4)
    r = metrics(y,p)
    assert (r['BA'],r['accuracy'],r['fp']) == (.625,7/12,4)
    assert metrics(y,np.zeros(12,int))['BA'] == .5
    twice = metrics(np.tile(y[::-1],2),np.tile(p[::-1],2))
    for k, v in r.items():
        assert twice[k] == (2*v if k in ('tn','tp','fp','fn') else v)
    with pytest.raises(ValueError):
        metrics(y[:4],p[:4])
    a = [[i,i%4,int(v),1] for i,v in enumerate(y)]
    b = [[i]+[int(v)]*6 for i,v in enumerate(p)]
    data = join(a,b[::-1])
    out = distribution(data)
    assert out['lower'] == out['upper'] == out['D'] == out['omitted'] == 0
    for bad in [b[:-1],b+[b[0]],b[1:]+[b[-1]]]:
        with pytest.raises(ValueError):
            join(a,bad)
