"""Exercise all A1 steps and all interval changes offline. Input is a built release."""
from pathlib import Path
import os, sys
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1360,'height':800})
    page.set_default_timeout(5000)
    errors=[];traffic=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.on('request',lambda r: traffic.append(r.url) if r.url.startswith('http') else None)
    page.context.set_offline(True)
    page.goto(Path(sys.argv[1]).resolve().as_uri())
    page.click('#zone')
    before=page.evaluate('JSON.stringify(localStorage)')
    page.click('#aShow')
    assert 'ETH' in page.inner_text('#aPair') and page.inner_text('#aHeadline')=='Есть реакция'
    assert '17:30' in page.inner_text('#aClock')
    page.click('#aStart')
    for i,at in enumerate(['12:00','13:00','14:00','17:30']):
        if i: page.click('#aStep')
        assert at in page.inner_text('#aClock')
        assert ('M15' in page.inner_text('#aLegend'))==(i>=2)
    page.click('#aInfo');page.wait_for_selector('#aGuide[open]')
    page.keyboard.press('Escape')
    page.click('#aPrev');page.click('#aNext')
    assert page.inner_text('#aHeadline')=='Есть реакция'
    page.select_option('#aFilter','all')
    assert page.locator('#aCases option').count()==582
    checks=page.evaluate(r"""() => {
        const $=id=>document.getElementById(id);
        let checks=0;
        for(let i=0;i<582;i++){
          $('aCases').selectedIndex=i;
          $('aCases').dispatchEvent(new Event('change'));
          for(let j=0;j<$('aSteps').children.length;j++){
            $('aSteps').children[j].click();
            const [day,month,h,m]=$('aSteps').querySelector('[aria-current=true] small').textContent.match(/\d+/g).map(Number);
            let end=Date.UTC(2025,month-1,day,h,m);
            for(const btn of $('aTf').children){
              btn.click();
              const interval=btn.dataset.min*60000;
              const when=Workspace.stamp(Math.floor(end/interval)*interval);
              const expected=when.slice(8,10)+'.'+when.slice(5,7)+when.slice(10);
              if(!$('aClock').textContent.includes(expected))throw Error('Wrong end '+expected);
              checks++;
            }
          }
        }
        return checks;
    }""")
    print('A1 history through each selected step OK',checks)
    page.select_option('#aFilter','reaction')
    assert page.locator('#aCases option').count()==13
    for coin,n in zip(['BTC','ETH','SOL','XRP','DOGE','LINK'],[1,1,2,3,1,5]):
        page.select_option('#aCoin',coin)
        assert page.locator('#aCases option').count()==n
        assert page.inner_text('#aPair').startswith(coin)
    page.select_option('#aCoin','')
    page.screenshot(path='/tmp/six-feedback.png')
    for w in (1024,768,750,390,360,320):
        page.set_viewport_size({'width':w,'height':740})
        page.wait_for_timeout(70)
        assert page.evaluate('document.body.scrollWidth<=innerWidth && aGrid.scrollWidth<=innerWidth'),w
        assert page.locator('#aPlot canvas').first.bounding_box()['width']>135
    page.click('#aBack')
    assert page.is_hidden('#aLab') and page.inner_text('#zone')=='UTC'
    assert page.evaluate('JSON.stringify(localStorage)')==before
    page.click('#aShow')
    assert page.locator('#aFilter option').count()==6
    page.keyboard.press('Escape')
    assert page.is_hidden('#aLab')
    assert not traffic and not errors,(traffic,errors[:3])
    browser.close()
    print('Mobile widths, navigation, time zone, no requests and no storage change OK')
