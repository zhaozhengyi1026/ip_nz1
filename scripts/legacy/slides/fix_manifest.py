"""Historical slide repair utility; not part of the research pipeline."""
import json
p = r'D:\HKUST\ip_nz1\human_on_demand_defense\editable_runs\20260918-115323-slide_01\pages\page_007\manifest.json'
with open(p, encoding='utf-8') as f: j=json.load(f)
j['text_inventory']=[]
with open(p,'w',encoding='utf-8') as f: json.dump(j,f,separators=(',',':'))
