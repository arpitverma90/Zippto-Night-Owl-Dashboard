"""Independent Pandas replay from the raw CSVs. Does not query DuckDB."""
from pathlib import Path
import json
import pandas as pd
import numpy as np
from scipy.stats import ttest_ind
raw=pd.read_csv('data/orders.csv')
assert len(raw)==340249 and raw.order_id.duplicated().sum()==3702
assert (raw.source_system=='legacy_pos').sum()==102224
# Parse by source rather than by Z suffix and localise the naive app values separately.
leg=raw.source_system.eq('legacy_pos')
raw['ts']=pd.to_datetime(raw.created_at.where(~leg),format='%Y-%m-%d %H:%M:%S')
raw.loc[leg,'ts']=pd.to_datetime(raw.created_at[leg],utc=True).dt.tz_convert('Asia/Kolkata').dt.tz_localize(None)
assert raw.ts.notna().all()
raw['city']=raw.city.str.strip().str.title().replace({'Blr':'Bengaluru','Bangalore':'Bengaluru','Hyd':'Hyderabad','Bombay':'Mumbai','Gurgaon':'Gurugram'})
assert raw.city.eq(raw.store_id.map(pd.read_csv('data/stores.csv').set_index('store_id').city)).all()
assert raw.drop(columns=['created_at','source_system']).duplicated().sum()==3702
d=raw.drop_duplicates('order_id',keep='last')
x=d[(~d.is_test)&d.status.eq('DELIVERED')].copy()
assert len(x)==316981
x=x[x.ts.ge('2026-09-28')].copy()
ref=d[d.status.eq('REFUNDED') & ~d.is_test].set_index('order_id').gmv
x['rf']=-(x.order_id+'-R').map(ref).fillna(0)
x['net']=x.gmv-x.rf
x['night']=x.ts.dt.hour<4
x['on_time']=x.delivered_minutes.le(x.promised_minutes)
x['vc']=.22*(x.gmv-x.discount)+x.delivery_fee-7-x.ts.dt.hour.map(pd.read_csv('data/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order)
night=x[x.night]
assert (len(x),len(night),night.customer_id.nunique(),sum(night.customer_id.value_counts()>=2))==(173726,29343,8968,7687)
assert round(100*len(night)/len(x),4)==16.8904
assert list(x.groupby('city').net.sum().sort_values(ascending=False).round(2))==[32123771.74,29164027.49,17017372.66,16815852.52]
for is_night,g in x.groupby('night'):
    expected=(475.08,80.3122,-21.52,2.7188) if is_night else (575.30,66.584,97.17,1.8104)
    assert (round(g.gmv.mean(),2),round(100*g.on_time.mean(),4),round((g.vc.sum()-int(is_night)*16*56*2300)/len(g),2),round(100*g.rf.sum()/g.gmv.sum(),4))==expected
city=(night.groupby('city').vc.sum()-4*56*2300)/night.city.value_counts()
assert city.idxmin()=='Hyderabad' and round(city.min(),2)==-52.14
a=pd.read_csv('data/experiment_assignment.csv').set_index('customer_id')
a['n']=night.customer_id.value_counts().reindex(a.index,fill_value=0)
f=a.n[a.experiment_group=='free_delivery']
c=a.n[a.experiment_group=='control']
assert round(100*(f.mean()/c.mean()-1),4)==14.8550
assert np.isclose(ttest_ind(f,c,equal_var=False).pvalue,1.64e-10,atol=1e-11)
dash=json.loads(Path('dashboard/metrics.json').read_text())
assert abs(dash['summary']['*|Night|*|*'][2]-(night.vc.sum()-896*2300))<1e-5
print('Independent CSV checks passed for all 12 questions.')
