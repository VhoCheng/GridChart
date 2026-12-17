import csv
from collections import Counter,defaultdict
import numpy as np
from tally import save
def read(f):return list(csv.DictReader(open(f+'.csv')))
r=read('original_support_links')
L=defaultdict(list); gain=Counter()
for v in r:
    if v['test']!='swap':continue
    k=v['target'].split('|')[0]
    ok=v['outcome']=='conflict';extend=ok and ';' in v['voltage']
    L[k].append([1,ok and not extend,ok,extend])
    if extend:gain[(v['donor'].split('|')[1],v['voltage'].replace(k+'|',''))]+=1
m=np.array([np.sum(L[k],axis=0) for k in sorted(L)])
assert m.shape==(22,4) and m.sum(0).tolist()==[96,38,59,21]
print('Donor and candidates',gain)
print('Number of events with gain',sum(m[:,3]>0),'event means',np.mean(m[:,1:]/m[:,0:1],axis=0))
ix=np.random.default_rng(1630).integers(0,len(m),(20000,len(m)))
vals=m[ix].sum(axis=1)
print('Pooled paired gain CI',np.percentile(vals[:,3]/vals[:,0],[2.5,97.5]))
print('Range omitting one event',np.percentile((21-m[:,3])/(96-m[:,0]),[0,100]))
save('paired_events.csv',[dict(event=k,n=g[0],singleton=g[1],set_rule=g[2],gained=g[3]) for k,g in zip(sorted(L),m)])
out=[]
for a in [read('original_support_links'),read('perturb_support_links')]:
    for style in sorted({v['style'] for v in a}):
        cases={v['target']:v for v in a if v['style']==style and v['test']=='intact'}
        for test in ('none','missing_V','missing_other'):
            c=Counter()
            for t,v in sorted(cases.items()):
                S=sorted(k for k in cases if t.split('|')[0]==k.split('|')[0])
                if test=='missing_other' and len(S)==1:continue
                omit=(S[(S.index(t)+1)%len(S)] if test=='missing_other' else t if test=='missing_V' else '')
                I=set(filter(None,v['current'].split(';')))
                V=set(filter(None,v['voltage'].split(';')))-{omit}
                c['n']+=1
                c['wrong_voltage']+=int(len(V)==1 and t not in V)
                conflict=(len(I)==1 and V and not I.intersection(V))
                c['ungated']+=int(bool(conflict))
                c['roster_check']+=int(bool(conflict) and omit not in I)
                c['agreed']+=int(len(I)==1 and I==V)
                c['wrong_agreed']+=int(len(I)==1 and I==V and t not in I)
            out.append(dict(style=style,test=test,**c))
save('roster.csv',out)
