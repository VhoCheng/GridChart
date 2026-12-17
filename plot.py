"""Regenerate the four manuscript figures and two supplementary figures from archived plot vertices and decisions."""
from pathlib import Path
import json
from chart_tables import DATA, rows
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor as C
import reportlab
D = Path(__file__).resolve().parent / 'figures'
P = Path(reportlab.__file__).resolve().parent / 'fonts'
for n, t in [('text', 'Vera.ttf'), ('bold', 'VeraBd.ttf')]:
    pdfmetrics.registerFont(TTFont(n, str(P / t)))
ink = '#132E40'
dim = '#415B6E'
blue = '#276794'
sea = '#007666'
rust = '#B84B17'
grey = '#DCE5EA'
mute = '#7992A1'
white = '#FFFFFF'

def csvs(f):
    return list(rows(f))

def start(n, h):
    global c
    c = Canvas(str(D / (n + '.pdf')), pagesize=(502, h), initialFontName='text', invariant=1)
    c.setTitle(n.title())
    c.setAuthor('Anonymous ICME Submission')
    c.setLineJoin(1)

def text(x, y, s, z=8, col=ink, bd=0, a='l'):
    c.setFont('bold' if bd else 'text', z)
    c.setFillColor(C(col))
    {'l': c.drawString, 'c': c.drawCentredString, 'r': c.drawRightString}[a](x, y, str(s))

def line(x, y, X, Y, col=grey, w=0.55, dash=None):
    c.setLineWidth(w)
    c.setStrokeColor(C(col))
    c.setDash(dash or [])
    c.line(x, y, X, Y)
    c.setDash()

def rect(x, y, w, h, col):
    c.setFillColor(C(col))
    c.rect(x, y, w, h, fill=1, stroke=0)

def dot(x, y, r, col, op=False, shape='o'):
    c.setLineWidth(1)
    c.setFillColor(C(white if op else col))
    c.setStrokeColor(C(col))
    if shape == 'o':
        c.circle(x, y, r, stroke=int(op), fill=1)
    elif shape == 's':
        c.rect(x - r, y - r, 2 * r, 2 * r, stroke=int(op), fill=1)
    else:
        p = c.beginPath()
        p.moveTo(x, y + r * 1.28)
        p.lineTo(x + r * 1.13, y)
        p.lineTo(x, y - r * 1.28)
        p.lineTo(x - r * 1.13, y)
        p.close()
        c.drawPath(p, stroke=int(op), fill=1)

def path(arr, col, w=1.2, dash=None):
    c.setLineWidth(w)
    c.setStrokeColor(C(col))
    c.setDash(dash or [])
    p = c.beginPath()
    p.moveTo(*arr[0])
    for a, b in arr[1:]:
        p.lineTo(a, b)
    c.drawPath(p)
    c.setDash()

def title(x, y, i, st):
    text(x, y, '(' + i + ')', 9.4, sea, 1)
    text(x + 19, y, st, 9.4, ink, 1)

def axis(x, y, st):
    c.saveState()
    c.translate(x, y)
    c.rotate(90)
    text(0, 0, st, 8, dim, 0, 'c')
    c.restoreState()

