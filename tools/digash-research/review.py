"""Повторный расчёт по локальному research.sqlite (Python 3.9+, стандартная библиотека)."""
from pathlib import Path
import csv, sqlite3, argparse

def write(path, data):
    with path.open('x', encoding='utf-8-sig', newline='') as stream:
        out = csv.writer(stream,delimiter=';')
        out.writerow([c[0] for c in data.description])
        out.writerows(data)

def generate(dbfile,folder):
    db=sqlite3.connect(dbfile.resolve().as_uri()+'?mode=ro',uri=True)
    db.execute('PRAGMA query_only=1')
    if db.execute('pragma integrity_check').fetchone()[0]!='ok':
        raise ValueError('Нарушена целостность входной базы')
    n=db.execute('select count(*),count(distinct uid) from scored').fetchone()
    if not n[0] or n[0]!=n[1]:
        raise ValueError('Проверить уникальность UID и наличие данных')
    folder.mkdir(parents=True,exist_ok=False)
    write(folder/'outcomes_by_type.csv',db.execute("""
    SELECT kind,coalesce(tf,'all') as timeframe,count(*) as cards,count(digash_pct) AS rated,
    sum(CASE WHEN digash_pct>0 THEN 1 ELSE 0 END) AS positive,
    sum(CASE WHEN digash_pct<0 THEN 1 ELSE 0 END) AS negative,
    sum(CASE WHEN digash_pct=0 THEN 1 ELSE 0 END) AS zero_unclear,
    count(*)-count(digash_pct) AS missing,
    round(100*avg(success),2) AS platform_yes_pct
    FROM (select kind,tf,uid,digash_pct,success from scored union all
    select kind,NULL,uid,digash_pct,success from scored)
    GROUP BY kind,tf ORDER BY kind,tf"""))
    write(folder/'review_zero.csv',db.execute("""
    SELECT uid,symbol,signal_utc,tf,kind, 'unknown' as entry_state, 'unverified' as reason,
    picture FROM scored WHERE digash_pct=0 ORDER BY signal_utc,uid"""))
    write(folder/'wall_review.csv',db.execute("""
    SELECT uid,symbol,signal_utc,half,
    CASE WHEN gap_from_snapshot_pct>0 THEN 'above' WHEN gap_from_snapshot_pct<0
    THEN 'below' ELSE 'at' END AS wall_relative_to_price,
    round(distance_pct/nullif(natr_pct,0),3) as distance_in_natr,
    round(100*size_usd/nullif(volume24_usd_approx,0),5) as pct_of_daily_volume,
    CASE WHEN digash_pct>0 THEN 'positive' WHEN digash_pct<0 THEN 'negative'
    WHEN digash_pct=0 THEN 'zero_unverified' ELSE 'unrated' END AS original_group,
    picture FROM scored JOIN walls USING(uid) ORDER BY signal_utc,uid"""))
    write(folder/'wall_checks.csv',db.execute("""
    SELECT test,band,half,count(*) AS n,count(digash_pct) AS rated,
    sum(digash_pct>0) AS positive,sum(digash_pct<0) AS negative,sum(digash_pct=0) AS zero_unclear,
    count(distinct symbol) AS symbols FROM (
    SELECT 'natr' test, CASE WHEN natr_pct>=0.50 THEN 'at_least_0.50_pct' ELSE 'below_0.50_pct' END band,*
    FROM scored JOIN walls USING(uid) UNION ALL
    SELECT 'relative_gap', CASE WHEN distance_pct<=2*natr_pct THEN 'at_most_2' ELSE 'over_2' END,*
    FROM scored JOIN walls USING(uid) UNION ALL
    SELECT 'strength', strength,* FROM scored JOIN walls USING(uid))
    GROUP BY test,band,half ORDER BY test,band,half"""))
    write(folder/'trend_checks.csv',db.execute("""
    SELECT ink,half,tf,count(*) AS n,sum(success) AS positive,sum(digash_pct<0) AS negative,
    sum(digash_pct=0) AS zero_unclear,count(distinct symbol) AS symbols
    FROM scored JOIN line_geometry USING(uid) WHERE usable=1
    GROUP BY ink,half,tf ORDER BY ink,half,tf"""))
    db.close()
    print('Карточек',n[0],'· Результаты',folder)

if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('database',type=Path)
    arg.add_argument('output',type=Path,help='Новая папка. Существующие результаты не перезаписываются.')
    opt=arg.parse_args()
    generate(opt.database,opt.output)
