import os, sqlite3, tempfile, shutil, unittest
from datetime import datetime,timezone
from pathlib import Path
from playwright.sync_api import sync_playwright
import collect as c
NOW=datetime(2026,12,22,9,tzinfo=timezone.utc)

def setup(page):
    page.set_content("""<style>article{display:block;width:430px;min-height:170px;border:1px solid blue}</style>
    <div class="formations-container"></div>
    <main></main><button class="p-paginator-page-selected">1</button>
    <button aria-label="Next Page">Далее</button>
    <script>
    document.querySelector('div').innerHTML=['Бинанс Фьючерсы','Все периоды','Все таймфреймы','Все типы']
     .map(x=>'<button class="app-button-xs">'+x+'</button>').join('');
    const sel=document.querySelector('.p-paginator-page-selected');
    let end=false;
    function card(i){
      const body=['TESTUSDT','БИНАНС ФЬЮЧЕРСЫ','СКАЛЬПИНГ','Закол/отскок уровня',i===12?'1h':'5m',
      i===14?'10.10.2026, 10:00':i===13?'?':'21.12.2026, 13:'+String(i).padStart(2,'0'),
      'Тест уровня '+i+'$',end?'Не отработала':'Ждёт оценки'];
      const parts=['coin-symbol','exchange','period','tag--type','tag--tf','date','text','tag--outcome'];
      return '<article class="formation-card"><img class="formation-card-image" src="data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 width=%22120%22 height=%2220%22%3E%3Crect width=%22120%22 height=%2220%22 fill=%22blue%22/%3E%3C/svg%3E">'
        +body.map((x,j)=>'<div class="formation-card-'+parts[j]+'">'+x+'</div>').join('')+'</article>'
    }
    function show(n){
      sel.textContent=n;
      document.querySelector('main').innerHTML=([[12,11,10,9,8,7],[7,6,5,4,3,2,1,13],[14],[0]][n-1]).map(card).join('')
    }
    show(1);document.querySelector('[aria-label]').onclick=()=>setTimeout(()=>show(+sel.innerText+1),380)
    </script>""")
class Test(unittest.TestCase):
    def test_dates(self):
        self.assertEqual(c.utcdate('21.12.2026, 13:57'),'2026-12-21T11:57:00+00:00')
        self.assertEqual(c.utcdate('21.07.2026, 13:57'),'2026-07-21T10:57:00+00:00')
        self.assertEqual(c.utcdate('25.10.2026, 03:15'),'')
        self.assertEqual(c.utcdate(''),'')
    def test_closed_candles(self):
        import io,json,pilot
        stamp='2026-12-22T09:03:00+00:00'
        zero=int(NOW.timestamp()*1000)
        def mock(url,timeout):
            self.assertIn('endTime='+str(zero-1),url)
            return io.BytesIO(json.dumps([[zero+i,12,14,11,13,10,zero+i+299999] for i in [-300000,0]]).encode())
        rows=pilot.candles('BTCUSDT','5m',stamp,mock)
        self.assertEqual(len(rows),1)
        self.assertIn('svg',pilot.render(rows,'test'))
    def test_pages(self):
        with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
            exe=os.environ.get('TEST_BROWSER') or shutil.which('chromium')
            b=pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch(channel='chrome')
            p=b.new_page();setup(p)
            for i in range(2):
                if i:p.evaluate('()=>{end=true;show(1)}')
                result=c.collect(p,Path(tmp),NOW,max_pages=4,pause=20,timeout=4)
                for k,v in dict(unique=13,without_time=1,no_screenshot=0,pages=3,pilot=10,duplicates=1,older=1).items():
                    self.assertEqual(result[k],v,k)
                self.assertEqual(len(list(Path(tmp,'cards').glob('*.png'))),13)
            db=sqlite3.connect(Path(tmp,'digash.sqlite'))
            self.assertEqual(db.execute('select count(*) from cards').fetchone()[0],13)
            self.assertEqual(db.execute('select count(distinct outcome) from visits').fetchone()[0],2)
            self.assertNotIn('отработала',Path(tmp,'pilot.csv').read_text(encoding='utf8'))
            db.close()
            p.evaluate("()=>document.querySelector('.app-button-xs').textContent='Все биржи'")
            self.assertEqual(c.collect(p,Path(tmp),NOW)['pages'],0)
            b.close()
if __name__=='__main__':unittest.main()
