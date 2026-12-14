"""V07–V09. Chrome or Playwright Chromium, real file selection and downloads."""
import json
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, Error
from prepare import check, dump, normalize

HEADER = 'record_id,affiliation,ror_id\n'
ID = 'https://ror.org/052g8jq94'


def verify(path, rows, predictions, out, extensive=False):
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(channel='chrome')
        except Error:
            browser = pw.chromium.launch()
        ctx = browser.new_context(locale='en-US', viewport={'width': 1280, 'height': 940})
        page = ctx.new_page()
        requests, errors = [], []
        page.on('request', lambda r: requests.append(r.url) if not r.url.startswith(('file:', 'blob:')) else None)
        page.on('pageerror', lambda e: errors.append(str(e)))
        ctx.set_offline(True)
        page.goto(path.resolve().as_uri())
        check(not errors, errors)
        page.click('#demo')
        check(page.locator('article').count() == 2 and 'Ghent' in page.inner_text('article:last-child'), 'Demo')
        if extensive:
            page.screenshot(path=out/'preview.png', full_page=True)
        page.click('#lang')
        check('Гента' in page.content() or 'Ответ экспертов' in page.inner_text('#list'), 'Russian')
        page.set_viewport_size(dict(width=375,height=800))
        check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Mobile layout')
        page.set_viewport_size(dict(width=1280,height=940))
        ctx.set_offline(False)
        page.reload()
        page.click('#demo')
        check(not errors, errors)
        actual = page.evaluate('(rs)=>rs.map(([i,x,k])=>predict(x,names[k]))', rows)
        check(len(actual) == len(predictions) == len(rows), 'Length')
        diffs = []
        for (i, _, _), p, v in zip(rows, predictions, actual):
            check(i == p[0] and v['level'] == ['ancestor','exact'][p[5]], f'Level {i}')
            diffs.append(abs(v['score']-p[7]))
        check(max(diffs) <= 1e-6, 'Numeric discrepancy')
        report = dict(browser=browser.version, records=len(rows), max_difference=max(diffs),
                      bytes=path.stat().st_size)
        if extensive:
            texts = ['Straße e\u0301 Й 𝟜 _', 'ß 外語 𝛂 ', 'µİ,Department', 'a', 'ﬂ İ', 'A\u00a0B']
            check(page.evaluate('xs=>xs.map(norm)', texts) == list(map(normalize, texts)), 'Normalization')
            def export(ext):
                with page.expect_download() as save:
                    page.click('#'+ext)
                return save.value.path().read_bytes()

            check(b'2,' in export('csv'), 'Demo CSV record 2')
            page.click('#load')
            with page.expect_file_chooser() as choice:
                page.click('#yes')
            example = HEADER+f'=1,"<b>hi</b>,\n""lab""",{ID}\r\n2,test,bad\n3,x,{ID} {ID}\n4,__,{ID}'
            choice.value.set_files(dict(name='sample.csv', mimeType='text/csv', buffer=example.encode('utf-8-sig')))
            page.wait_for_function('rows.length===4')
            restored = json.loads(export('json'))['rows']
            check(restored[0]['affiliation'] == '<b>hi</b>,\n"lab"' and
                  [r['review_reasons'][0] for r in restored[1:]] == ['unknown_id','multiple','empty']
                  and restored[0]['level'] and not page.locator('article b').count(), 'Hostile text')
            check(b'=1' not in export('csv'), 'Unsafe CSV')
            page.select_option('#filter', '2')
            check(page.locator('article').count() == 3, 'Filter')
            page.click('#clear')
            check(page.evaluate("!rows.length && !$('list').textContent && !$('file').value"), 'Clear')
            for bad in ['', HEADER, 'bad\n', HEADER+'a,b,c\na,x,y', HEADER+'a,"x,b',
                        HEADER+'a,b,c,d', HEADER+'a,'+'x'*4097+',b', HEADER+',x,b']:
                check(page.evaluate('s=>{try{parse(s);return false}catch{return true}}', bad), 'Bad CSV')
            check(page.evaluate('async()=>{await readFile(new File([new Uint8Array([255])],"a"));return !rows.length&&!$("notice").hidden}'), 'Bad UTF8')
            for count, size, expected in [(10, 0, 10), (10000, 5242880, 10000),
                                          (10001, 0, 0), (10000, 5242881, 0)]:
                start = time.perf_counter()
                n = page.evaluate("""async ([h,id,n,size])=>{
                    let s=h;
                    for(let i=0;i<n;i++)s+=i+',Department of physics,'+id+'\\n';
                    let left=size-s.length;
                    if(left>0)s=s.replace(/Department/g, d=>{
                      const k=Math.min(left,4096-'Department of physics'.length);
                      left-=k;return d+' '.repeat(k);
                    });
                    const file=new File([s],'limit.csv');
                    if(size&&file.size!==size)throw Error('Size');
                    await readFile(file);return rows.length;
                }""", [HEADER, ID, count, size])
                check(n == expected, f'Got {n}, expected {expected}')
                report[f'rows_{count}_bytes_{size}'] = time.perf_counter()-start
        check(not requests and not errors, (requests,errors))
        report['external_requests'] = len(requests)
        browser.close()
        return report
