"""Reads titles with a finished model (the compressed one, as an app loads it)."""
import json,time
import numpy as np,onnxruntime as ort
from tokenizers import Tokenizer
class Reader:
    def __init__(s,d,file='reader.int8.onnx',threads=2):
        o=ort.SessionOptions(); o.intra_op_num_threads=threads; s.m=ort.InferenceSession(f'{d}/{file}',o,providers=['CPUExecutionProvider']); s.t=Tokenizer.from_file(d+'/tokenizer.json'); s.c=json.load(open(d+'/model.json')); s.sure=s.c.get('sure',0.0)
    def run(s,title):
        e=s.t.encode(title); n=s.c['maxTokens']; i=np.array([e.ids[:n]]); k,p=s.m.run(None,{'input_ids':i,'attention_mask':np.ones_like(i)}); return e,k[0],p[0]
    def kind(s,title):
        "(kind, how sure); 'unclear' when not sure enough"
        k=s.run(title)[1]; q=np.exp(k-k.max()); q/=q.sum(); b=int(q.argmax()); return (s.c['kinds'][b] if q[b]>=s.sure else 'unclear'),float(q[b]),s.c['kinds'][b]
    def parts(s,title):
        "[(part, text)] in the title's order, whole words only"
        e,_,p=s.run(title); at=[None]*len(title)
        for (a,b),row in zip(e.offsets,p):
            for j in range(a,b): at[j]=row
        out=[]; import re
        for w in re.finditer(r'\w+(?:[.\-/&]\w+)*\.?|[^\w\s]',title):
            v=[at[j] for j in range(w.start(),w.end()) if at[j] is not None]
            if not v: continue
            k=s.c['parts'][int(np.sum(v,0).argmax())]
            if out and out[-1][0]==k: out[-1][2]=w.end()
            else: out.append([k,w.start(),w.end()])
        r=[]
        for k,a,b in out:
            t=title[a:b].strip(' -–:,;|[]/')
            if t.endswith(')') and '(' not in t: t=t[:-1].strip()
            if t.startswith('(') and (')' not in t or t.endswith(')')): t=t.strip('()').strip()
            elif '(' in t and ')' not in t: t=t+')' if title[b:b+1]==')' else t.rstrip('( ')
            if re.search(r'\w',t): r.append((k,t))
        return r
