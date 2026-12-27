"""Training examples put together from parts: exact labels for a title's parts, and more wordings for moments."""
import random,re
try: from .pairs import semester
except ImportError: from pairs import semester
TYPES={'de':['VO','UE','TU','PR','SE','KG','VU','Vorlesung','Übung','Tutorium','Praktikum','Seminar','Großgruppenübung','Kleingruppenübung','Hörsaalübung','Globalübung','Rechenübung','Kolloquium','Repetitorium','Labor','Projekt','Blockseminar','Zentralübung'],
'en':['Lecture','Exercise','Tutorial','Lab','Seminar','Practical','Laboratory','Recitation','Workshop','Discussion','Studio','Problem Class','LEC','LAB','TUT','SEM','Colloquium','Lecture and Exercise']}
# Short forms a title is written out with: part of the model, the apps have no such list
WRITTEN={'VO':'Vorlesung','UE':'Übung','TU':'Tutorium','PR':'Praktikum','SE':'Seminar','VU':'Vorlesung und Übung','LEC':'Lecture','LAB':'Lab','SEM':'Seminar','TUT':'Tutorial'}
SHORT=['VO','UE','TU','PR','SE','KG','VU']
EXTRA={'de':['Zwischentest {n}','Probeklausur {n}','Probeklausur','Klausur','Lernstandskontrolle {n}','Klausureinsicht','Fragestunde','Nachholtermin','Testat {n}','Kurztest {n}','Gastvortrag','Abschlusspräsentation','Sondertermin','Einführungsveranstaltung','Zusatztermin','eTest {n}','Teilklausur {n}','Wiederholung'],
'en':['Midterm','Midterm exam','Final exam','Quiz {n}','Mock exam','Test {n}','Guest talk','Review session','Make-up session','Final presentation','Introduction session','Exam {n}','Q&A','Extra session']}
def group(l,r):
    n=r.choice([str(r.randint(1,30)),f'{r.randint(1,30):02}',f'{r.randint(1,12)}.{r.randint(1,4)}',r.choice('ABCDEFGH')])
    return r.choice(['Gruppe','Gruppe','Gruppe','Gr.','Kleingruppe','Parallelgruppe'] if l=='de' else ['Group','Group','Section','Section','Class','Stream'])+' '+(n if r.random()<.93 else f'{r.randint(1,400):03}')
def code(l,r):
    if l=='de' and r.random()<.75: return r.choice([f'{r.randint(1,99):02}.{r.randint(0,99999):05}',f'{r.randint(1,99)}.{r.randint(1000,9999)}',f'{r.randint(100000,999999)}',f'{r.randint(1,99):02}.{r.randint(100,999)}.{r.randint(1,99):02}'])
    p=r.choice('CS MATH PHYS BIO ENG ECON HIST CHEM EE ME INF PSYC LAW ART GEOG MGMT STAT ELEC COMP'.split()); n=str(r.randint(100,49999 if r.random()<.2 else 4999))
    return p+r.choice([' ','-',''])+n
FIELDWORK={'de':['Elektrotechnisches','Physikalisches','Chemisches','Biologisches','Maschinenbauliches','Informatisches','Psychologisches','Statistisches','Optisches','Experimentelles'],'en':['Electronics','Chemistry','Biology','Software','Robotics','Optics','Materials','Statistics']}
def clean(c,l,r):
    "a course name, sometimes with a number, subtitle or audience of its own"
    c=c.strip(' .-')
    if r.random()<.1: # a course that is called after its kind of class
        c=r.choice(FIELDWORK[l])+' '+r.choice(['Praktikum','Seminar','Projekt','Kolloquium','Grundpraktikum'] if l=='de' else ['Laboratory','Project','Seminar','Workshop','Practical'])
        return c+(' '+r.choice(['1','2','3','4','I','II','III']) if r.random()<.75 else '')
    if r.random()<.05: return c.split(' - ')[0].split(':')[0]+' '+r.choice(['A1','A2','B1','B2','C1','C2','B1.2','A2.1']) # a language level belongs to the name
    if not re.search(r'\d|\b[IVX]+\b|[-–:(]',c):
        if r.random()<.5: c+=' '+r.choice(['1','2','3','4','I','II','III'])
    return c
