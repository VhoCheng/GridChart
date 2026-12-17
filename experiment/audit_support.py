"""Recount geometric support sets from fixed per-candidate scores."""
import collections as co
import csv,sys,math
from pathlib import Path
from tally import save
def recount(rows):
    obs=co.defaultdict(dict)
    for r in rows:
        target=r['event']+'|'+r['device']
        candidates=obs[r['style'],r['kind'],target]
        if r['candidate']:
            assert r['candidate'] not in candidates
            candidates[r['candidate']]=[float(r[t]) for t in ('normalized','flat','slope')]
    summary=[];pairs=[];links=[]
    for style in sorted({k[0] for k in obs}):
        for i,name in enumerate(['normalized','flat','slope']):
            for cap in ([.15] if i==0 else [.5,1.,1.5,2.]):
                results={}
                for kind in ('C','L'):
                    c=co.Counter()
                    for (sty,k,t),d in obs.items():
                        if (sty,k)!=(style,kind):continue
                        s={key for key,v in d.items() if v[i]<=cap}
                        results[k,t]=s
                        c['n']+=1;c['covered']+=int(t in s)
                        c['empty']+=int(not s);c['ambiguous']+=int(len(s)>1)
                        c['correct']+=int(s=={t});c['wrong']+=int(len(s)==1 and t not in s)
                        c['deleted']+=int(len(s-{t})==1)
                        c['event_out']+=int(sum(v.split('|')[0]!=t.split('|')[0] for v in s)==1)
                    summary.append(dict(style=style,kind=kind,method=name,cap=cap,**c))
                labels=sorted(t for k,t in results if k=='C')
                for cond in ('intact','swap'):
                    for rule in ['single','set']:
                        c=co.Counter()
                        for t in labels:
                            if cond=='intact':donors=[t]
                            elif style in ('original','small','jpeg90'):donors=[d for d in labels if t!=d and d.split('|')[0]==t.split('|')[0]]
                            else:donors=[d for d in labels if abs(int(d.split('|')[0])-int(t.split('|')[0]))==1]
                            for d in donors:
                                I=results['C',d];V=results['L',t]
                                outcome='abstain'
                                if len(I)==1 and V and (len(V)==1 or rule=='set'):
                                    if I==V:outcome='agree'
                                    elif not (I&V):outcome='conflict'
                                c['n']+=1
                                for e in ('agree','conflict','abstain'):c[e]+=int(e==outcome)
                                c['wrong_agree']+=int(outcome=='agree' and (cond=='swap' or I!={t}))
                                c['wrong_conflict']+=int(outcome=='conflict' and cond=='intact')
                                c['unsupported']+=int(outcome=='conflict' and (d not in I or t not in V))
                                if name=='slope' and cap==1.5 and rule=='set':
                                    links.append(dict(style=style,test=cond,target=t,donor=d,current=';'.join(sorted(I)),voltage=';'.join(sorted(V)),outcome=outcome))
                        pairs.append(dict(style=style,method=name,cap=cap,rule=rule,test=cond,**c))
    return summary,pairs,links
if __name__=='__main__':
    for path in sys.argv[1:]:
        with open(path) as f:
            summary,pairs,links=recount(list(csv.DictReader(f)))
        for key,t in zip(['counts','pairs','links'],[summary,pairs,links]):save(Path(path).stem+'_'+key+'.csv',t)
