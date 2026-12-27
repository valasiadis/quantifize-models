"""Has the language model first list ways to say that something opens or is due, then titles for each. No feed is read.
wordings.py <port> <out.jsonl> [part of the jobs, for a try]"""
import json,sys,random,re
from concurrent.futures import ThreadPoolExecutor
sys.argv,av=[sys.argv[0],sys.argv[1],'/dev/null'],sys.argv
import importlib.util,pathlib
src=pathlib.Path(__file__).with_name('generate.py').read_text(encoding='utf8').split('from concurrent.futures')[0]
g={}; exec(src,g); ask,lst,TOPIC=g['ask'],g['lst'],g['TOPIC']
port,out=av[1:3]; share=float(av[3]) if len(av)>3 else 1; r=random.Random(3)
FORM={'verbs':('short phrases with a verb: infinitives, commands, or a verb in the present','kurze Wendungen mit einem Verb: Infinitiv, Aufforderung oder Verb im Präsens'),
'states':('short phrases with a participle, an adjective or an adverb','kurze Wendungen mit einem Partizip, Adjektiv oder Adverb'),
'nouns':('nouns and compound nouns, or a noun with a preposition','Substantive und zusammengesetzte Substantive, oder ein Substantiv mit Präposition')}
MEAN={'opening':('from now on something is possible, open, started, published or there to be used','ab jetzt etwas möglich, offen, gestartet, veröffentlicht oder nutzbar ist'),
'todo':('somebody has to do, send, pay, return, sign or decide something by then; it is still to be done','jemand bis dahin etwas erledigen, schicken, bezahlen, zurückbringen, unterschreiben oder entscheiden muss; es ist noch zu tun'),
'closing':('something closes, ends, runs out or stops being possible then','dann etwas schließt, endet, ausläuft oder nicht mehr möglich ist')}
KIND={'opening':'opening','todo':'deadline','closing':'deadline'}
def phrases(l,k,t,f):
    if l=='German': return ask('Du kennst die deutsche Alltagssprache gut und nennst natürliche, übliche Wendungen. Nur die Wendungen, ohne Erklärung.',f'8 verschiedene {FORM[f][1]}, mit denen ein Kalendertitel sagt, dass {MEAN[k][1]}. Thema: {t}. Nimm auch Wörter, an die man nicht zuerst denkt.',lst(8),1.0,400)['titles']
    return ask('You know everyday English well and list natural, common phrases. Only the phrases, no explanation.',f'8 different {FORM[f][0]} with which a calendar title says that {MEAN[k][0]}. Topic: {t}. Include words one does not think of first.',lst(8),1.0,400)['titles']
def titles(l,k,p):
    if l=='German': q=('Du schreibst kurze, natürliche Titel von Kalendereinträgen in fehlerfreiem Deutsch. Nur die Titel, ohne Datum in Klammern.',f'3 Kalendertitel mit der Wendung „{p}“ oder ihren wichtigsten Wörtern, jeder über etwas anderes, 2 bis 7 Wörter. Jeder sagt, dass {MEAN[k][1]}.')
    else: q=('You write short, natural titles of calendar entries. Titles only, no dates in brackets.',f'3 calendar titles with the phrase "{p}" or its main words, each about something else, 2 to 7 words. Each says that {MEAN[k][0]}.')
    return [dict(what='moment',lang=l,kind=KIND[k],phrase=p,text=x.strip()) for x in ask(*q,lst(3),.9,200)['titles']]
def names(l,t):
    q=('Du nennst kurze, natürliche Namen.',f'10 Namen von Dingen in einem Kalender zum Thema {t}: nur Substantive und Nummern, kein Verb, kein Hinweis auf Anfang, Ende oder Frist.') if l=='German' else ('You list short, natural names.',f'10 names of things in a calendar about {t}: only nouns and numbers, no verb, no hint at a start, an end or a deadline.')
    return [dict(what='moment',lang=l,kind='unclear',text=x.strip()) for x in ask(*q,lst(10),1.0,300)['titles']]
def safe(j):
    try: return j[0](*j[1:])
    except Exception as e: print('left out:',str(e)[:80]); return []
with ThreadPoolExecutor(8) as pool, open(out,'w',encoding='utf8') as f:
    jobs=[(phrases,l,k,t,w) for l in('German','English') for k in MEAN for w in FORM for t in r.sample(TOPIC,9)]; r.shuffle(jobs); jobs=jobs[:max(4,int(len(jobs)*share))]
    P={}
    for j,ps in zip(jobs,pool.map(safe,jobs)):
        for p in ps: P[(j[1],j[2],p.strip(' .!-–:').lower())]=p.strip(' .!-–:')
    print(len(P),'phrases',flush=True); print(r.sample(sorted(P.values()),min(24,len(P))),flush=True)
    todo=[(titles,l,k,p) for (l,k,_),p in P.items()]+[(names,l,t) for l in('German','English') for t in TOPIC[:max(1,int(18*share))]]
    n=0
    for rows in pool.map(safe,todo): f.writelines(json.dumps(x,ensure_ascii=False)+'\n' for x in rows); f.flush(); n+=len(rows)
    print(n,'titles')