AIM={'de':['für Wiederholende','für Fortgeschrittene','für Anfänger','für Nebenfächler','für das Lehramt','für höhere Semester','zur Prüfungsvorbereitung','zur Vertiefung','mit Anwesenheitspflicht','für internationale Studierende','in Präsenz','für Zweithörer'],
'en':['for beginners','for advanced students','for returning students','for exam preparation','for international students','in person','for transfer students']}
def split(c,l,r,other):
    """[(text, label)]: a title with its parts; labels: course type group code extra other"""
    c=clean(c,l,r); T=lambda:r.choice(TYPES[l]); long=lambda:r.choice([t for t in TYPES[l] if t not in SHORT and not t.isupper()])
    if r.random()<.1: c+=(' - ' if r.random()<.6 else ': ')+other[:45].strip(' .-')
    if r.random()<.08: c+=' ('+(r.choice(['für Studierende der ','für ']) if l=='de' else 'for ')+r.choice(['Biologen','Ingenieure','Mathematik','Informatik','Elektrotechnik','Wirtschaft'] if l=='de' else ['Engineers','Biologists','Non-majors','Economists'])+')'
    s=[]; add=lambda t,k: s.append((t,k))
    if r.random()<.4: add(code(l,r),'code'); add(r.choice([' ',' ',' ',': ',' - ']),'sep')
    ex=r.choice(EXTRA[l]).format(n=r.randint(1,9)) if r.random()<.25 else None; k=r.random()
    std=lambda: add('Standardgruppe','other') if l=='de' and r.random()<.5 else add(group(l,r),'group')
    if r.random()<.07: # a class for somebody, the course in brackets
        add(long(),'type'); add(' ','sep'); add(r.choice(AIM[l]),'other'); add(' (','sep'); add(c,'course'); add(')','sep')
        if r.random()<.6: add(' ','sep'); add(r.choice(SHORT) if l=='de' else T(),'type'); add(', ','sep'); std()
        return s
    if r.random()<.14: # learning platforms: (VO) name, with the semester; or just the name and it
        if r.random()<.65: a,b=r.choice(['()','()','[]']); add(a,'sep'); add(r.choice(SHORT) if l=='de' else T(),'type'); add(b+' ','sep')
        add(c,'course'); u=r.random()
        if u<.6: add(r.choice([' ',' ',' - ',', ']),'sep'); add(semester(l,r),'other')
        elif u<.75: a,b=r.choice(['()','--']); add(' '+a+(' ' if a=='-' else ''),'sep'); add(long(),'type'); b==')' and add(')','sep')
        return s
    if k<.03 and l=='de': # a name that starts with its kind of class, and the kind again as a code
        a,b=r.choice([('Seminar','SE'),('Praktikum','PR'),('Projekt','PR'),('Kolloquium','KG')]); add(a+' '+c,'course'); add(' ','sep'); add(b,'type'); add(', ','sep'); std()
    elif k<.32 and l=='de': # campus systems: name - kind CODE, group
        add(c,'course')
        if r.random()<.35:
            if r.random()<.4: add(' (','sep'); add(long(),'type'); add(')','sep')
            else: add(' - ','sep'); add(long(),'type')
        if ex: add(' - ','sep'); add(ex,'extra')
        add(' ','sep'); add(r.choice(SHORT),'type')
        if r.random()<.9: add(', ','sep'); std()
    elif k<.45: # name [kind]
        add(c,'course')
        if ex: add(' - ','sep'); add(ex,'extra')
        a,b=r.choice(['[]','[]','()']); add(' '+a,'sep'); add(T(),'type')
        if r.random()<.3: add(', ','sep'); add(group(l,r),'group')
        add(b,'sep')
        if r.random()<.25: add(r.choice([' ',', ']),'sep'); add(group(l,r),'group')
    elif k<.57: # kind first
        add(long(),'type'); add(r.choice([': ',': ',' - ',' zu ' if l=='de' else ' on ',' ']),'sep'); add(c,'course')
        if r.random()<.4: add(r.choice([', ',' (']),'sep'); add(group(l,r),'group'); s[-2][0]==' (' and add(')','sep')
        elif ex: add(' - ','sep'); add(ex,'extra')
    elif k<.68: # a kind and a course in brackets
        add(long(),'type'); add(' (','sep'); add(c,'course'); add(')','sep')
        if r.random()<.4: add(' ','sep'); add(r.choice(SHORT) if l=='de' else T(),'type'); add(', ','sep'); std()
    elif k<.9: # name, kind, group in any mix
        add(c,'course'); parts=[('type',T())]*(r.random()<.8)+[('group',group(l,r))]*(r.random()<.6)+([('extra',ex)] if ex else [])
        r.shuffle(parts)
        for a,t in parts:
            o=r.choice([' - ',', ',' ',' (',' | ']); add(o,'sep'); add(t,a); o==' (' and add(')','sep')
    else: add(c,'course') # nothing but the name
    return s