def case():
    """Figure 1. The four curves use the original simplified plotting vertices, not raw 5 Hz samples."""
    curves = json.loads((DATA / 'case_vertices.json').read_text(encoding='utf-8'))
    assert len(curves) == 4 and curves[0] == curves[1]
    start('identification', 133)
    title(0, 122, 'a', 'Shared frequency')
    title(163, 122, 'b', 'Distinct currents')
    title(321, 122, 'c', 'Panel substitution')
    for k, (x0, origin, dy, zero, step, lo, hi, units) in enumerate([(30, 38.473053, 28.715563, 60, 0.01, 59.998, 60.03, 'Hz'), (185, 32.83183, 28.149879, 600, 20, 600, 663, 'A')]):
        X = lambda s: x0 + s * 122 / 60
        Y = lambda t: 28 + 69 * (t - lo) / (hi - lo)
        for v in range(4):
            n = zero + v * step
            line(x0, Y(n), X(60), Y(n))
            text(x0 - 3, Y(n) - 2.4, '%.2f' % n if k == 0 else str(n), 7.4, dim, 0, 'r')
        for v in [0, 20, 40, 60]:
            text(X(v), 16, v, 7.4, dim, 0, 'c')
        text(X(30), 3, 'Elapsed time (s)', 8, dim, 0, 'c')
        for j, ar in enumerate(curves[2 * k:2 * k + 2]):
            a = [(X((x - ar[0][0]) / (ar[-1][0] - ar[0][0]) * 59.8), Y(zero + (v - origin) / dy * step)) for x, v in ar]
            path(a, [blue, rust][j], 1.35 if k else [1.8, 1.12][j], None if not j else [3.6, 2.25])
        for j in [0, 1]:
            xx = x0 + j * 57
            line(xx, 110, xx + 11, 110, [blue, rust][j], 1.4, None if not j else [3, 1.4])
            text(xx + 14, 107.5, 'Line ' + str(20 + j), 7.6, dim)
        text(x0 - 6, 107.5, units, 7.6, ink, 1, 'r')
    line(314, 5, 314, 115, grey)
    d = {row['condition']: row for row in rows('panels_example')}
    assert len(d) == 4 and all((row['start'] == '120' and row['group'] == 'Sub:9:Ln:20|Sub:9:Ln:21' for row in d.values()))
    text(321, 107.5, 'Frequency candidates', 7.6, dim)
    text(500, 107.5, '{20, 21}', 8.3, ink, 1, 'r')
    line(321, 101, 501, 101, dim, 0.75)
    for x, s in [(321, 'Change'), (403, 'I'), (429, 'V'), (474, 'Joint')]:
        text(x, 90, s, 8, ink, 1, 'l' if x == 321 else 'c')
    for i, (key, label) in enumerate([('paired', 'None'), ('missing', 'Delete ref. 20'), ('swap_I', 'Swap I'), ('swap_both', 'Swap I and V')]):
        y = 73 - 17 * i
        if i == 3:
            rect(321, y - 5, 180, 15, '#FBEDE3')
        line(321, y + 11, 501, y + 11)
        text(323, y, label, 7.9)
        for j, field in enumerate(('current', 'voltage', 'joint')):
            v = d[key][field]
            s = v.split(':')[-1] if v else '–'
            if not v and j == 2:
                s = 'Conflict' if d[key]['current'] and d[key]['voltage'] else 'No call' 
            text([403, 429, 474][j], y, s, 8.2, {'20': blue, '21': rust, 'Conflict':rust}.get(s, dim), 1, 'c')
    line(321, 16, 501, 16, dim, 0.75)
    text(321, 3, 'All accepted starts remain at 120 s.', 7.7, dim)
    c.save()

