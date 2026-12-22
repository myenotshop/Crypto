"""Run from the tradingview directory with the built HTML and the Binance archive directory."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent


def main(page_path, data):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM') or None, headless=True,
                                     args=['--no-sandbox'])
        page = browser.new_page(viewport={'width': 1440, 'height': 900})
        page.context.set_offline(True)
        page.set_default_timeout(4000)
        errors, external = [], []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('request', lambda r: external.append(r.url) if r.url.startswith('http') else None)
        page.goto(page_path.as_uri())
        assert page.evaluate('LightweightCharts.version()') == '5.4.0'
        assert page.inner_text('#zone')=='Киев'
        page.click('#zone')
        page.click('#journal')
        page.locator('.event').first.click()
        # Locate the purple circle in the rendered price canvas, independent of its layer number.
        def marker():
            page.mouse.move(0, 0)
            page.wait_for_timeout(150)
            return page.evaluate("""() => {
                for(const c of document.querySelectorAll('#chart canvas')){
                    if(!c.width || !c.height)continue;
                    const px=c.getContext('2d').getImageData(0,0,c.width,c.height).data;
                    for(let i=0;i<px.length;i+=4){
                        if(px[i]===181 && px[i+1]===153 && px[i+2]===255 && px[i+3]===255)
                            return ((i/4)%c.width)/devicePixelRatio;
                    }
                }
                return null;
            }""")
        pos = marker()
        assert pos is not None
        page.click('#nextBar')
        after = marker()
        assert after is not None and 6 <= pos - after <= 9, (pos, after)
        page.click('[data-tf="1h"]')
        assert marker() is None
        page.click('[data-tf="5m"]')
        page.click('#coins')
        page.click('[data-symbol="BTCUSDT"]')
        assert '13:10' in page.inner_text('#asof') and marker() is None
        page.click('[data-symbol="DOGEUSDT"]')
        assert marker() is not None
        page.click('#exitReplay')
        assert marker() is None
        page.click('#journal')
        # One minute beyond the signal, each quote must stop at that exact minute.
        page.locator('.event').first.click()
        page.click('[data-tf="1m"]')
        page.click('#coins')
        for minute in range(6,10):
            page.click('#nextBar')
            assert page.evaluate("""minute => Object.entries(historyData).every(([symbol,data])=>{
                const end=Date.UTC(2025,4,31,13,minute);
                const bars=data['1m'].filter(x=>x[0]<end).slice(-1440);
                const shown=document.querySelector('[data-symbol="'+symbol+'"] span').textContent;
                return +shown.replaceAll(' ','')===bars.at(-1)[4];
            })""",minute)
        page.click('#exitReplay')
        page.click('#journal')
        # Visit every example, including equal timestamps, and compare every pair
        # on the same clock. Cache the initial list only as the expected result.
        checks = page.evaluate("""async () => {
            const el = s => document.querySelector(s);
            const times = () => [...document.querySelectorAll('.event time')].map(x=>x.textContent);
            const all=times(), pairs=Object.keys(historyData);
            const click=async s=>{el(s).click();await Promise.resolve();};
            let checks=0;
            for(let i=0;i<all.length;i++){
                const at=all[i], [h,m]=at.split(':').map(Number);
                document.querySelectorAll('.event')[i].click();
                await Promise.resolve();
                const expected=all.filter(t=>t<=at);
                if(JSON.stringify(times())!==JSON.stringify(expected)||
                    +el('#events').textContent!==expected.length)throw Error('future events '+at);
                await click('#coins');
                for(const pair of pairs){
                    await click('[data-symbol="'+pair+'"]');
                    for(const [tf,minutes] of [['1m',1],['5m',5],['15m',15],['1h',60],['4h',240]]){
                        await click('[data-tf="'+tf+'"]');
                        const end=Date.UTC(2025,4,31)+Math.floor((60*h+m)/minutes)*minutes*60000;
                        const label=new Date(end).toISOString().slice(0,16).replace('T',' ');
                        if(!el('#asof').textContent.includes(label)||el('#replay').hidden||
                           !el('#pair').textContent.startsWith(pair.slice(0,-4)))throw Error(pair+' '+tf+' '+at);
                        checks++;
                    }
                }
                await click('#exitReplay');
                await click('#journal');
                if(times().length!==all.length)throw Error('restore list');
            }
            return checks;
        }""")
        assert checks == 20*6*5
        print('Replay timestamps OK:', checks, flush=True)
        page.click('#tvNotice button')
        assert 'Apache License' in page.inner_text('#tvInfo')
        page.click('#tvInfo button')
        for width in [1440, 390]:
            page.set_viewport_size(dict(width=width, height=850))
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert not external and not errors, (external, errors)
        browser.close()
    print('Offline renderer, event marker on replay, attribution and page width OK', flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        # Lightweight Charts uses layered canvases. Preserve the original test assertions.
        test = (ROOT/'test_workspace.py').read_text('utf8')
        for old, new in [("p.locator('canvas')", "p.locator('#chart')"),
                         ('p.mouse.move(700,300)', 'p.mouse.move(700,300,steps=12)')]:
            assert test.count(old) == 1
            test = test.replace(old, new)
        view = Path(tmp)/'test_view.py'
        view.write_text(test, encoding='utf8')
        subprocess.run([sys.executable, view, page_path, data], check=True, cwd=tmp)
        subprocess.run([sys.executable, ROOT/'test_activity.py', page_path], check=True, cwd=tmp)


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