MOMENT={'de':{'opening':['{x} beginnt','{x} startet','{x} öffnet','{x} wird geöffnet','{x} ist verfügbar','{x} verfügbar ab','Beginn: {x}','Beginn {x}','Start {x}','Start: {x}','{x}: Start','Anmeldebeginn: {x}','Anmeldestart {x}','Anmeldung zu {x} beginnt','Anmeldung ab jetzt: {x}','{x} freigeschaltet','Freigabe {x}','{x} ist online','{x} kann bearbeitet werden','Öffnung {x}','Beginn der Anmeldefrist: {x}','Beginn der Frist für {x}','Veröffentlichung {x}','{x} zum Download bereit','{x} geht los'],
'deadline':['{x} endet','{x} schließt','{x} ist fällig','{x} fällig','{x} ist fällig.','Abgabe {x}','Abgabe: {x}','{x} abgeben','Abgabefrist {x}','{x} läuft ab','Ende: {x}','Ende {x}','Anmeldeende: {x}','Anmeldeschluss {x}','Anmeldung zu {x} endet','Frist {x}','Letzter Tag: {x}','{x} einreichen','Deadline {x}','Ende der Anmeldefrist: {x}','Abmeldeschluss {x}','{x} wird geschlossen','Einreichung {x}','{x} bis Mitternacht','Schluss für {x}','{x} hochladen']},
'en':{'opening':['{x} opens','{x} starts','{x} begins','{x} is available','{x} becomes available','{x} available from','Start: {x}','Opening of {x}','Registration opens: {x}','Registration for {x} starts','Sign-up begins: {x}','{x} released','{x} is now open','{x} can be started','{x} goes live','Release of {x}','{x} open for submissions','Beginning of {x}','{x} published','{x} unlocked'],
'deadline':['{x} closes','{x} ends','{x} is due','{x} due','Due: {x}','Submit {x}','{x} submission','Hand in {x}','Deadline: {x}','{x} deadline','Last day for {x}','Registration closes: {x}','Registration for {x} ends','End of {x}','{x} expires','{x} must be submitted','Final day: {x}','Turn in {x}','{x} closing','Closing of {x}','{x} cut-off','Upload {x}']}}
WORK={'de':['Blatt {n}','Übungsblatt {n}','Hausaufgabe {n}','Quiz {n}','Quiz Kapitel {n}','Test zu Versuch {n}','Kurztest {n}','eTest {n}','Testat {n}','Projektbericht','Protokoll {n}','Umfrage','Aufgabe {n}','Hausübung {n} (Kapitel {m})','Modul {n}','Vorbereitungstest {n} - Gruppe {m}','Gruppenarbeit','Portfolio','Seminararbeit','Termine Codereview {n}','Reflexion Woche {n}','Einstufungstest'],
'en':['Quiz {n}','Assignment {n}','Homework {n}','Problem set {n}','Lab {n}','Essay','Project proposal','Survey','Reading {n}','Chapter {n} quiz','Worksheet {n}','Final report','Module {n}','Discussion {n}','Portfolio','Peer review {n}','Case study','Test {n} - Group {m}','Term paper','Exercise {n}','Placement test']}
def moment(l,r,names):
    x=r.choice(WORK[l]).format(n=r.randint(1,14),m=r.randint(1,9)) if r.random()<.75 else r.choice(names)
    if r.random()<.15: x=r.choice(names)[:40]+r.choice([' - ',': '])+x
    k=r.choices(['opening','deadline','unclear'],[4,4,2.2])[0]
    t=x if k=='unclear' else r.choice(MOMENT[l][k]).format(x=x)
    if r.random()<.12: t=r.choice(['📝 ','👨‍💻 ','🔔 ','2️⃣ ','⚠️ '])+t
    if k!='unclear' and r.random()<.08: t+=r.choice([' um 8:30 Uhr',' (Montag)',' am 12.1.'] if l=='de' else [' at 5 pm',' (Monday)',' on Jan 12'])
    return t,k
