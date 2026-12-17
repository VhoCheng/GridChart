"""Score the fixed geometric diagnostic. To run, use the same arguments as panel_fit.py."""
import panel_fit as m
import numpy as np,sys,multiprocessing as mp,io,zipfile
from pathlib import Path
from PIL import Image

def error(x,y,local):
    # x has dimension [candidate,phase,column]. Rows of y are colors.
    ok=np.isfinite(y)
    Y=y[ok]
    v=x[:,ok]
    gradient=np.abs(np.gradient(x,axis=2))[:,ok]
    v=v-v.mean(1,keepdims=True)
    wt=np.ones_like(v)
    for rep in range(7):
        den=wt.sum(1,keepdims=True)
        avg=lambda t:(wt*t).sum(1,keepdims=True)/den
        xm=avg(v);ym=avg(Y)
        a=avg((v-xm)*(Y-ym))/np.maximum(avg((v-xm)**2),1e-18)
        r=abs(Y-ym-a*(v-xm))
        tol=1+local*abs(a)*gradient
        wt=1/(tol**2*np.maximum(1,r/tol))
    score=np.quantile(r/tol,.90,axis=1)
    return np.where(a[:,0]>0,score,np.inf)

def job(args, transform=None):
    """Score the same panels after an optional whole-image transformation."""
    key,k,style=args
    cand=[t for t in m.bank if t[1]==k]
    keys=[ev+'|'+instr for ev,_,instr in cand]
    B=[m.bank[c] for c in cand]
    if style == 'original' or transform is not None:
        event,devices=m.LABELS[key]
        with zipfile.ZipFile(m.archive) as z:
            im=Image.open(z.open(key+'/'+k+'.png')).convert('RGB')
        # The publisher layout is determined before resizing the entire image.
        count={800:1,2000:3,3000:2}[im.width]
        if transform is not None:
            im=transform(im, style)
        parts=np.array_split(np.asarray(im), count, axis=1)
    else:
        event=key;devices=['RTE'];B=np.stack(B)
        parts=[m.render(m.bank[event,k,'RTE'],style)]
    out=[]
    for j,im in enumerate(parts):
        y=m.decode(im);scores=[[],[],[]]
        if y is not None:
            w=y.shape[1]; mask=np.isfinite(y)
            z=np.stack([m.resample(v,w) for v in B]) if isinstance(B,list) else m.resample(B,w)
            sc=np.min([m.fit_score(z[:,p,:],np.nan_to_num(y)[None],mask[None],True,True) for p in m.PERMS],axis=0)
            ix=np.where(sc<=.15)[0]
            if len(ix):
                inp=np.concatenate([z[ix][:,p,:] for p in m.PERMS])
                flat,slope=[error(inp,y,k0).reshape(6,len(ix)).min(0) for k0 in (0,1)]
                scores=[(keys[i],sc[i],flat[a],slope[a]) for a,i in enumerate(ix)]
            else:scores=[]
        else:scores=[]
        if not scores:scores=[('',None,None,None)]
        for c,r,f,s in scores:
            out.append(dict(style=style,kind=k,event=event,device=devices[j],panels=len(parts),unique=int(event not in m.DUP),
                            candidate=c,normalized=r,flat=f,slope=s))
    return out
if __name__=='__main__':
    jobs=m.setup(Path(sys.argv[1]))
    with mp.get_context('fork').Pool(int(sys.argv[3]) if len(sys.argv)>3 else 32) as p:
        rows=[]
        for i,res in enumerate(p.imap_unordered(job,jobs)):
            rows.extend(res)
            if (i+1)%40==0:print(i+1,flush=True)
    m.save(sys.argv[2],sorted(rows,key=str))