def clock():
    """Figure 2. Minute-level outcomes and the resolution control on the Iberian trace."""
    start('timing', 161)
    title(0, 150, 'a', 'Minute retrieval in eight published charts')
    title(311, 150, 'b', 'Resolution sensitivity')
    arr = csvs('timing_trials')
    for x, s, col in [(1, 'Split hit', blue), (62, 'Context + clock hit', sea), (166, 'Error', rust), (217, 'Abstain', grey)]:
        rect(x, 135.5, 7, 6, col)
        text(x + 10, 135, s, 7.55, dim)
        if col == rust:
            line(x + 1, 136.2, x + 6, 140.8, white, 0.7)
    for t, (f, name) in enumerate([('Jan19', 'Jan 2019'), ('Apr19', 'Apr 2019'), ('Jan meter', 'Jan 2021'), ('May Rogowiec', 'May 2021'), ('July CE large', 'Jul 2021'), ('June London', 'Jun 2023'), ('September London', 'Sep 2023'), ('December Saft', 'Dec 2023')]):
        y = 121 - 13.3 * t
        text(0, y - 2.5, name, 7.9, dim)
        for j, m in enumerate(('split', 'trusted')):
            v = sorted((r for r in arr if r['figure'] == f and r['condition'] == 'present' and (r['scenario'] == 'nominal') and (r['method'] == m)), key=lambda r: int(r['minute']))
            for i, r in enumerate(v):
                x = 49 + 5.22 * i
                Y = y + 0.36 - 5.15 * j
                col = grey if not int(r['called']) else rust if int(r['wrong']) else [blue, sea][j]
                rect(x, Y, 4.74, 4.5, col)
                if col == rust:
                    line(x + 0.65, Y + 0.5, x + 4.1, Y + 4, white, 0.72)
        a = next((z for z in clockdata if z['group'] == f and z['method'] == 'trusted' and (z['condition'] == 'present') and (z['scenario'] == 'nominal')))
        text(296, y - 2.55, a['correct'] + '/' + a['n'], 7.9, ink, 1, 'r')
    for i in (1, 10, 20, 30, 40):
        text(49 + 5.22 * (i - 0.5), 13, i, 7.4, dim, 0, 'c')
    text(153, 2, 'Minute after calibration', 8, dim, 0, 'c')
    line(304, 6, 304, 144, grey)
    text(311, 135, 'Iberian outage, April 2025', 8.1, dim)
    X = lambda n: 349 + 6.45 * n
    Y = lambda h: 28 + 4.6 * h
    for n in (0, 5, 10, 15, 20):
        line(350, Y(n), 498, Y(n))
        text(345, Y(n) - 2.7, n, 7.7, dim, 0, 'r')
    axis(321, 74, 'Correct minutes (of 20)')
    s = csvs('timing_rebin')
    for n in [2, 6, 12, 22]:
        text(X(n), 14, n, 7.6, dim, 0, 'c')
        a = [z for z in s if z['columns_per_minute'] == str(n) and z['method'] == 'trusted' and (z['condition'] == 'present') and (z['scenario'] == 'nominal')]
        assert len(a) == 4
        for j, z in enumerate(a):
            value = int(z['correct'])
            x = X(n) + (j - 1.5) * 4.5
            dot(x, Y(value), 1.85, sea if value else mute, False, 'o' if value else 's')
    text(425, 2, 'Time bins per minute', 8, dim, 0, 'c')
    text(368, 96, 'Four offsets per bin size', 7.6, dim)
    line(388, 91, 385, 84, mute, 0.65)
    line(385, 84, 385.2, 87, mute, 0.65)
    line(385, 84, 387.3, 85.3, mute, 0.65)
    c.save()

