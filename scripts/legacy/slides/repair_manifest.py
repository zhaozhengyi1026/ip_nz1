"""Historical slide repair utility; not part of the research pipeline."""
import json
import re
p=r'D:\HKUST\ip_nz1\human_on_demand_defense\editable_runs\20260918-115323-slide_01\pages\page_005\manifest.json'
s=open(p,encoding='utf-8').read()
s=re.sub(r'Calibrated scores.*?Prompt-only questions', 'Atomic assessment","Prompt-only questions', s, count=1)
s=s.replace('{"id":"prompt_illustration","role":"foreground","description":"Small stacked prompt/image paper illustration in left card"},','')
s=s.replace('"Calibrated scores s1 s2\\\",\\\"q = (s1 + s2) / 2\\\",\\\"d = |s1 - s2|\\\",Atomic assessment"','"Atomic assessment"')
s=s.replace('"source_type":"generated_asset_sheet"','"source_type":"asset_sheet_split"')
s=re.sub(r'\{"id":"scores".*?\},\{"id":"formula1"', '{"id":"scores","text":"Calibrated scores s1, s2","box_px":[632,320,160,82],"font_size":16,"font":"Arial","color":"#111D3A","align":"center","valign":"middle"},{"id":"formula1"', s, count=1)
s=re.sub(r'\{"id":"formula1".*?\},\{"id":"ahead"', '{"id":"formula1","text":"q = (s1 + s2) / 2\\nd = |s1 - s2|","box_px":[856,315,220,90],"font_size":16,"font":"Cambria Math","italic":true,"color":"#111D3A","align":"center","valign":"middle"},{"id":"ahead"', s, count=1)
s=re.sub(r',"images":\[\{"id":"prompt_illustration".*?\],"tables"', ',"images":[],"tables"', s, count=1)
s=re.sub(r',"asset_provenance":\[\{.*?\}\],"strategy"', ',"asset_provenance":[],"strategy"', s, count=1)
s=s.replace('Public prompt鈥揬nimage pairs','Prompt pairs').replace('Discrepancy c = |q 鈭?g(a)|','Discrepancy')
s=s.replace('/ 2\nd =','/ 2\\nd =')
s=s.replace('Calibrated\\nscores s�? s�?,"box_px','Calibrated scores s1 s2\\",\"box_px')
s=s.replace('q = (s�?+ s�? / 2','q = (s1 + s2) / 2')
s=s.replace('d = |s�?�?s�?','d = |s1 - s2|')
open(p,'w',encoding='utf-8',newline='').write(s)
json.load(open(p,encoding='utf-8'))
print('ok')
