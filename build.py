"""Run from the repo root using Python 3.12. No raw data or user-level exports are published."""
import io, hashlib, urllib.request, zipfile, re, os
from pathlib import Path
import pandas as pd
import duckdb
from scripts.experiment import analyse
from scripts.dashboard_data import export

URL='https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip'
SHA='51695f151f550dbf3268389acac242c2fae7973002977125c353b34df342946e'
def get_data():
    names=['orders.csv','stores.csv','customers.csv','riders.csv','experiment_assignment.csv','cost_sheet.json','cost_rider_by_hour.csv','README.md','questions.md']
    dest=Path('data')
    if all((dest/n).is_file() for n in names): return
    archive=Path('original_dataset/zippto_night_owl_v1.1.zip')
    if not archive.exists(): archive=Path('source.zip')
    if archive.exists(): buf=archive.read_bytes()
    else:
        with urllib.request.urlopen(URL,timeout=120) as res: buf=res.read()
    if hashlib.sha256(buf).hexdigest()!=SHA: raise ValueError('Expected the original v1.1 archive')
    dest.mkdir(exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(buf)) as z:
        for n in names: (dest/n).write_bytes(z.read(n))

def main():
    os.chdir(Path(__file__).resolve().parent)
    get_data()
    out=Path('results')
    out.mkdir(exist_ok=True)
    Path('dashboard').mkdir(exist_ok=True)
    db=duckdb.connect('analysis.duckdb')
    db.execute('SET threads=4')
    sql=lambda f:Path('sql',f+'.sql').read_text(encoding='utf-8')
    db.execute(sql('01_model'))
    audit=db.execute(sql('05_audit')).df()
    audit.to_csv(out/'audit.csv',index=False)
    checks=dict(zip(audit.test.str[:2],audit.affected))
    for k in '03 10 17 20 21 22 23 28 29 30'.split(): assert checks[k]==0,k
    for k,v in {'01':340249,'09':3702,'18':316981,'19':173726,'24':896}.items(): assert checks[k]==v
    for table,key,total in [('stores','store_id',28),('customers','customer_id',42000),('assignments','customer_id',42000),('riders','rider_id',240),('rates','hour',24)]:
        assert db.execute(f'SELECT count(*),count(distinct {key}) FROM {table}').fetchone()==(total,total)
    assert db.execute("SELECT count(distinct order_id) FROM delivered").fetchone()[0]==checks['18']
    assert db.execute("SELECT sum(units),round(sum(store_cost),2),round(sum(cm),2) FROM ledger WHERE band='Night'").fetchone()==(29343,2060800,-631513.43)
    assert db.execute("SELECT count(*) FROM (SELECT store_id,dt,sum(store_cost) AS cost FROM ledger WHERE band='Night' GROUP BY 1,2 HAVING abs(sum(store_cost)-2300)>1e-6)").fetchone()[0]==0
    for file,query in {
        'cities':'SELECT original_city,city,count(*) AS raw_rows FROM normalized GROUP BY ALL ORDER BY city,original_city',
        'flow':"SELECT status,is_test,count(*) AS raw_rows,count(DISTINCT order_id) AS distinct_ids,count(*)-count(DISTINCT order_id) AS removed FROM raw_orders GROUP BY ALL ORDER BY 1,2",
        'economics':sql('03_economics'),
        'service':"SELECT band,promised_minutes,count(*) AS n,avg(delivered_minutes) AS mean_minutes,avg(on_time)*100 AS on_time_pct,avg((delivered_minutes<=10)::int)*100 AS within_10_pct FROM post GROUP BY ALL ORDER BY 1",
        'stores':"SELECT city,store_id,count(*) AS service_nights,min(n) AS smallest,max(n) AS largest,sum(n) AS orders,sum(fixed_cost) AS fixed_cost FROM store_nights GROUP BY ALL ORDER BY 1,2",
        'refunds':"SELECT launched,count(*) FILTER (WHERE refund>0) AS refunded,count(*) FILTER (WHERE refund=gmv) AS full_refunds,sum(refund) AS value FROM delivered GROUP BY 1 ORDER BY 1",
    }.items():
        db.execute(query).df().to_csv(out/(file+'.csv'),index=False,float_format='%.6f')
    answer=[]
    for q,name,s in re.findall(r'-- Q(\d+) \| ([^\n]+)\n([^;]+;)',sql('02_answers')):
        rs=db.execute(s)
        header=[c[0] for c in rs.description]
        values=' | '.join(', '.join(f'{col}={v}' for col,v in zip(header,row)) for row in rs.fetchall())
        answer.append((q,name,values,s))
    assert len(answer)==12
    pd.DataFrame(answer,columns=['ID','Question','Answer','SQL']).to_csv(out/'answers.csv',index=False)
    u=db.execute(sql('04_users')).df()
    assert len(u)==u.customer_id.nunique()==42000 and u.n.sum()==29343
    analyse(u,out)
    export(db)
    # Provide a local order-level CSV for analysis outside DuckDB. Keep it out of Git.
    Path('cleaned').mkdir(exist_ok=True)
    db.execute("""COPY (
      SELECT d.*, COALESCE(l.store_cost,0) AS store_cost,
             d.variable_cm-COALESCE(l.store_cost,0) AS cm
      FROM delivered d LEFT JOIN ledger l ON d.order_id=l.order_id AND l.units=1
      ORDER BY d.ist,d.order_id
    ) TO 'cleaned/delivered_orders.csv' (HEADER, DELIMITER ',')""")
    db.close()
    from scripts.instant import render
    render()
    print('12 answers, audit, economics, experiment and dashboard rebuilt.')
if __name__=='__main__': main()