def channels():
    """Figure 3. Gap sensitivity and channel assignment using paired panels."""
    start('channels', 139)
    title(0, 128, 'a', 'Recovery with one reference missing')
    title(260, 128, 'b', 'Restricting the current search')
    text(0, 114, 'Exact channel sets per 402 queries', 8.2, dim)
    text(260, 114, 'Correct current labels per 363 queries', 8.2, dim)
    X = lambda v: 22 + 217 * v / 48
    Y = lambda v: 25 + 78 * v / 110
    for t in [0, 25, 50, 75, 100]:
        line(22, Y(t), 239, Y(t))
        text(17, Y(t) - 2.7, t, 7.6, dim, 0, 'r')
    for t in range(0, 49, 12):
        text(X(t), 13, t, 7.6, dim, 0, 'c')
    text(129, 2, 'Start of 12 s gap (s)', 8, dim, 0, 'c')
    d = csvs('gaps')
    for k, name, col, y in [('aligned_stable', 'Aligned + stability', sea, 71), ('nearby', 'Nearby windows', blue, 40)]:
        a = [(X(int(z['gap'])), Y(int(z['exact']))) for z in d if z['condition'] == 'drop_line' and z['rule'] == k]
        assert len(a) == 49
        path(a, col, 1.3, None if col == sea else [3, 1.5])
        text(234, y, name, 8, col, 1, 'r')
    line(250, 6, 250, 119)
    rows=[t for t in csvs("iso_summary") if t["population"]=="all" and t["style"]=="clear"]
    for i,(m,desc) in enumerate([("time_only","Time only"),("aligned_nearest","Nearest"),("aligned_projection","Projection"),("aligned_stable","Stability")]):
        r=next(t for t in rows if t["selector"]==m and t["condition"]=="paired")
        a,b=int(r["entered"]),int(r["current_correct"])
        y=84-i*20
        text(260,y-2.5,desc,8.2,ink,i==0)
        rect(320,y-4,143,8,"#F2F5F7")
        rect(320,y-4,143*a/363,8,"#A5C7D8")
        rect(320,y-4,143*b/363,8,sea)
        text(501,y-2.5,f"{b}/{a}",7.7,ink,1,"r")
    for x,s,col in [(263,"Correct",sea),(335,"Admitted","#A5C7D8"),(415,"Abstain at gate","#E0E8ED")]:
        rect(x,98,8,6,col)
        text(x+11,98,s,7.8,dim)
    line(320,14,463,14)
    for t in [0,100,200,300,363]:
        xx=320+143*t/363
        line(xx,14,xx,11,dim)
        text(xx,1.5,t,7.6,dim,0,"c")
    c.save()

def exclusion():
    """Compare decisions with identical sets under two different decision rules."""
    start("exclusion",149)
    title(0,138,"a","An ambiguous voltage panel")
    title(223,138,"b","Conflicts on substituted pairs")
    line(214,3,214,144)
    links=csvs("original_support_links")
    match=next(r for r in links if r["test"]=="swap" and r["outcome"]=="conflict" and ";" in r["voltage"])
    event=match["target"].split("|")[0]
    assert match["current"]==event+"|B90"
    assert set(match["voltage"].split(";"))=={event+"|FG",event+"|FL"}
    counts=sum(r["test"]=="swap" and r["outcome"]=="conflict" and ";" in r["voltage"] for r in links)
    text(0,123,"Berkeley Lab   /   "+event[:10],8.2,dim)
    text(0,102,"Current",8.3,ink,1)
    text(0,75,"Voltage",8.3,ink,1)
    for x,y,label,col,fg in [(58,105,"B90","#E0F2EF",sea),(58,78,"FG","#E6EFF7",blue),(110,78,"FL","#E6EFF7",blue)]:
        rect(x,y-9,46,18,col)
        text(x+23,y-3,label,9.5,fg,1,"c")
    text(165,102,"Unique",8.2,sea)
    text(165,75,"Two fits",8.2,blue)
    line(0,61,204,61)
    text(0,46,"Two singletons",8.4,ink)
    text(203,46,"Abstain",8.4,dim,1,"r")
    text(0,31,"Disjoint sets",8.4,ink)
    text(203,31,"Conflict",8.4,rust,1,"r")
    line(0,23,204,23)
    text(0,9,f"This pattern accounts for all {counts} gains.",8.1,ink)
    d=csvs("exclude")
    text(223,122,"Same inputs",8.2,dim)
    for x,col,lab in [(300,blue,"Singletons"),(380,sea,"Disjoint sets")]:
        dot(x,125,2.7,col,col==blue,"s" if col==blue else "o")
        text(x+7,122,lab,7.9,dim)
    for t in (0,25,50,75):
        xx=314+1.9*t
        line(xx,24,xx,112,grey)
        text(xx,14,str(t)+"%",7.4,dim,0,"c")
    text(500,14,"Pairs",7.5,dim,1,"r")
    for i,(cohort,style,label) in enumerate([("original","original","Original PNG"),("perturb","jpeg90","JPEG 90"),("perturb","small","75% size"),("heldout","plain","RTE plain"),("heldout","clutter","RTE clutter")]):
        mode="normalized" if cohort=="heldout" else "geometry"
        sel=[t for t in d if (t["archive"],t["style"],t["mode"],t["test"],t["subset"])==(cohort,style,mode,"swap","all")]
        n=int(sel[0]["n"])
        scores=[int(next(r for r in sel if r["rule"]==key)["conflict"]) for key in ["single","disjoint"]]
        y=105-17*i-6*(i>=3)
        text(223,y-2.6,label,8.2,ink,i==0)
        text(500,y-2.6,n,8,dim,0,"r")
        xx=[314+190*s/n for s in scores]
        line(xx[0],y,xx[1],y,mute,1.3)
        dot(xx[0],y,2.6,blue,True,'s')
        dot(xx[1],y,3.1,sea)
        for j,s in enumerate(scores):
            text(xx[j]+(6 if j else -6),y-2.7,s,8.2,sea if j else blue,1,'l' if j else 'r')
    line(223,59,501,59,grey)
    text(223,1,"Labels give counts. Positions show fractions of all pairs.",7.8,dim)
    c.save()

