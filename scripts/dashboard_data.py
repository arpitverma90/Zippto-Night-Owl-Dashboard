"""Create an aggregate extract with exact buyer counts for every filter combination."""
from itertools import product
from pathlib import Path
import json

def export(db):
    # A city is fixed within a store, band is fixed within an hour. Do not add repeat rates.
    data={}
    for kind in ['summary','store','hour']:
        cache={}
        for city,band,wk,arm in product([False,True],repeat=4):
            if kind=='store' and not city or kind=='hour' and not band: continue
            keys=[k for k,keep in zip(['city','band','wk','arm'],[city,band,wk,arm]) if keep]
            if kind=='store': keys.append('store_id')
            if kind=='hour': keys.append('hr')
            prefix=','.join(keys)+',' if keys else ''
            q=f"""
              WITH buyer AS (
                SELECT {prefix} customer_id,sum(units) AS n,sum(gmv) AS g,
                 sum(cm) AS m,sum(on_time) AS t,sum(refund) AS r,sum(store_cost) AS s,
                 sum(revenue) AS v,sum(rider) AS h,sum(packaging) AS p,
                 sum(discount) AS disc,sum(delivery_fee) AS fee
                FROM ledger GROUP BY ALL
              )
              SELECT {prefix} sum(n),sum(g),sum(m),sum(t),count(customer_id),
                count(*) FILTER (WHERE n>=2),sum(r),sum(s),sum(v),sum(h),sum(p),sum(disc),sum(fee)
              FROM buyer GROUP BY ALL"""
            for row in db.execute(q).fetchall():
                dims=dict(zip(keys,row))
                label='|'.join(str(dims.get(k,'*')) for k in ['city','band','wk','arm'])
                values=[round(float(v or 0),6) if i in (2,7,8) else round(float(v or 0),2) for i,v in enumerate(row[len(keys):])]
                values=[int(x) if x.is_integer() else x for x in values]
                if kind=='summary': cache[label]=values
                else: cache.setdefault(label,{})[str(row[len(keys)-1])]=values
        data[kind]=cache
    data['columns']='orders gmv cm on_time buyers repeat refund store revenue rider pack discount fee'.split()
    assert len(data['summary'])==405
    for k,v in data['summary'].items():
        assert v[0]>0 and 0<=v[5]<=v[4]<=v[0]
        assert abs(v[8]-v[9]-v[10]-v[7]-v[2])<.001
        for i,levels in enumerate([['Bengaluru','Gurugram','Hyderabad','Mumbai'],['Night','Day'],list(map(str,range(1,9))),['control','free_delivery']]):
            arr=k.split('|')
            if arr[i]=='*':
                parts=[]
                for name in levels:
                    arr[i]=name
                    parts.append(data['summary']['|'.join(arr)])
                for col in (0,1,2,3,6,7,8,9,10,11,12):
                    assert abs(sum(r[col] for r in parts)-v[col])<.001
    Path('dashboard/metrics.json').write_text(json.dumps(data,separators=(',',':'),sort_keys=True))
