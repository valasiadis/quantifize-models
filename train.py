"""Trains the title reader. train.py <base model dir> <titles.jsonl> <out dir> <steps> <judged.jsonl>...
START=<finished model dir> goes on from that one, SHORT=<shortforms.jsonl> has the short forms and near misses for pairs.
titles.jsonl gives the course names, the judged files (data/check.py) the moments with how likely each kind is."""
import json,sys,random,re,os,time,math,glob
import torch,torch.nn as nn
from transformers import AutoModel
from tokenizers import Tokenizer
from data import templates as T, pairs as P
base,titles,out=sys.argv[1:4]; steps=int(sys.argv[4]) if len(sys.argv)>4 else 2500
torch.manual_seed(1); r=random.Random(1); os.makedirs(out,exist_ok=True); torch.set_num_threads(12)
KINDS=['opening','deadline','unclear']; PARTS=['other','course','type','group','code','extra']; MAX=48; PAIR=96; SAME=['same','different','unclear']; START=os.environ.get('START')
rows=[json.loads(l) for l in open(titles,encoding='utf8')]
norm=lambda s:re.sub(r'\W+',' ',s.lower()).strip()
held={norm(l.rstrip('\n').split('\t')[1]) for f in glob.glob('tests/moments*.tsv') for l in open(f,encoding='utf8')}
code={'German':'de','English':'en'}; names={'de':[],'en':[]}; made=[]
for x in rows:
    x['text']=x['text'].replace('**','').strip()
    l=code[x['lang']]
    if x['what']=='course':
        if 4<len(x['text'])<80: names[l].append(x['text'])
doubt=0; seen=set()
for x in (json.loads(l) for f in sys.argv[5:] for l in open(f,encoding='utf8')):
    t=x['text'].replace('**','').strip(); q=[sum(j[k] for j in x['judged'])/len(x['judged']) for k in KINDS]; top={max(KINDS,key=j.get) for j in x['judged']}
    if norm(t) in held or t in seen or not 3<len(t)<90: continue
    if len(top)>1 or max(q)<.7: doubt+=1; continue # the questions disagree: not used
    seen.add(t); made.append((t,tuple(v/sum(q) for v in q)))
