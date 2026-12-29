"""Generate the two README charts with Python 3's standard library."""
from pathlib import Path
from html import escape
from math import log10
from statistics import median
import csv

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'figures'
OUT.mkdir(exist_ok=True)
ink, dim, grid = '#13283a', '#516678', '#dce6ec'
blue, amber, teal = '#075ec6', '#ae470c', '#007867'


def rows(name):
    with (ROOT/'data'/name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))


def text(x, y, label, size=14, fill=ink, anchor='start', weight=400):
    svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{escape(str(label))}</text>')


def line(x, y, u, v, color=grid, width=1, dash='none'):
    svg.append(f'<path d="M{x},{y} L{u},{v}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash}"/>')


def start(title, description, height):
    svg.clear()
    svg.extend([f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 {height}" width="1080" height="{height}" font-family="Arial, Helvetica, sans-serif">',
                f'<title>{escape(title)}</title><desc>{escape(description)}</desc>',
                '<rect width="100%" height="100%" fill="white"/>'])
    text(38, 40, title, 25, weight=700)
    text(39, 66, description, 15, dim)


def end(name):
    (OUT/name).write_text('\n'.join(svg + ['</svg>']), encoding='utf-8')


def mark(x, y, kind):
    if kind == 0:
        obj = f'<circle cx="{x}" cy="{y}" r="5.4" fill="{blue}"'
    elif kind == 1:
        obj = f'<rect x="{x-5}" y="{y-5}" width="10" height="10" fill="{amber}"'
    else:
        obj = f'<path d="M{x-7},{y+5} l7,-12 l7,12 Z" fill="{teal}"'
    svg.append(obj+' stroke="white" stroke-width="1.3"/>')


def kasai():
    records = rows('kasai_single.csv')
    start('Kasai [[1152,580]]    /    Single-shot decoding latency',
          '8 rounds    ·    p = 1.5%    ·    B = 1    ·    Distribution of recorded latency per block', 458)
    x = lambda value: 94 + log10(value) * 308
    y = lambda frac: 368 - 217 * frac
    text(38, 131, 'Share completed', 15, weight=600)
    for p in range(0,101,20):
        yy = y(p/100)
        text(80, yy+5, f'{p}%', 14, dim, 'end')
        line(x(1), yy, x(1000), yy)
    for v in [1,2,5,10,20,50,100,200,500,1000]:
        text(x(v), 390, v, 14, dim, 'middle')
        line(x(v),y(0),x(v),y(0)+5,dim)
    text(555,417,'Time per eight-round block (ms, log scale)',15,dim,'middle')
    for name,device,color,kind,cx in [('RLD','RTX 3090',blue,0,46),
                                      ('Relay-BP','Xeon Gold 6330, single thread',teal,2,502)]:
        samples = sorted(float(r['latency_ms']) for r in records if r['decoder']==name)
        n=len(samples)
        mark(cx,100,kind)
        text(cx+16,105, f'{name}   ·   {device}   ·   {n:,} shots',16,color,weight=600)
        path='M94,368 '+' '.join(f'H{x(q):.3f} V{y(i/n):.3f}' for i,q in enumerate(samples,1))
        svg.append(f'<path fill="none" stroke="{color}" stroke-width="2.5" d="{path} H1018"/>')
        mid=median(samples)
        k,w=divmod(.99*(n-1),1)
        p99=samples[int(k)]*(1-w)+samples[int(k)+1]*w
        line(x(mid),y(.5),x(mid),y(0),color,1.5,'4 4')
        mark(x(mid),y(.5),kind)
        mark(x(p99),y(.99),kind)
        text(x(mid)+16,y(.5)+24,f'Median   {mid:.2f} ms',16,color,weight=700)
        text(x(p99)+12,y(.99)-13,f'P99   {p99:.2f} ms',15,color,weight=600)
    text(39,444,'The RLD timing sample contains no escalations. Error rates were measured separately.',14,dim)
    end('kasai.svg')


def bb144():
    start('BB [[144,12,12]]    /    Accuracy and amortized time',
          '12 rounds of circuit-level noise    ·    Lower is better    ·    Accuracy and timing samples differ', 496)
    for i,(cx,name) in enumerate([(47,'RLD    ·    RTX 3090, B = 64'), (727,'BP+LSD    ·    Xeon Gold 6330, 16 workers'), (364,'Relay-BP    ·    Xeon 6986P-C, 44 workers')]):
        mark(cx,100,i)
        text(cx+15,105,name,14,weight=600)
    rates=rows('accuracy.csv')
    times=rows('timing.csv')
    for k,(dataset,left,lo,hi,step,title,subtitle) in enumerate([
        (rates,95,-12,-2,2,'Logical error rate','Per logical qubit per round, with 95% intervals'),
        (times,610,0,4,1,'Wall time per shot (ms)','Mean time under each hardware configuration')]):
        x=lambda p: left + 20 + ((p-.001)/.001)*99
        y=lambda v: 404 - (log10(v)-lo)*220/(hi-lo)
        text(left-53,143,title,19,weight=700)
        text(left-53,165,subtitle,14,dim)
        for exponent in range(lo,hi+1,step):
            yy=y(10**exponent)
            label=f'{10**exponent:,}' if k==1 else '10'+str(exponent).translate(str.maketrans('-0123456789','⁻⁰¹²³⁴⁵⁶⁷⁸⁹'))
            text(left-10,yy+5,label,14,dim,'end')
            line(left,yy,left+435,yy)
        for j in range(1,6):
            text(x(j/1000),427,f'{j/10:.2f}%',14,dim,'middle')
        text(left+217,453,'Physical error rate',15,dim,'middle')
        for i,name in enumerate(['RLD','BP+LSD','Relay-BP']):
            pts = sorted([r for r in dataset if r['code']=='BB144' and r['decoder']==name],key=lambda r:float(r['p']))
            assert len(pts)==5
            prev=None
            for row in pts:
                u=x(float(row['p']))+[-6,6,0][i]
                w=y(float(row['ms_per_shot' if k else 'ler']))
                col=[blue,amber,teal][i]
                if prev:
                    line(*prev,u,w,col,2.5,['none','6 4','2.5 3'][i])
                if not k:
                    a,b=[y(float(row[t])) for t in ['low95','high95']]
                    line(u,a,u,b,col,1.5)
                    for z in [a,b]:
                        line(u-4,z,u+4,z,col,1.5)
                mark(u,w,i)
                prev=(u,w)
    text(39,482,'At p = 0.10%, failures / shots were 2 / 212,040,000 for RLD, 2 / 29,809,664 for Relay-BP and 1 / 314,624 for BP+LSD.',14,dim)
    end('bb144.svg')


if __name__ == '__main__':
    svg=[]
    kasai()
    bb144()
