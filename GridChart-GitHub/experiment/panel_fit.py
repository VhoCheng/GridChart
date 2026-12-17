"""Visible-trace retrieval on complete original images and controlled transfer data.
Linux. Pass a publisher ZIP, or a NumPy array of shape [990,2,3,120].
Only public title transcriptions in labels.csv are used for grading.
"""
import os
for v in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[v]='1'
import csv,sys,itertools,math,multiprocessing as mp,io,hashlib,zipfile
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
P=Path(__file__).resolve().parent
sys.path.insert(0, str(P.parent))
from transfer_input import berkeley_digest, verify_rms

ARCHIVE_SHA = '57c256e80016515b05a41c0c4adc05f95421082e504dcf6be9409ed37766e737'
MEMBERS_SHA = '07a6e74ecb3cfc6462c11792363acbea89baa44bcb9ae6cc94b7613256248dba'


def verify_berkeley(path):
    """Accept the study ZIP or identical inputs from the pinned Git commit."""
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    if digest.hexdigest() != ARCHIVE_SHA and berkeley_digest(path) != MEMBERS_SHA:
        raise ValueError("The Berkeley inputs differ from the study")


PERMS=list(itertools.permutations(range(3)))
def runs(bits):
    edges=np.flatnonzero(np.diff(np.r_[False,bits,False]))
    return list(zip(edges[::2],edges[1::2]))

def inside_axes(panel):
    h,w=panel.shape[:2]
    dark=panel.max(2)<125
    rows=np.flatnonzero(dark.sum(1)>.40*w);cols=np.flatnonzero(dark.sum(0)>.40*h)
    if len(rows)>1 and len(cols)>1 and rows[-1]-rows[0]>.35*h and cols[-1]-cols[0]>.45*w:
        return panel[rows[0]+1:rows[-1],cols[0]+1:cols[-1]]
    return panel[int(.06*h):int(.91*h)]

def clean(panel):
    v=inside_axes(panel).astype(np.int16);h,w=v.shape[:2]
    ink=np.array([v[:,:,i]-v[:,:,[j for j in range(3) if j!=i]].max(2)>20 for i in range(3)])
    dark=v.max(2)<110
    for mask in ink:
        # A repeated, short horizontal dash train has no phase identity.
        for y in np.flatnonzero(mask.sum(1)>.13*w):
            spans=runs(mask[y]); short=[(a,b) for a,b in spans if 2<=b-a<=max(12,.035*w)]
            if len(short)>=10:
                steps=np.diff([x for x,_ in short]); med=np.median(steps)
                if (abs(steps-med)<=max(2,.22*med)).mean()>=.55:
                    for a,b in short:mask[y,a:b]=False
        ids,n=ndi.label(mask,structure=np.ones((3,3)))
        for idx,box in enumerate(ndi.find_objects(ids),1):
            if not box:continue
            ys,xs=box;l=xs.stop-xs.start
            if not (6<=l<=.11*w and ys.stop-ys.start<=max(4,.009*h)):continue
            nearby=dark[max(0,ys.start-6):min(h,ys.stop+7),xs.stop+1:min(w,xs.stop+int(.085*w))]
            if nearby.size and nearby.sum()>=10:
                sub=mask[box];sub[ids[box]==idx]=False
    return ink

def decode(arr):
    a=clean(arr)
    ids=np.flatnonzero(a.any((0,1)))
    if len(ids)<10:return
    part=max(np.split(ids,np.flatnonzero(np.diff(ids)>12)+1),key=lambda v:v[-1]-v[0])
    w=part[-1]-part[0]+1
    if w<.4*arr.shape[1]:return
    a=a[:,:,part[0]:part[-1]+1]
    y=np.full((3,w),np.nan)
    for j,c in enumerate(a):
        ok=np.flatnonzero(c.any(0))
        if len(ok)<max(10,.08*w):continue
        for i in ok:y[j,i]=-np.median(np.flatnonzero(c[:,i]))
    if (np.isfinite(y).sum(1)>0).sum()>=2:return y

