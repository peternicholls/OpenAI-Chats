"""Read-only inventory: python formatting-inventory.py BACKUP_DB CURRENT_DB."""
import sqlite3, json, re, collections, sys
from pathlib import Path
root=Path.cwd()
def db(p):
 return sqlite3.connect('file:'+str(p)+'?mode=ro',uri=True)
old=db(Path(sys.argv[1]).resolve())
cur=db(Path(sys.argv[2]).resolve())
def ids(c):
 return {cid:set() for cid, in c.execute('select openai_id from conversations')}
def mids(c):
 d=ids(c)
 for cid,mid in c.execute('select c.openai_id,m.openai_id from messages m join conversations c on c.id=m.conversation_id'):
  d[cid].add(mid)
 return d
a,b=mids(old),mids(cur)
print('cohorts',len(a),len(b),'new',len(b.keys()-a.keys()),'removed',len(a.keys()-b.keys()),'changed existing',sum(bool(b[k]-a[k]) for k in a.keys()&b.keys()),'new msgs existing',sum(len(b[k]-a[k]) for k in a.keys()&b.keys()),'new chat msgs',sum(len(b[k]) for k in b.keys()-a.keys()),'missing msgs',sum(len(a[k]-b[k]) for k in a.keys()&b.keys()))
patterns={
 'heading':r'(?m)^ {0,3}#{1,6}\s',
 'list':r'(?m)^\s*(?:[-*+] |\d+[.)] )',
 'table':r'(?m)^.*\|.*\n\s*\|?\s*:?-{3,}',
 'fence':r'(?m)^\s*(?:\x60{3}|~{3})',
 'inline_code':r'\x60[^\x60\n]+\x60',
 'math':r'\\[\[(]|\$\$|(?<!\$)\$[^$\n]+\$',
 'link':r'\[[^\]\n]+\]\(https?://',
 'image_md':r'!\[[^\]\n]*\]\(',
 'citation_pua':r'\ue200(?:file)?cite',
 'citation_bracket':r'【\d+†L',
 'file_token':r'\{\{file:',
 **{t:r'<'+t+r'(?:\s|>)' for t in ['card','grid','caption','Cite']},
 'other_tag':r'<[A-Za-z][\w.-]*(?:\s[^<>]*|/?)>'
}
patterns={k:re.compile(v) for k,v in patterns.items()}
out={}
for label,c in [('baseline',old),('current_new_chat',cur),('current_added_existing',cur)]:
 counts=collections.Counter(); types=collections.Counter(); metas=collections.Counter(); examples={}; n=0
 for cid,mid,role,ct,content,meta in c.execute('select c.openai_id,m.openai_id,m.author_role,m.content_type,m.content,m.metadata from messages m join conversations c on c.id=m.conversation_id'):
  if label=='current_new_chat' and cid in a: continue
  if label=='current_added_existing' and (cid not in a or mid in a[cid]): continue
  n+=1; types[ct]+=1
  try: md=json.loads(meta or '{}')
  except (ValueError,TypeError): md={}
  if isinstance(md,dict): metas.update(md.keys())
  if role!='assistant' or not content: continue
  for k,pat in patterns.items():
   if pat.search(content):
    counts[k]+=1
    examples.setdefault(k,{'conversation_id':cid,'message_id':mid,'type':ct})
 out[label]={'messages':n,'types':dict(types),'metadata_keys':dict(metas.most_common(20)),'assistant_messages_matching':dict(counts),'examples':examples}
print(json.dumps(out,indent=2))
