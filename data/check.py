"""Checks made-up moment titles with several differently put questions. check.py <port> <in.jsonl> <out.jsonl>
Adds to each title how likely the language model finds each kind, per question. No feed is read."""
import json,sys,math,urllib.request
from concurrent.futures import ThreadPoolExecutor
EX=[('Ausgabe der Skripte startet','opening'),('Bericht vorlegen','deadline'),('Laborführung 3','unclear'),('Das Portal läuft jetzt','opening'),('Die Aktion läuft ab','deadline'),('Now streaming: episode 4','opening'),('Pay the deposit','deadline'),('Worksheet 5','unclear'),
('Fotos vom Ausflug eingestellt','opening'),('Bestellungen nur noch bis heute','deadline'),('Umtausch ab heute','opening'),('Last orders','deadline'),('Doors open','opening'),('Team project','unclear'),('Nachmeldung ausgeschlossen','deadline'),('Results announced','opening')]
Q1="""A calendar entry marks one single moment. Judge its title.
opening: from this moment on something can be done, booked, seen or downloaded; it opens, starts, or has just come out.
deadline: by this moment something has to be done, handed in, sent, paid or returned; or something closes, runs out or stops being possible.
unclear: the title only names a thing and doesn't say which.
Answer with one word: opening, deadline or unclear."""
Q2="""Ein Kalendereintrag steht für einen einzigen Zeitpunkt. Beurteile seinen Titel.
deadline: Bis dahin muss man etwas erledigen, abgeben, schicken, zahlen oder zurückbringen; oder etwas endet, schließt, läuft ab oder geht danach nicht mehr.
unclear: Der Titel nennt nur eine Sache und sagt nicht, was gilt.
opening: Ab dann geht etwas: Es öffnet, beginnt, läuft an, ist erschienen, hochgeladen oder steht bereit.
Antworte mit einem Wort: deadline, unclear oder opening."""
KINDS=['opening','deadline','unclear']
def ask(port,q,ex,t):
    m=[{'role':'system','content':q}]
    for a,k in ex: m+=[{'role':'user','content':a},{'role':'assistant','content':k}]
    b={'messages':m+[{'role':'user','content':t}],'temperature':0,'max_tokens':1,'logprobs':True,'top_logprobs':20,'chat_template_kwargs':{'enable_thinking':False},'cache_prompt':True}
    r=json.load(urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{port}/v1/chat/completions',json.dumps(b).encode(),{'Content-Type':'application/json'}),timeout=200))
    p=dict.fromkeys(KINDS,1e-6)
    for x in r['choices'][0]['logprobs']['content'][0]['top_logprobs']:
        w=x['token'].strip()
        for k in KINDS:
            if w and k.startswith(w): p[k]+=math.exp(x['logprob'])
    s=sum(p.values()); return {k:round(v/s,3) for k,v in p.items()}
def judge(port,t): return [ask(port,Q1,EX,t),ask(port,Q2,EX[::-1],t)]
if __name__=='__main__':
    port,a,b=sys.argv[1:]; rows=[json.loads(l) for l in open(a,encoding='utf8')]; rows=[x for x in rows if x['what']=='moment']
    with ThreadPoolExecutor(8) as pool, open(b,'w',encoding='utf8') as f:
        for x,j in zip(rows,pool.map(lambda x:judge(port,x['text']),rows)): f.write(json.dumps(dict(x,judged=j),ensure_ascii=False)+'\n')