def stress():
    """Supplement. Within-record phase recovery on the additional RTE cohort."""
    start('agreement', 144)
    title(0, 133, 'a', 'Phase recovery and false agreement')
    title(253, 133, 'b', 'Decisions by intervention')
    d = {(r['method'], r['test']): r for r in csvs('phase_summary') if (r['cohort'], r['bank'], r['image'], r['scope']) == ('new', 'RTE', 'central', 'all')}
    X = lambda v: 36 + (v - 27) * 7.5
    Y = lambda v: 28 + v * 1.83
    for v in [30, 35, 40, 45, 50]:
        line(X(v), 28, X(v), 118)
        text(X(v), 15, v, 7.6, dim, 0, 'c')
    for v in range(0, 51, 10):
        line(36, Y(v), 231, Y(v))
        text(31, Y(v) - 2.5, v, 7.6, dim, 0, 'r')
    axis(9, 74, 'Shifted swaps accepted (%)')
    text(133, 2, 'Intact queries correct (%)', 8, dim, 0, 'c')
    for k, n, s, co, dx, dy in [('scaled', 'RMSE', 's', blue, 7, 4), ('level', 'Mean', 'd', rust, -8, -2.4), ('B8', 'B8', 'o', ink, -8, -3), ('shape_I', 'I only', 's', mute, 5, 6), ('shape_V', 'V only', 'd', mute, -6, -3), ('shape_agreement', 'Both', 'o', sea, -7, 5)]:
        x = X(int(d[k, 'paired']['correct']) / 4.5)
        y = Y(int(d[k, 'mean_swap']['accepts']) / 9)
        dot(x, y, 3.4 if co == sea else 2.9, co, co == mute, s)
        text(x + dx, y + dy, n, 7.8, dim if co == mute else co, 1, 'l' if dx > 0 else 'r')
    line(241, 5, 241, 122)
    for x, n in zip([253, 342, 373, 407, 449, 486], ['Rule', 'Hit', 'Err', 'Del', 'Swap', 'Shift']):
        text(x, 114, n, 8, ink, 1, 'l' if x == 253 else 'c')
    line(253, 109, 501, 109, dim, 0.8)
    for i, (key, name) in enumerate([('scaled', 'RMSE'), ('level', 'Mean'), ('B8', 'B8'), ('shape_I', 'B8 + I only'), ('shape_V', 'B8 + V only'), ('shape_agreement', 'B8 + both')]):
        y = 97 - 14.6 * i
        if i == 5:
            rect(251, y - 4.5, 251, 14, '#E0F2EF')
        if i:
            line(253, y + 9.7, 501, y + 9.7)
        text(253, y, name, 7.9, sea if i == 5 else ink, i == 5)
        a = d[key, 'paired']
        nums = [int(a['correct']), int(a['accepts']) - int(a['correct'])] + [int(d[key, v]['accepts']) for v in ['missing', 'swap_I', 'mean_swap']]
        for j, (x, n) in enumerate(zip([342, 373, 407, 449, 486], nums)):
            text(x, y, n, 8.1, (rust if n and j else sea if i == 5 else ink) if n else dim, i == 5, 'c')
    line(253, 18, 501, 18, dim, 0.75)
    text(253, 5, 'Trials', 7.6, dim)
    for x, n in zip([342, 373, 407, 449, 486], [450, 450, 450, 900, 900]):
        text(x, 5, n, 7.45, dim, 0, 'c')
    c.save()

