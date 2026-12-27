"""Has a language model on this computer make up how people shorten a course's name, and other courses that only sound
alike. No feed is read. shortforms.py <port> <titles.jsonl> <out.jsonl> [how many names]"""
import json,sys,re,random,urllib.request
from concurrent.futures import ThreadPoolExecutor
port,titles,out=sys.argv[1:4]; most=int(sys.argv[4]) if len(sys.argv)>4 else 10**9; r=random.Random(5)
SCHEMA={'type':'object','properties':{'short':{'type':'array','minItems':3,'maxItems':3,'items':{'type':'string','maxLength':30}},'other':{'type':'array','minItems':3,'maxItems':3,'items':{'type':'string','maxLength':70}}},'required':['short','other'],'additionalProperties':False}
SAY={'German':('Du kennst den Alltag an deutschen Universitäten. short: drei Kurzformen, wie Studierende und Lernplattformen diesen Kurs abkürzen (Anfangsbuchstaben, gekürzte Wörter). other: drei andere Lehrveranstaltungen aus einem anderen Stoffgebiet, deren Namen diesem zum Verwechseln ähnlich sind, ein Wort ist jeweils anders.',
 [('Betriebssysteme',{'short':['BS','BSys','BeSy'],'other':['Datenbanksysteme','Betriebsmittel','Betriebswirtschaft']}),('Allgemeine Chemie',{'short':['AC','AllgChem','Allg. Chemie'],'other':['Organische Chemie','Allgemeine Biologie','Analytische Chemie']})]),
'English':('You know everyday life at universities. short: three short forms students and learning platforms use for this course (initials, cut words). other: three different courses on a different subject whose names look confusingly alike, one word differs each time.',
 [('Operating Systems',{'short':['OS','OpSys','Op. Systems'],'other':['Distributed Systems','Operations Research','Embedded Systems']}),('General Chemistry',{'short':['GenChem','GC','Gen. Chem.'],'other':['Organic Chemistry','General Biology','Analytical Chemistry']})])}
flat=lambda s:re.sub(r'[^\w]','',s.lower().replace('ä','a').replace('ö','o').replace('ü','u').replace('ß','ss'))
def shortens(a,name):
    "its letters stand in the name in this order, from the first on"
    x,y=flat(a),flat(name)
    if not 2<=len(x)<len(y)*.75 or x[0]!=y[0]: return False
    i=iter(y); return all(c in i for c in x)
def ask(lang,n):
    s,ex=SAY[lang]; m=[{'role':'system','content':s}]
    for a,b in ex: m+=[{'role':'user','content':a},{'role':'assistant','content':json.dumps(b,ensure_ascii=False)}]
    b={'messages':m+[{'role':'user','content':n}],'temperature':.7,'max_tokens':220,'chat_template_kwargs':{'enable_thinking':False},'cache_prompt':True,'response_format':{'type':'json_schema','json_schema':{'name':'x','schema':SCHEMA}}}
    try: x=json.loads(json.load(urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',json.dumps(b).encode(),{'Content-Type':'application/json'}),timeout=120))['choices'][0]['message']['content'])
    except Exception as e: return None
    short=sorted({a.strip() for a in x['short'] if shortens(a,n) and not re.search(r'\d',a)}); other=sorted({o.strip() for o in x['other'] if flat(o)!=flat(n) and flat(n) not in flat(o) and flat(o) not in flat(n)})
    return dict(lang=lang,name=n,short=short,other=other)
if __name__=='__main__':
    todo=set()
    for x in map(json.loads,open(titles,encoding='utf8')):
        if x['what']!='course': continue
        n=re.split(r' [-–] |: | \(',x['text'].replace('**','').strip())[0]; n=re.sub(r'\s+(\d+|[IVX]+)$','',n).strip()
        if 5<len(n)<60 and not re.search(r'\d',n) and re.search('[a-z]',n): todo.add((x['lang'],n))
    todo=sorted(todo); r.shuffle(todo); todo=todo[:most]
    with ThreadPoolExecutor(8) as p: rows=[x for x in p.map(lambda j:ask(*j),todo) if x]
    with open(out,'w',encoding='utf8') as f: f.writelines(json.dumps(x,ensure_ascii=False)+'\n' for x in rows)
    print(len(todo),'names,',len(rows),'answered, with a short form',sum(bool(x['short']) for x in rows)); [print(x) for x in r.sample(rows,min(14,len(rows)))]