print('left out as doubtful',doubt,{k:sum(max(range(3),key=q.__getitem__)==i for _,q in made) for i,k in enumerate(KINDS)})
names={l:sorted(set(v)) for l,v in names.items()}; made=sorted(set(made)); r.shuffle(made); val=made[:len(made)//8]; made=made[len(val):]
print('names',{l:len(v) for l,v in names.items()},'moments',len(made),'kept back',len(val))
# --- pairs of names: stems without a number, none that a test uses
bare=lambda n:re.sub(r'\s+(\d+|[IVX]+)$','',re.split(r' [-–] |: | \(',n)[0]).strip()
tested={norm(bare(c)) for f in glob.glob('tests/pairs*.tsv') for l in open(f,encoding='utf8') for c in l.rstrip('\n').split('\t')[1:]}
stems={l:sorted({b for b in map(bare,v) if 5<len(b)<60 and not re.search(r'\d',b) and norm(b) not in tested}) for l,v in names.items()}
forms,near={},{}
for x in map(json.loads,open(os.environ['SHORT'],encoding='utf8')): forms[x['name']]=x['short']; near[x['name']]=x['other']
print('stems',{l:len(v) for l,v in stems.items()},'short forms',sum(map(bool,forms.values())))
# --- vocabulary: the pieces German and English words are made of
tj=json.load(open(base+'/tokenizer.json')); full=Tokenizer.from_file(base+'/tokenizer.json'); vocab=tj['model']['vocab']
if START: import shutil; shutil.copy(START+'/tokenizer.json',out); ids=None
else:
    words=[]
    for p in glob.glob(os.environ.get('WORDS','words')+'/*.dic'):
        b=open(p,'rb').read(); 
        try: b=b.decode('utf8')
        except UnicodeDecodeError: b=b.decode('latin1')
        words+=[w.split('/')[0].strip() for w in b.splitlines()[1:]]
    words=[w for w in words if w]; words+=[w.capitalize() for w in words]
    text=[n for v in names.values() for n in v]+[t for t,_ in made]+[p for d in T.MOMENT.values() for v in d.values() for p in v]
    from collections import Counter
    cnt=Counter(i for e in full.encode_batch(words,add_special_tokens=False) for i in e.ids); need={i for e in full.encode_batch(text,add_special_tokens=False) for i in e.ids}
    LIMIT=int(os.environ.get('VOCAB','32000')); one={i for i,(p,_) in enumerate(vocab) if len(p.replace('▁',''))<=1 and all(ord(c)<0x250 or c in '▁–—„“”‚‘’…€•→' for c in p)}
    keep=set(range(4))|one|need|{i for i,(p,_) in enumerate(vocab) if re.fullmatch(r'▁?\d{1,3}',p)}
    for i,_ in cnt.most_common():
        if len(keep)>=LIMIT: break
        keep.add(i)
    mask=full.token_to_id('<mask>'); ids=sorted(i for i in keep if i<len(vocab) and i!=mask); new={o:n for n,o in enumerate(ids)}
    tj['model']['vocab']=[vocab[i] for i in ids]; tj['model']['unk_id']=new[tj['model']['unk_id']]
    tj['added_tokens']=[dict(a,id=new[a['id']]) for a in tj['added_tokens'] if a['id'] in new]
    pp=tj['post_processor']
    for v in pp.get('special_tokens',{}).values(): v['ids']=[new[i] for i in v['ids']]
    tj['truncation']=None; tj['padding']=None; json.dump(tj,open(out+'/tokenizer.json','w'),ensure_ascii=False)
tok=Tokenizer.from_file(out+'/tokenizer.json'); n=tok.get_vocab_size(); print('vocabulary',n,'|',tok.encode('Grundlagen der Regelungstechnik 2 - Regler').tokens)
enc=AutoModel.from_pretrained(base,add_pooling_layer=False,attn_implementation='eager'); w=enc.embeddings.word_embeddings.weight.data[ids if ids else range(n)]
enc.embeddings.word_embeddings=nn.Embedding(n,w.shape[1],padding_idx=1); enc.embeddings.word_embeddings.weight.data=w
pos=enc.embeddings.position_embeddings.weight.data[:PAIR+2]; enc.embeddings.position_embeddings=nn.Embedding(PAIR+2,pos.shape[1]); enc.embeddings.position_embeddings.weight.data=pos
if hasattr(enc.embeddings,'position_ids'): enc.embeddings.position_ids=enc.embeddings.position_ids[:,:PAIR+2]
if hasattr(enc.embeddings,'token_type_ids'): enc.embeddings.token_type_ids=enc.embeddings.token_type_ids[:,:PAIR+2]
enc.config.vocab_size=n
class Reader(nn.Module):
    def __init__(s): super().__init__(); s.enc=enc; h=enc.config.hidden_size; s.drop=nn.Dropout(.1); s.kind=nn.Linear(h,len(KINDS)); s.part=nn.Linear(h,len(PARTS)); s.same=nn.Linear(h,len(SAME))
    def forward(s,input_ids,attention_mask):
        p=torch.arange(2,2+input_ids.shape[1]).unsqueeze(0).expand_as(input_ids)
        h=s.drop(s.enc(input_ids=input_ids,attention_mask=attention_mask,position_ids=p).last_hidden_state); m=attention_mask.unsqueeze(-1).float()
        v=(h*m).sum(1)/m.sum(1); return s.kind(v),s.part(h),s.same(v)
m=Reader()
if START:
    old=torch.load(START+'/reader.pt'); k='enc.embeddings.position_embeddings.weight'; new=m.state_dict()[k].clone(); new[:len(old[k])]=old[k]; old[k]=new
    print('new in this model',m.load_state_dict(old,strict=False).missing_keys)
def pad(es,most=MAX):
    n=min(most,max(len(e.ids) for e in es)); return torch.tensor([(e.ids[:n]+[1]*n)[:n] for e in es]),torch.tensor([([1]*min(n,len(e.ids))+[0]*n)[:n] for e in es])
BY=[[x for x in made if max(range(3),key=x[1].__getitem__)==i] for i in range(3)]
def batch(n=48):
    es,k,p=[],[],[]
    for _ in range(n):
        l=r.choice(['de','de','en']); u=r.random()
        if u<.55:
            s=T.split(r.choice(names[l]),l,r,r.choice(names[l])); t=''.join(a for a,_ in s); e=tok.encode(t); at=[]
            for a,b in s: at+=[b]*len(a)
            lab=[]
            for (a,b) in e.offsets:
                c=[q for q in at[a:b] if q!='sep']; lab.append(-100 if a==b else PARTS.index(max(set(c),key=c.count)) if c else 0)
            es.append(e); k.append((0.,0.,0.)); p.append(lab)
        else:
            t,q=r.choice(r.choices(BY,[4,4,2])[0]) if u<.86 else T.moment(l,r,names[l])
            if norm(t) in held: t,q='Quiz','unclear'
            if r.random()<.08: t=t.lower() if r.random()<.6 else t.upper()
            es.append(tok.encode(t)); k.append(q if isinstance(q,tuple) else tuple(float(q==z) for z in KINDS)); p.append([])
    i,a=pad(es); n=i.shape[1]; return i,a,torch.tensor(k),torch.tensor([(x+[-100]*n)[:n] for x in p])
# what the model before it says of a moment counts as much as the label: learning pairs must not cost it that
if START: import copy; before=copy.deepcopy(m).eval().requires_grad_(False)
def pairs(n=40):
    es,q=[],[]
    for _ in range(n):
        l=r.choice(['de','de','en']); a,b,k=P.pair(l,r,stems[l],near,forms); es.append(tok.encode(a,b)); q.append(tuple(map(float,k)))
    return *pad(es,PAIR),torch.tensor(q)
opt=torch.optim.AdamW([{'params':m.enc.parameters(),'lr':float(os.environ.get('LR','6e-5'))},{'params':[*m.kind.parameters(),*m.part.parameters(),*m.same.parameters()],'lr':5e-4}],weight_decay=.01)
sch=torch.optim.lr_scheduler.LambdaLR(opt,lambda s:min(1,(s+1)/200)*max(.02,1-s/steps)); ce=nn.CrossEntropyLoss(label_smoothing=.05); t0=time.time(); m.train(); run=0
def kept():
    m.eval(); o=[]
    with torch.no_grad():
        for j in range(0,len(val),64):
            v=val[j:j+64]; i,a=pad([tok.encode(t) for t,_ in v]); o+=[(t,KINDS[max(range(3),key=q.__getitem__)],KINDS[int(x.argmax())],float(x.max())) for x,(t,q) in zip(m(i,a)[0].softmax(1),v)]
    m.train(); return o
def check(): o=kept(); return f'{sum(a==b for _,a,b,_ in o)}/{len(o)}, swapped {sum(a!=b and "unclear" not in (a,b) for _,a,b,_ in o)}'
for s in range(steps):
    i,a,k,p=batch(); K,PT,_=m(i,a); has=k.sum(1)>0; loss=-(k*torch.log_softmax(K,1)).sum(1)[has].mean()+ce(PT.reshape(-1,len(PARTS)),p.reshape(-1))
    if START:
        with torch.no_grad(): t=before(i[has],a[has])[0].softmax(1)
        loss=loss-(t*torch.log_softmax(K[has],1)).sum(1).mean()
    i,a,q=pairs(); loss=loss-(q*torch.log_softmax(m(i,a)[2],1)).sum(1).mean(); loss.backward(); nn.utils.clip_grad_norm_(m.parameters(),1.); opt.step(); sch.step(); opt.zero_grad(); run+=loss.item()
    if s%250==249 or s==9: print(f'step {s+1} loss {run/(s%250+1):.3f} kept-back moments {check()} {time.time()-t0:.0f} s',flush=True); run=0
o=kept(); wrong=[(q,t) for t,a,b,q in o if a!=b and 'unclear' not in (a,b)]; print('kept back, swapped:',wrong)
sure=next((c/100 for c in range(50,96,5) if sum(q>=c/100 for q,_ in wrong)<=len(o)*.003),.95); print('sure from',sure,'marks as unclear',sum(q<sure for _,_,_,q in o),'of',len(o))
m.eval(); torch.save(m.state_dict(),out+'/reader.pt'); i,a=pad([tok.encode('Übung zu Mechanik 2'),tok.encode('Quiz')])
torch.onnx.export(m,(i,a),out+'/reader.onnx',input_names=['input_ids','attention_mask'],output_names=['kind','part','same'],dynamic_axes={'input_ids':{0:'n',1:'t'},'attention_mask':{0:'n',1:'t'},'kind':{0:'n'},'part':{0:'n',1:'t'},'same':{0:'n'}},opset_version=17,dynamo=False)
from onnxruntime.quantization import quantize_dynamic,QuantType
quantize_dynamic(out+'/reader.onnx',out+'/reader.int8.onnx',weight_type=QuantType.QInt8,op_types_to_quantize=['MatMul','Gather'],per_channel=True)
sure=max(sure,.9); json.dump({'format':1,'written':T.WRITTEN,'version':os.environ.get('VERSION','0.3.0'),'same':SAME,'pairTokens':PAIR,'kinds':KINDS,'parts':PARTS,'maxTokens':MAX,'languages':['de','en'],'sure':sure},open(out+'/model.json','w'),indent=1,ensure_ascii=False)
for f in ('reader.onnx','reader.int8.onnx','tokenizer.json'): print(f,round(os.path.getsize(out+'/'+f)/1e6,1),'MB')
