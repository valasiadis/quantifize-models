"""Pairs of course names: the same course said differently, another one that looks alike, or not to be told. All made up."""
import re,random
ROMAN=['','I','II','III','IV','V','VI']
SEM={'de':['WS {a}/{b}','WS{a}/{b}','WiSe 20{a}/{b}','SS {a}','SoSe 20{a}','SoSe {a}','{a}w','{a}s','{a}ws','{a}ss','Wintersemester 20{a}/{b}'],'en':['Fall 20{a}','Spring 20{a}','{a}F','{a}S','Fall {a}','Winter 20{a}','20{a}','{a}/{b}']}
FOR={'de':['für Studierende der {x}','für {x}'],'en':['for {x}','for {x} students']}
WHO={'de':['Biologie','Informatik','Medizin','Chemie','Wirtschaft','Ingenieure','Physik'],'en':['Engineers','Biology','Business','Nursing','Non-majors','Scientists']}
KIND={'de':['Praktikum','Seminar','Projekt','Labor'],'en':['Lab','Seminar','Project','Workshop']}
SMALL=set('der die das des den dem und für in im zur zum von mit an am auf the of and for in to with on a an'.split())
def semester(l,r):
    a=r.randint(20,34); return r.choice(SEM[l]).format(a=a,b=a+1)
def shorten(name,r,forms):
    "(short form, how it was made); None when there's none"
    w=[x for x in re.findall(r'[\w]+',name) if x.lower() not in SMALL]; f=forms.get(name)
    if f and r.random()<.55: return r.choice(f)
    if not w: return None
    k=r.random()
    if k<.35 and len(w)>1: return ''.join(x[0].upper() for x in w)
    if k<.75:
        c=[x[:r.randint(2,min(5,max(2,len(x)-1)))] for x in w[:3]]
        if len(w)==1: c=[w[0][:r.randint(3,min(6,max(3,len(w[0])-2)))]]
        return r.choice(['',' ','',' ','. ']).join(x.capitalize() for x in c)
    if len(w)>1: # one word cut, the others whole
        i=r.randrange(len(w)); return ' '.join(x[:r.randint(3,5)]+r.choice(['.','']) if j==i and len(x)>6 else x for j,x in enumerate(w))
    return None
def plain(s): return s.replace('ä','ae').replace('ö','oe').replace('ü','ue').replace('Ä','Ae').replace('Ö','Oe').replace('Ü','Ue').replace('ß','ss')
def number(n,r): return '' if not n else r.choice([' ']*9+['']) + (ROMAN[n] if r.random()<.3 else str(n)) if r.random()<.93 else f' {ROMAN[n]}'
def say(stem,n,sub,who,l,r,forms,short=0.,sem=.15):
    "one way to write a course; how short its name got (None: whole)"
    s=stem; cut=None
    if r.random()<short:
        cut=shorten(stem,r,forms)
        if cut: s=cut
    t=s+(' '+number(n,r).strip() if n and len(re.sub(r'\W','',s))>4 else number(n,r))
    if sub and not cut and r.random()<.5: t+=r.choice([' - ',': ',' – '])+sub
    if who and not cut and r.random()<.5: t+=' ('+who+')'
    if r.random()<sem: t+=' '+semester(l,r)
    if r.random()<.06: t=t.lower()
    if r.random()<.08: t=plain(t)
    return t,cut
def almost(a,b):
    "differ only in how they end: 'Anästhesie' and 'Anästhesiologie' are one subject"
    a,b=a.lower(),b.lower(); k=0
    while k<min(len(a),len(b)) and a[k]==b[k]: k+=1
    return k>=.8*min(len(a),len(b))
LIKE={}
def lookalike(w,l,r,names):
    "another word from the names that begins the same, and isn't just another form of it; None without one"
    if l not in LIKE:
        d=LIKE[l]={}
        for x in sorted({x for n in names for x in re.findall(r'[^\W\d_]{5,}',n)}): d.setdefault(x[:3].lower(),[]).append(x)
    def far(x):
        a,b=w.lower(),x.lower(); k=0
        while k<min(len(a),len(b)) and a[k]==b[k]: k+=1
        return min(len(a),len(b))-k>=3
    c=[x for x in LIKE[l].get(w[:3].lower(),[]) if far(x)]
    return r.choice(c) if c else None
def pair(l,r,names,other,forms):
    """(a, b, (same, different, unclear)). names: stems without number; other: alike-sounding ones"""
    s=r.choice(names); n=r.randint(1,5) if r.random()<.65 else 0; sub=r.choice(names) if r.random()<.35 else None
    who=r.choice(FOR[l]).format(x=r.choice(WHO[l])) if r.random()<.25 else None; u=r.random(); f=forms
    one=lambda n=n,s=s,sub=sub,short=0.:say(s,n,sub,who,l,r,f,short)
    if u<.36: # the same
        a,_=one(short=.08); b,c=one(short=.6)
        if sub and not n and ((sub in a)!=(sub in b)): q=(.25,0,.75)
        elif c and len(re.sub(r'\W','',c))<=2: q=(.65,0,.35) if n else (.4,0,.6) # two letters can be a lot of things
        elif c and ' ' not in s and c not in f.get(s,()): q=(.7,0,.3) # 'Musik' is a subject of its own
        else: q=(1,0,0)
    elif u<.53: # another number
        n=n or r.randint(1,5); m=r.choice([x for x in range(1,7) if x!=n]); a,_=one(n=n,short=.1); b,_=one(n=m,short=.5); q=(0,1,0)
    elif u<.88: # another course
        near=[x for x in other.get(s,()) if not almost(s,x)]; o=r.choice(near) if near and r.random()<.85 else r.choice(names)
        v=r.random(); w=s.split(' '); i=max(range(len(w)),key=lambda i:(len(w[i])>4)*r.random()); x=lookalike(w[i],l,r,names) if v<.4 else None
        if x: w[i]=x if w[i][:1].isupper() else x.lower(); o=' '.join(w)
        elif v>.8 and ' ' in s: # one word is another
            w=s.split(' '); i=r.randrange(len(w)); x=r.choice(r.choice(names).split(' '))
            if len(x)>4 and len(w[i])>4: w[i]=x; o=' '.join(w)
        if o==s: return pair(l,r,names,other,forms)
        a,_=one(short=.1); b,c=say(o,n,None,who,l,r,f,.45)
        w=re.sub(r'\W','',(c or '')).lower(); mine=''.join(x[0] for x in re.findall(r'\w+',s) if x.lower() not in SMALL).lower()
        q=(0,.4,.6) if c and w==mine else (0,1,0)
    elif u<.94: # one says its number, the other doesn't
        n=n or r.randint(1,5); a,_=one(n=n,sub=None); b,_=one(n=0,sub=None,short=.3); q=(0,.1,.9)
    elif u<.97: # the lab for a course: often one of its own
        k=r.choice(KIND[l]); a,_=one(sub=None); b,_=one(s=f'{k} {s}' if l=='de' else f'{s} {k}',sub=None); q=(.05,.15,.8)
    else: # the same name, two subjects
        x,y=r.choice(names),r.choice(names)
        if x==y: return pair(l,r,names,other,forms)
        a,b=f'{s} - {x}',f'{s} - {y}'; q=(0,1,0)
    return (b,a,q) if r.random()<.5 else (a,b,q)
