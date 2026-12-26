"""Two-sided user-level tests. No order-level independence assumption."""
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency, binomtest, norm
from pathlib import Path

def analyse(u, out=Path('results')):
    arm=(u.arm=='free_delivery').to_numpy()
    def test(label, numer, denom=None, scale=1.0):
        # Influence function for a ratio of means. Constant denominator gives a mean.
        y=np.asarray(numer,dtype=float)
        z=np.ones(len(y)) if denom is None else np.asarray(denom,dtype=float)
        def estimate(g):
            r=y[g].sum()/z[g].sum()
            v=((y[g]-r*z[g])/z[g].mean()).var(ddof=1)/g.sum()
            return scale*r, scale**2*v
        f,vf=estimate(arm)
        c,vc=estimate(~arm)
        diff=f-c
        se=np.sqrt(vf+vc)
        hw=norm.ppf(.975)*se
        ans=dict(metric=label,control=c,free=f,difference=diff,lo=diff-hw,hi=diff+hw,
                 p=2*norm.sf(abs(diff/se)) if se else np.nan)
        if f>0 and c>0:
            log_hw=norm.ppf(.975)*np.sqrt(vf/f**2+vc/c**2)
            ans.update(lift_pct=100*(f/c-1),lift_lo=100*(f/c*np.exp(-log_hw)-1),lift_hi=100*(f/c*np.exp(log_hw)-1))
        return ans
    bal=[]
    for col in ['tenure_days','pre_orders','pre_gmv']:
        t=test(col,u[col])
        t['smd']=t['difference']/np.sqrt((u[col][arm].var()+u[col][~arm].var())/2)
        bal.append(t)
    cross=pd.crosstab(u.city,u.arm)
    cross.to_csv(out/'city_balance.csv')
    bal += [dict(metric='City mix',p=chi2_contingency(cross).pvalue),
            dict(metric='Assignment split',control=(~arm).sum(),free=arm.sum(),p=binomtest(int(arm.sum()),len(u),.5).pvalue)]
    pd.DataFrame(bal).to_csv(out/'balance.csv',index=False)
    active=u.n>0
    early=(u.w1+u.w2)/2
    late=(u.w7+u.w8)/2
    weeks=[test(f'W{i}',u[f'w{i}']) for i in range(1,9)]
    pd.DataFrame(weeks).to_csv(out/'weeks.csv',index=False)
    results=[
        test('Night orders per assigned user',u.n),
        test('Night conversion (%)',active,scale=100),
        test('Orders per night buyer',u.n,active),
        test('Night AOV',u.ng,u.n),
        test('Night variable CM per order',u.vc,u.n),
        test('Night allocated CM per order',u.nc,u.n),
        test('Night variable CM per assigned user',u.vc),
        test('Night allocated CM per assigned user',u.nc),
        test('Repeat among night buyers (%)',u.n>=2,active,100),
        test('Two or more night orders per assigned user (%)',u.n>=2,scale=100),
        test('Two or more active weeks per assigned user (%)',u.weeks_active>=2,scale=100),
        test('Day orders per assigned user',u.d),
        test('Day CM per assigned user',u.dc),
        test('All hours orders per assigned user',u.d+u.n),
        test('All hours CM per user before fixed cost',u.vc+u.dc),
        test('Weekly mean W1-2',early),test('Weekly mean W7-8',late),
        test('Change from W1-2 to W7-8',late-early),
        test('Weekly mean W1-4',u[['w1','w2','w3','w4']].mean(axis=1)),
        test('Weekly mean W5-8',u[['w5','w6','w7','w8']].mean(axis=1)),
        test('Change second half minus first',u[['w5','w6','w7','w8']].mean(axis=1)-u[['w1','w2','w3','w4']].mean(axis=1))]
    pd.DataFrame(results).to_csv(out/'experiment.csv',index=False)
    # A sustained fee policy holds the network fixed. Do not charge new fixed costs on incremental orders.
    rows=[]
    for city in ['All',*sorted(u.city.unique())]:
        sub=u if city=='All' else u[u.city.eq(city)]
        for group,g in sub.groupby('arm'):
            k=len(sub)
            fixed=2300*56*(16 if city=='All' else 4)
            v=g.vc.mean()*k-fixed
            hw=norm.ppf(.975)*g.vc.sem()*k
            rows.append([city,group,len(g),g.n.sum(),(g.n>0).sum(),(g.n>=2).sum(),g.n.mean()*k,v,v-hw,v+hw])
    pd.DataFrame(rows,columns=['city','arm','assigned','orders','buyers','repeat_buyers','projected_orders','projected_cm','lo','hi']).to_csv(out/'policy_scenarios.csv',index=False)
    # OLS robustness check for the small baseline tenure imbalance. HC1 standard errors.
    cov=pd.concat([u[['tenure_days','pre_orders','pre_gmv']],pd.get_dummies(u.city,drop_first=True)],axis=1).astype(float)
    x=np.column_stack([np.ones(len(u)),arm,(cov-cov.mean())/cov.std()])
    xtxi=np.linalg.inv(x.T@x)
    sensitivity=[]
    for label,y in [('Night orders',u.n),('Night conversion (pp)',100*active),('Variable CM',u.vc),('All-hours pre-store CM',u.vc+u.dc)]:
        beta=xtxi@x.T@np.asarray(y)
        xe=x*(np.asarray(y)-x@beta)[:,None]
        v=xtxi@xe.T@xe@xtxi*len(x)/(len(x)-x.shape[1])
        se=np.sqrt(v[1,1])
        sensitivity.append([label,beta[1],beta[1]-1.96*se,beta[1]+1.96*se,2*norm.sf(abs(beta[1]/se))])
    pd.DataFrame(sensitivity,columns=['metric','adjusted_delta','lo','hi','p']).to_csv(out/'adjusted.csv',index=False)
