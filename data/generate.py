"""Has a language model on this computer make up training titles. No feed is read. generate.py <port> <out.jsonl>"""
import json,sys,random,urllib.request,re,itertools
port,out=sys.argv[1:]; rnd=random.Random(1)
def ask(system,user,schema,temp,n=1400):
    b={'messages':[{'role':'system','content':system},{'role':'user','content':user}],'temperature':temp,'top_p':.95,'max_tokens':n,'seed':rnd.randrange(1<<30),'chat_template_kwargs':{'enable_thinking':False},'response_format':{'type':'json_schema','json_schema':{'name':'a','schema':schema}}}
    r=json.load(urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',json.dumps(b).encode(),{'Content-Type':'application/json'}),timeout=200))
    return json.loads(r['choices'][0]['message']['content'])
lst=lambda k:{'type':'object','properties':{'titles':{'type':'array','minItems':k,'maxItems':k,'items':{'type':'string','maxLength':90}}},'required':['titles'],'additionalProperties':False}
KIND={'opening':'the moment something opens, starts, becomes available, is released or can be done from then on (a test that can be started, sign-up that begins, material that is published, sales that start)',
'deadline':'the moment something is due, closes, ends or must be done by (a hand-in, sign-up that ends, a payment, a last chance, a thing to return)',
'unclear':'only a thing, with no hint at all whether it starts or ends then (just a name such as a test, a sheet, a project, a chapter, with or without a number); no verb, no word like start, end, due, deadline'}
TOPIC='quizzes and online tests|homework and exercise sheets|lab courses and reports|exam registration|course enrolment and seminar places|theses and project work|surveys and evaluations|forum posts and peer review|scholarships and applications|library and university offices|sports clubs and events|tickets and public events|work: reports, reviews, approvals|money: bills, taxes, insurance|school|travel and bookings|software releases and contests|housing and city offices'.split('|')
STYLE='short, as a learning platform writes them automatically around an activity name|as a teacher would type them|with numbers, chapters, groups or dates in them|as an office would write them|very short, two to four words|with the word that tells the moment at the beginning, a colon after it|with the word that tells the moment in the middle or at the end|as whole short sentences'.split('|')
SYS='You make up varied, realistic titles of calendar entries. Each title is different in wording, not only in its numbers. Titles only, no dates in brackets, no explanations.'
CHECK='''A calendar entry is a single moment. From its title, say what the moment is:
"opening": something becomes available or starts then.
"deadline": something is due, closes or ends then.
"unclear": the title doesn't say which.'''
ck={'type':'object','properties':{'kind':{'enum':['opening','deadline','unclear']}},'required':['kind'],'additionalProperties':False}
DE={'plain names':'schlichte Namen','names with a number or Roman numeral':'Namen mit einer Zahl oder römischen Ziffer','names with a subtitle after a dash or colon, or an audience in brackets':'Namen mit einem Untertitel nach Gedankenstrich oder Doppelpunkt, oder einer Zielgruppe in Klammern'}
FIELDS={'electrical engineering':'Elektrotechnik','mathematics':'Mathematik','physics':'Physik','computer science':'Informatik','mechanical engineering':'Maschinenbau','chemistry':'Chemie','biology and medicine':'Biologie und Medizin','economics and business':'Wirtschaft','law':'Jura','history and literature':'Geschichte und Literatur','languages and linguistics':'Sprachen und Linguistik','psychology and education':'Psychologie und Pädagogik','architecture and civil engineering':'Architektur und Bauwesen','arts, music and media':'Kunst, Musik und Medien','geography and environment':'Geografie und Umwelt'}
def courses(lang,field,how):
    if lang=='German': q=('Du nennst realistische deutschsprachige Namen von Lehrveranstaltungen an Universitäten. Nur die Namen: keine Nummern wie 61.123, keine Art der Veranstaltung.',f'20 verschiedene deutsche Lehrveranstaltungen aus {FIELDS[field]}: {DE[how]}.')
    else: q=('You list realistic names of university courses. Names only: no course codes, no kind of class.',f'20 different English course names in {field}: {how}.')
    return [dict(what='course',lang=lang,text=t.strip()) for t in ask(*q,lst(20),.9)['titles']]
def moments(k,l,t,s):
    more=' Schreibe auf Deutsch.' if l=='German' else ''
    return [dict(what='moment',lang=l,kind=k,check=ask(CHECK,json.dumps(x.strip(),ensure_ascii=False),ck,0,30)['kind'],text=x.strip()) for x in ask(SYS+more,f'10 {l} titles about {t}, {s}. Each one is: {KIND[k]}.{more}',lst(10),1.0)['titles']]
from concurrent.futures import ThreadPoolExecutor,as_completed
jobs=[(courses,l,f,h) for l in('German','English') for f in FIELDS for h in DE]
for k in KIND:
    for l in('German','English'):
        for t in TOPIC: jobs+=[(moments,k,l,t,s) for s in rnd.sample(STYLE,2 if k=='unclear' else 4)]
rnd.shuffle(jobs)
with open(out,'w',encoding='utf8') as f, ThreadPoolExecutor(4) as pool:
    for r in as_completed([pool.submit(*j) for j in jobs]):
        try: rows=r.result()
        except Exception as e: print('left out:',str(e)[:80]); continue
        f.writelines(json.dumps(x,ensure_ascii=False)+'\n' for x in rows); f.flush()
print(len(jobs),'jobs')
