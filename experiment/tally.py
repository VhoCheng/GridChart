"""Count correct and wrong confirmed record IDs and paired outcomes."""
from pathlib import Path
import csv,sys,math
from collections import Counter,defaultdict
def save(path,rows):
 with open(path,'w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def result(path):
 data=list(csv.DictReader(open(path)))
 stats=[];joint=[];trials=[]
 for style in sorted({r['style'] for r in data}):
    for meth in ['Linear','PerPhase','Filled','InSample','Shared']:
        sub=[r for r in data if r['method']==meth and r['style']==style]
        defs=lambda r:r['event']+'|'+r['device']
        for pop in (['all','multiple'] if style=='original' else ['all','unique']):
            keep=[r for r in sub if pop=='all' or (int(r['panels'])>1 if pop=='multiple' else int(r['unique']))]
            for k in ['C','L']:
                a=[v for v in keep if v['kind']==k]; assert a
                for r in a:
                    for ty in ['full','deleted','event_out']:
                        s=float(r[ty+'_best']);n=float(r[ty+'_second'])
                        assert (s<=(.5 if meth=='Linear' else .15) and n>0 and s<=.5*n)==bool(r[ty+'_answer'])
                calls=sum(bool(r['full_answer']) for r in a)
                hits=sum(r['full_answer']==defs(r) for r in a)
                stats.append(dict(style=style,population=pop,method=meth,kind=k,n=len(a),top=sum(r['full_top']==defs(r) for r in a),correct=hits,wrong=calls-hits,abstain=len(a)-calls,deleted=sum(bool(r['deleted_answer']) for r in a),event_out=sum(bool(r['event_out_answer']) for r in a)))
            I={defs(r):r['full_answer'] for r in keep if r['kind']=='C'}
            V={defs(r):r['full_answer'] for r in keep if r['kind']=='L'}
            assert set(I)==set(V) and len(I)==len(keep)//2
            for cond in ['intact','swap_current']:
                tally=Counter()
                for tgt in sorted(V):
                    if cond=='intact':sources=[tgt]
                    elif style=='original':sources=sorted(x for x in I if x!=tgt and x.split('|')[0]==tgt.split('|')[0])
                    else:sources=[x for x in I if abs(int(x.split('|')[0])-int(tgt.split('|')[0]))==1]
                    for src in sources:
                        a,b=I[src],V[tgt]
                        state=('agree' if a==b else 'conflict') if a and b else ('one' if a or b else 'none')
                        tally[state]+=1
                        tally['wrong']+=int(state=='agree' and (cond!='intact' or a!=tgt))
                        tally['wrong_conflict']+=int(state=='conflict' and (a!=src or b!=tgt))
                        if pop=='all' and meth=='Shared':
                            trials.append(dict(style=style,test=cond,target=tgt,source=src,current=a,voltage=b,outcome=state))
                joint.append(dict(style=style,population=pop,method=meth,test=cond,n=sum(tally[k] for k in ('agree','conflict','one','none')),**{k:tally[k] for k in ('agree','conflict','one','none','wrong','wrong_conflict')}))
 dest=Path(path).stem
 save(dest+'_summary.csv',stats)
 save(dest+'_pairs.csv',joint)
 save(dest+'_links.csv',trials)
if __name__=='__main__':
 for name in sys.argv[1:]:result(name)