def resample(a,n):
    t=np.linspace(0,a.shape[-1]-1,n)
    l=t.astype(int)
    return a[...,l]*(1.-(t-l))+a[...,np.minimum(l+1,a.shape[-1]-1)]*(t-l)

def fit_score(z,y,m,shared,cross):
    # z contains a bank of candidates and y the observations.
    # The subtractions improve numerical conditioning without using query labels.
    z=z-z[...,:1,:1]
    y=y-np.sum(y)/m.sum()
    y=y*m
    dim=(1,2) if shared else (2,)
    def stats(mask):
        x=mask*z
        t=y*mask
        return [mask.sum(dim,keepdims=True),x.sum(dim,keepdims=True),
                t.sum(dim,keepdims=True),(x*x).sum(dim,keepdims=True),
                (x*t).sum(dim,keepdims=True),(t*t).sum(dim,keepdims=True)]
    allstats=stats(m)
    err=np.zeros(len(z))
    folds=np.arange(y.shape[2])*4//y.shape[2]
    for i in (range(4) if cross else [0]):
        test=stats(m*(folds==i)) if cross else allstats
        tr=[u-v for u,v in zip(allstats,test)] if cross else allstats
        n,x,t,x2,xt,t2=tr
        var=x2-x*x/np.maximum(n,1)
        slope=(xt-x*t/np.maximum(n,1))/np.maximum(var,1e-15)
        offset=(t-slope*x)/np.maximum(n,1)
        k,x,t,x2,xt,t2=test
        loss=t2+slope**2*x2+offset**2*k-2*slope*xt-2*offset*t+2*slope*offset*x
        bad=((n<2)|(var<=1e-14)|(slope<=0))&(k>0)
        err+=np.where(bad,np.inf,np.maximum(loss,0)).sum((1,2))
    return np.sqrt(err/max(float(np.sum(y*y)),1e-15))

def scores(y,B):
    names=['Linear','PerPhase','InSample','Shared','Filled']
    if y is None:return {m:np.full(len(B),np.inf) for m in names}
    w=y.shape[1]; mask=np.isfinite(y); channel=np.any(mask,1); y0=np.nan_to_num(y)[None]
    m=mask[None]
    z=np.stack([resample(v,w) for v in B]) if isinstance(B,list) else resample(B,w)
    ids=np.arange(w)
    filled=np.array([np.interp(ids,ids[g],row[g]) if g.any() else np.zeros(w) for row,g in zip(y,mask)])
    def norm(a):
        x=resample(a,128)
        return (x-x.mean(-1,keepdims=True))/np.maximum(x.std(-1,keepdims=True),1e-8)
    q=norm(filled);u=norm(z)
    values={v:[] for v in names}
    for perm in PERMS:
        x=z[:,perm,:]
        values['Linear'].append(np.sqrt(np.mean((u[:,perm,:]-q)**2,axis=(1,2))) if channel.all() else np.full(len(B),np.inf))
        values['PerPhase'].append(fit_score(x,y0,m,False,True))
        values['InSample'].append(fit_score(x,y0,m,True,False))
        values['Shared'].append(fit_score(x,y0,m,True,True))
        values['Filled'].append(fit_score(x,filled[None],np.broadcast_to(channel[None,:,None],m.shape),True,True))
    return {n:np.min(np.array(v),axis=0) for n,v in values.items()}

def render(x,style):
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    fig=Figure(figsize=(8,6),dpi=100)
    canvas=FigureCanvasAgg(fig)
    ax=fig.add_axes([.10,.11,.81,.78])
    for i in range(3):ax.plot(x[i],color='bgr'[i],lw=1.2 if style=='plain' else 2.8,label='Phase '+str(i+1))
    if style!='plain':
        lo,hi=ax.get_ylim();ax.axhline(lo+.30*(hi-lo),color='r',ls='--',lw=1.2)
        ax.legend(loc='lower left',frameon=False,fontsize=8)
    canvas.draw()
    return np.asarray(canvas.buffer_rgba())[:,:,:3].copy()

