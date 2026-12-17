"""Test the final 120 records against a 420-record archive."""
import panel_fit as m,support as s,sys,multiprocessing as mp
from pathlib import Path
import numpy as np
if __name__=='__main__':
    raw=np.load(sys.argv[1], allow_pickle=False)
    m.verify_rms(raw, 1110)
    tasks=[];m.bank={};m.DUP=set();seen=set()
    for i,v in enumerate(raw):
        key=m.hashlib.sha256(v.tobytes()).digest()
        if key in seen:m.DUP.add(str(i))
        seen.add(key)
        if i<690:continue
        for j,k in enumerate(['C','L']):
            m.bank[str(i),k,'RTE']=v[j]
            if i>=990:tasks.extend((str(i),k,style) for style in ('plain','clutter'))
    with mp.get_context('fork').Pool(int(sys.argv[3]) if len(sys.argv)>3 else 32) as p:
        rows=[]
        for i,res in enumerate(p.imap_unordered(s.job,tasks)):
            rows.extend(res)
            if (i+1)%40==0:print(i+1,flush=True)
    m.save(sys.argv[2],sorted(rows,key=str))
