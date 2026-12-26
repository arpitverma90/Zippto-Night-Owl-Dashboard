"""Run with streamlit run streamlit_app.py, or mount in Stlite with dashboard/metrics.json."""
import json
from pathlib import Path
import streamlit as st

st.set_page_config(page_title="Night Owl | Zippto",layout='wide',initial_sidebar_state='collapsed')
@st.cache_data
def read():
    return json.loads(Path("dashboard/metrics.json").read_text())
D=read()
cities=['Bengaluru','Mumbai','Gurugram','Hyderabad']
weeks=['28 Sep','05 Oct','12 Oct','19 Oct','26 Oct','02 Nov','09 Nov','16 Nov']
labels={'*':'All','control':'Control','free_delivery':'Free delivery'}
def key(*dims): return '|'.join(dims)
def metrics(v):
    n,g,m,t,b,r,refund,cost,revenue,rider,pack,discount,fee=v
    return [n,g,g/n,m/n,100*r/b,100*t/n]
def cash(x): return ('−' if x<0 else '')+f'₹{abs(x):,.2f}'
def show(v):
    n,g,a,m,r,t=metrics(v)
    return [f'{n:,}',cash(g),cash(a),cash(m),f'{r:.2f}%',f'{t:.2f}%']
headers=['Orders','Gross GMV','AOV','CM / order','Repeat','On time']
def tabulate(dim,rows):
    md='| '+' | '.join([dim]+headers)+' |\n|:---|'+'---:|'*6+'\n'
    for label,v in rows:
        md+='| '+' | '.join([label]+show(v))+' |\n'
    st.markdown(md)
st.markdown("""
<style>
.block-container{max-width:1360px}
[data-testid="stHeader"]{height:2.4rem;background:transparent}
[data-testid="stMetric"]{background:#111c2e;border:1px solid #29384b;padding:14px 20px;border-radius:12px}
[data-testid="stMetricValue"]{font-weight:650;letter-spacing:-.03em;color:#f0f6fc;font-size:clamp(21px,2.2vw,34px)}
[data-testid="stCaptionContainer"] p{font-size:14px;color:#9aacbf}
[data-testid="stTable"]{width:100%}
.stMarkdown table{width:100%;font-variant-numeric:tabular-nums}
.stMarkdown table th{background:#1c2b40;color:#e6edf3}
.stMarkdown table td{background:#111c2e}
.head{border-radius:14px;background:#102941;color:#fff;padding:24px 28px;margin:0 0 6px}
.head b{font-size:14px;letter-spacing:.1em;color:#8fe9cf}
.head strong{display:block;font-size:34px;letter-spacing:-1px;margin:3px 0}
.head span{color:#d1e3ef;font-size:15px}
</style>
<div class="head"><b>ZIPPTO　/　OPERATIONS</b><strong>Night Owl</strong><span>28 Sep – 22 Nov 2026　 ·　 Delivered orders　 ·　 Night starts at midnight and ends at 04:00 IST</span></div>
""",unsafe_allow_html=True)
a,b,c,d=st.columns(4)
city=a.selectbox('City',['*']+cities,format_func=lambda x:labels.get(x,x))
band=b.selectbox('Hour band',['Night','Day','*'],format_func=lambda x:labels.get(x,x))
week=c.selectbox('Week',['*']+list('12345678'),format_func=lambda x:'All weeks' if x=='*' else f'W{x} · {weeks[int(x)-1]}')
arm=d.selectbox('Experiment group',['*','control','free_delivery'],format_func=labels.get)
def get(city=city,band=band,week=week,arm=arm):
    return D['summary'][key(city,band,week,arm)]
v=get()
for i,col in enumerate(st.columns(3)): col.metric(headers[i],show(v)[i])
for i,col in enumerate(st.columns(3),3): col.metric(headers[i],show(v)[i])
st.caption(f'{v[5]:,} of {v[4]:,} buyers ordered twice or more in this selection. Total contribution {cash(v[2])}. Refunded GMV {100*v[6]/v[1]:.2f}%.')
group=st.radio('Breakdown',['Cities','Stores','Hours','Weeks','Economics'],horizontal=True)
if group=='Economics':
    rows=[('GMV',v[1]),('Discount',-v[11]),('Goods margin',.22*(v[1]-v[11])),('Delivery fees',v[12]),('Net revenue',v[8]),('Riders',-v[9]),('Packaging',-v[10]),('Store nights',-v[7]),('Contribution',v[2])]
    st.markdown('|Item|Total|Per order|\n|:---|---:|---:|\n'+'\n'.join(f'|{k}|{cash(z)}|{cash(z/v[0])}|' for k,z in rows))
else:
    if group=='Cities':
        rows=[(z,get(city=z)) for z in (cities if city=='*' else [city])]
    if group=='Stores':
        chosen=st.selectbox('Drill down to stores in',cities if city=='*' else [city])
        rows=sorted(D['store'][key(chosen,band,week,arm)].items())
    if group=='Hours':
        rows=sorted((f'{int(h):02d}:00',x) for z in (['Night','Day'] if band=='*' else [band]) for h,x in D['hour'][key(city,z,week,arm)].items())
    if group=='Weeks':
        rows=[(f'W{z} · {weeks[int(z)-1]}',get(week=z)) for z in (list('12345678') if week=='*' else [week])]
    metric=st.selectbox('Chart metric',headers,index=3)
    ix=headers.index(metric)
    maxv=max(1,max(abs(metrics(x)[ix]) for _,x in rows))
    mixed=any(metrics(x)[ix]<0 for _,x in rows) and any(metrics(x)[ix]>0 for _,x in rows)
    zero=50 if mixed else (100 if any(metrics(x)[ix]<0 for _,x in rows) else 0)
    for label,x in rows:
        z=metrics(x)[ix]
        w=abs(z)/maxv*(49 if mixed else 99)
        left=zero-w if z<0 else zero
        color='#ff8068' if z<0 else '#40c9a2'
        st.markdown(f'<div style="display:grid;padding:5px 0;grid-template-columns:95px 1fr minmax(100px,150px);align-items:center;gap:10px"><b>{label}</b><div style="position:relative;background:#263449;height:13px;border-radius:2px"><div style="position:absolute;left:{zero}%;height:100%;border-left:1px solid #8293a7"></div><div style="position:absolute;left:{left}%;width:{w}%;height:100%;background:{color}"></div></div><div style="text-align:right">{show(x)[ix]}</div></div>',unsafe_allow_html=True)
    tabulate(group,rows)
st.caption('Repeat measures buyers with at least two orders in each slice. Store costs are allocated before filtering. CM means contribution margin.')
st.caption('Contribution = 22% × (GMV − discount) + fees − riders − packaging − allocated store costs. Each store-night costs ₹2,300. On time means within the promise of 15 min at night or 10 min by day. Hours with no orders are omitted.')

st.markdown("[Full report](https://zippto-night-owl-8w.adorablehill512.chatgpt.site/Zippto_Report.pdf)　 ·　 [CFO memo](https://zippto-night-owl-8w.adorablehill512.chatgpt.site/Zippto_CFO_Memo.pdf)　 ·　 [12 answers with SQL](https://zippto-night-owl-8w.adorablehill512.chatgpt.site/answers.csv)")
