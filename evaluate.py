"""The tests anyone can repeat. evaluate.py <model dir> [private test module dir]"""
import sys
from reader import Reader
d=sys.argv[1]; R=Reader(d)
def moments(name,rows):
    bad=[]; swap=0
    for k,t in rows:
        g,q,raw=R.kind(t)
        if g!=k: bad.append((t,k,g,raw,round(q,2))); swap+='unclear' not in (g,k)
    print(f'{name}: {len(rows)-len(bad)}/{len(rows)}, opening and deadline swapped {swap}'); [print('    ',b) for b in bad]
def splits(name,rows):
    ok=0
    for t,want in rows:
        got=R.parts(t); f=lambda l,k:' '.join(v for a,v in l if a==k)
        bad=[k for k in ('course','type','group','code','extra') if f(got,k)!=f(want,k)]
        ok+=not bad
        if bad: print('    ',bad,got,'|',t)
    print(f'{name}: {ok}/{len(rows)} all parts right')
def pairs(name,rows):
    bad=[]
    for want,a,b in rows:
        got,q=R.same(a,b)
        if got!=want: bad.append((want,got,a,b,q))
    print(f"{name}: {len(rows)-len(bad)}/{len(rows)}; wrongly merged {sum(g=='same' for _,g,*_ in bad)}, wrongly kept apart for sure {sum(g=='different' and w=='same' for w,g,*_ in bad)}"); [print('    ',b) for b in bad]
if __name__=='__main__':
    for n in ('','2','3') if 'same' in R.c else ():
        pairs('pairs'+n,[l.rstrip('\n').split('\t') for l in open(f'tests/pairs{n}.tsv',encoding='utf8')])
    for n in ('','2','3','4'):
        if n!='4': moments('fresh moments'+n,[l.rstrip('\n').split('\t') for l in open(f'tests/moments{n}.tsv',encoding='utf8')])
        splits('fresh titles split'+n,[(l[0],[tuple(x.split('=',1)) for x in l[1:]]) for l in (x.rstrip('\n').split('\t') for x in open(f'tests/splits{n}.tsv',encoding='utf8'))])