def transitions():
    """Supplement. Count complete groups and link interventions by donor."""
    from attribution import groups, transitions as link
    tab, _ = groups()
    paired, _ = link()
    start("transitions", 152)
    title(0, 140, "a", "Frequency ambiguity")
    title(241, 140, "b", "Matched substitutions")
    line(228, 3, 228, 147)
    text(0, 123, 'Queries by number of compatible channels', 8, dim)
    for y, name, col in [(110,'All',blue), (97,'Admitted and ambiguous',sea)]:
        rect(0, y-1, 9, 6, col)
        text(13, y-1, name, 7.8, dim)
    for x in [0,50,100,150]:
        xx=21+1.02*x
        line(xx,14,xx,89)
        text(xx,3,x,7.5,dim,0,'c')
    for k in range(1,5):
        y=84-19*(k-1)
        text(11, y-5, k, 8.5, ink, 1,'r')
        for j,key in enumerate(('all','admitted_ambiguous')):
            n=next(t['queries'] for t in tab if t['cohort']==key and t['size']==k)
            yy=y-7*j
            col=(blue,sea)[j]
            rect(21, yy-2.8, n*1.02, 5.6, col)
            text(24+n*1.02,yy-2.5,n,7.6,col,1)
    text(241,123,'The same 278 ordered pairs under both interventions',8,dim)
    d={(t['current_swap'],t['both_swapped']):t['count'] for t in paired}
    rowkeys=['conflict','current_only','voltage_only']
    colkeys=['agreement','current_only','voltage_only']
    assert sum(d.values()) == 278 and all(a in rowkeys and b in colkeys for a,b in d)
    text(241,94,'Swap I',8.4,ink,1)
    text(387,108,'Swap I and V',8.4,ink,1,'c')
    line(304,104,467,104,dim)
    for j,label in enumerate(['Agree','I only','V only','Total']):
        text(332+54*j if j<3 else 486,94,label,7.9,dim,1,'c')
    for i,label in enumerate(['Conflict','I only','V only']):
        yy=76-21*i
        text(241,yy-3,label,8.1,ink,int(i==0))
        vals=[d.get((rowkeys[i],v),0) for v in colkeys]
        for j,n in enumerate(vals):
            x=332+54*j
            bg=['#E0F2EF','#EAF1F6','#EAF1F6'][j] if n else '#F5F7F9'
            if not i and not j:
                bg=sea
            rect(x-26,yy-9.5,52,19,bg)
            text(x,yy-3,n,9,white if i+j==0 else (ink if n else mute),int(n>0),'c')
        text(486, yy-3, sum(vals),8.2,ink,1,'c')
    line(241,22,501,22,dim)
    text(241,9,'Total',8,dim,1)
    for j,key in enumerate(colkeys):
        text(332+54*j,9,sum(d.get((s,key),0) for s in rowkeys),8.2,ink,1,'c')
    text(486,9,sum(d.values()),8.2,ink,1,'c')
    c.save()

if __name__ == '__main__':
    D.mkdir(exist_ok=True)
    clockdata = csvs('timing_summary')
    case()
    clock()
    channels()
    stress()
    transitions()
    exclusion()
    print('Wrote six PDF figures to figures/.')