def job(args):
    key,k,style=args
    cand=[t for t in bank if t[1]==k]
    keys=[ev+'|'+instr for ev,_,instr in cand]
    B=[bank[c] for c in cand]
    if style=='original':
        event,devices=LABELS[key]
        with zipfile.ZipFile(archive) as z:
            im=np.asarray(Image.open(z.open(key+'/'+k+'.png')).convert('RGB'))
        parts=np.array_split(im,{800:1,2000:3,3000:2}[im.shape[1]],axis=1)
        assert len(parts)==len(devices)
    else:
        event=key;devices=['RTE'];B=np.stack(B)
        parts=[render(bank[event,k,'RTE'],style)]
    out=[]
    for j,im in enumerate(parts):
        y=decode(im)
        results=scores(y,B)
        target=event+'|'+devices[j]
        assert target in keys
        for method,sc in results.items():
            cap=.5 if method=='Linear' else .15
            ix=np.argsort(sc)
            def rank(items):
                a,b=items[:2]
                valid=bool(np.isfinite(sc[a]))
                top=keys[a] if valid else ''
                passed=valid and sc[b]>0 and sc[a]<=cap and sc[a]<=.5*sc[b]
                return top, top if passed else '', *(format(sc[e],'.15g') for e in (a,b))
            h=dict(style=style,kind=k,event=event,device=devices[j],panels=len(parts),method=method,
                   colors=0 if y is None else int(np.isfinite(y).any(1).sum()),unique=int(event not in DUP))
            for tag,items in [('full',ix),('deleted',[i for i in ix if keys[i]!=target]),('event_out',[i for i in ix if cand[i][0]!=event])]:
                for name,val in zip(['top','answer','best','second'],rank(items)):
                    h[tag+'_'+name]=val
            out.append(h)
    return out

def save(path,rows):
    with open(path,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def setup(path):
    global archive,bank,LABELS,DUP
    archive=path;bank={};DUP=set();tasks=[]
    if path.suffix=='.zip':
        verify_berkeley(path)
        with (P/'labels.csv').open() as f:
            table={r['event']:r['devices'].split('|') for r in csv.DictReader(f)}
        LABELS={}
        with zipfile.ZipFile(path) as z:
            for file in sorted(z.namelist()):
                if '/Event_Library/' not in file:continue
                a=Path(file)
                event=a.parent.name
                if a.name=='L.png':
                    LABELS[str(a.parent)]=(event,table[event])
                    tasks.extend((str(a.parent),k,'original') for k in ('C','L'))
                if a.name.endswith('_raw_data.csv') and not a.name.startswith('.'):
                    rows=list(csv.DictReader(io.StringIO(z.read(file).decode('utf-8-sig'))))
                    for k,unit in [('C','Arms'),('L','Vrms')]:
                        v=np.array([[float(r[f'{k}{j}-Mag [{unit}]']) for r in rows] for j in (1,2,3)])
                        assert np.isfinite(v).all()
                        bank[event,k,a.name.split('_')[0]]=v
        assert len(bank)==130 and len(tasks)==60
    else:
        raw = np.load(path, allow_pickle=False)
        verify_rms(raw, 990)
        seen=set()
        for i,rec in enumerate(raw):
            key=hashlib.sha256(rec.tobytes()).digest()
            if key in seen:DUP.add(str(i))
            seen.add(key)
            if i<690:continue
            for j,k in enumerate(['C','L']):
                bank[str(i),k,'RTE']=rec[j]
                tasks.extend((str(i),k,style) for style in ('plain','clutter'))
    return tasks
if __name__=='__main__':
    tasks=setup(Path(sys.argv[1]))
    dest=sys.argv[2]
    rows=[]
    with mp.get_context('fork').Pool(int(sys.argv[3]) if len(sys.argv)>3 else 32) as pool:
        for i,batch in enumerate(pool.imap_unordered(job,tasks)):
            rows.extend(batch)
            if (i+1)%20==0:print(i+1,flush=True)
    save(dest,sorted(rows,key=str))
