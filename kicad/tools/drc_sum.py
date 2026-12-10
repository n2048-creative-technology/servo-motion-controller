import json,collections,sys
d=json.load(open(sys.argv[1] if len(sys.argv)>1 else 'drc.json'))
c=collections.Counter(v['type'] for v in d['violations']); print(dict(c),'| unconnected',len(d['unconnected_items']))
seen=set()
for v in d['violations']:
    if v['type'] in('silk_over_copper','silk_overlap','silk_edge_clearance'): continue
    k=(v['type'],tuple(sorted(i['description'][:45] for i in v['items'])))
    if k in seen: continue
    seen.add(k)
    if len(seen)<=14: print(' ',v['type'],v['description'][:80],'|',[i['description'][:45] for i in v['items']][:2])
for u in d['unconnected_items'][:10]: print('  UNC',[i['description'][:50] for i in u['items']])
