"""Pair archived support sets, keeping all trials including empty sets."""
from collections import defaultdict,Counter
import csv,sys
from pathlib import Path
def recount(archive,rows):
    sets=defaultdict(set);duplicate=set();styles=set()
    for r in rows:
        target=r['event']+'|'+r['device']
        style=r['style'];styles.add(style)
        if not int(r['unique']):duplicate.add(target)
        for mode in ['normalized','geometry']:
            pool=sets[style,mode,r['kind'],target]
            if r['candidate'] and (mode=='normalized' or float(r['slope'])<=1.5):
                assert float(r['normalized'])<=.15
                pool.add(r['candidate'])
    result=[]
    for style in sorted(styles):
      for mode in ['normalized','geometry']:
        labels=sorted(t for st,m,k,t in sets if st==style and mode==m and k=='C')
        rendered=style in ('plain','clutter')
        for condition in ('intact','swap'):
            for subset in (['all','unique'] if rendered else ['all']):
                for rule in ['single','anchor','disjoint']:
                    n=Counter()
                    for t in labels:
                        if condition=='intact':sources=[t]
                        elif rendered:sources=[d for d in labels if abs(int(t.split('|')[0])-int(d.split('|')[0]))==1]
                        else:sources=[d for d in labels if t!=d and t.split('|')[0]==d.split('|')[0]]
                        for d in sources:
                            if subset=='unique' and (t in duplicate or d in duplicate):continue
                            I=sets[style,mode,'C',d]; V=sets[style,mode,'L',t]
                            agree=(len(I)==1 and I==V)
                            allowed=(rule=='disjoint' or (len(I)==1 and (rule=='anchor' or len(V)==1)))
                            conflict=bool(allowed and I and V and I.isdisjoint(V))
                            n['n']+=1
                            n['agreement']+=int(agree)
                            n['conflict']+=int(conflict)
                            n['neither_unique']+=int(conflict and min(len(I),len(V))>1)
                            n['inconclusive']+=int(not agree and not conflict)
                            n['wrong_agree']+=int(agree and (t!=d or t not in I))
                            n['unsupported_conflict']+=int(conflict and (t not in V or d not in I))
                    result.append(dict(archive=archive,style=style,subset=subset,mode=mode,test=condition,rule=rule,**n))
    return result
if __name__=='__main__':
    out=[]
    for name in sys.argv[1:]:
        with open(name) as f:out+=recount(Path(name).stem.split('_')[0],csv.DictReader(f))
    with open('exclude.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
