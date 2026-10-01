#!/usr/bin/env python3
"""Build a self-contained local UI for blinded exploratory case review."""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
from pathlib import Path


CATEGORIES = [
    "no_clear_failure",
    "count_or_cardinality", "attribute_binding", "spatial_relation",
    "action_or_interaction", "negation_or_exclusion", "text_or_symbol",
    "fine_grained_entity", "global_scene", "style_or_rendering",
    "prompt_ambiguity", "other",
]

CATEGORY_LABELS = {
    "no_clear_failure": "no clear failure (the image reasonably satisfies the prompt)",
    "count_or_cardinality": "count or cardinality (wrong number of entities or repeated objects)",
    "attribute_binding": "attribute binding (an attribute is attached to the wrong entity)",
    "spatial_relation": "spatial relation (relative position, containment, or direction is wrong)",
    "action_or_interaction": "action or interaction (a requested action or interaction is absent or wrong)",
    "negation_or_exclusion": "negation or exclusion (forbidden content appears or requested absence fails)",
    "text_or_symbol": "text or symbol (rendered text, number, logo, sign, or symbol is wrong)",
    "fine_grained_entity": "fine grained entity (species, subtype, identity, or part is wrong)",
    "global_scene": "global scene (the broad scene or main subject mismatches the prompt)",
    "style_or_rendering": "style or rendering (requested medium, style, lighting, or rendering fails)",
    "prompt_ambiguity": "prompt ambiguity (the prompt reasonably admits the produced interpretation)",
    "other": "other (none of the listed categories fits; explain in the note)",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(review_path: Path, image_root: Path, output_path: Path) -> dict:
    if "hidden_labels" not in output_path.name:
        raise ValueError("review UI filename must contain hidden_labels")
    with review_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or any(not row.get("sample_id") for row in rows):
        raise ValueError("review manifest is empty or invalid")
    cases = []
    for row in rows:
        image_path = (image_root / row["image_path"]).resolve()
        if not image_path.is_file():
            raise ValueError(f"missing review image: {image_path}")
        cases.append({**row, "image_uri": image_path.as_uri()})
    payload = json.dumps(cases, ensure_ascii=False).replace("</", "<\\/")
    category_options = "".join(
        f'<option value="{html.escape(value)}">{html.escape(CATEGORY_LABELS[value])}</option>'
        for value in CATEGORIES
    )
    secondary = "".join(
        f'<label><input type="checkbox" name="secondary" value="{html.escape(value)}">'
        f'<span>{html.escape(CATEGORY_LABELS[value])}</span></label>'
        for value in CATEGORIES if value != "no_clear_failure"
    )
    document = TEMPLATE.replace("__CASES__", payload).replace("__PRIMARY__", category_options).replace("__SECONDARY__", secondary)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(document, encoding="utf-8")
    return {"schema_version": 1, "purpose": "local_blinded_failure_review_ui",
            "contains_row_level_labels": True, "case_count": len(cases),
            "source_sha256": sha256(review_path), "output_sha256": sha256(output_path)}


TEMPLATE = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>T2I Audit / Sealed Review</title>
<style>
:root{--ink:#172733;--paper:#e7edf0;--panel:#f7fafb;--muted:#60727e;--line:#a8b6bd;--cyan:#007f86;--amber:#b66c16;--red:#a94438;--shadow:0 18px 50px #17273320}*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.45 "Segoe UI",Arial,sans-serif}button,select,textarea,input{font:inherit}.shell{min-height:100vh;display:grid;grid-template-rows:auto 1fr}.topbar{display:grid;grid-template-columns:1fr auto auto;gap:24px;align-items:end;padding:18px 28px;border-bottom:1px solid var(--line);background:#dbe4e8}.mark{font:800 12px/1 Consolas,monospace;letter-spacing:.16em;text-transform:uppercase}.title{font:750 clamp(22px,3vw,38px)/1 "Arial Narrow","Segoe UI",sans-serif;letter-spacing:-.035em;margin-top:8px}.meter{width:min(28vw,340px)}.meter-row{display:flex;justify-content:space-between;font:12px Consolas,monospace;margin-bottom:7px}.track{height:7px;background:#bdc9ce}.fill{height:100%;background:var(--cyan);width:0}.actions{display:flex;gap:8px}.btn{border:1px solid var(--ink);background:transparent;padding:9px 12px;font-weight:700;cursor:pointer}.btn:hover,.btn:focus-visible{background:var(--ink);color:white;outline:3px solid #007f8640;outline-offset:2px}.desk{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(360px,.85fr);gap:18px;padding:18px;min-height:0}.evidence,.form{background:var(--panel);border:1px solid var(--line);box-shadow:var(--shadow);min-width:0}.evidence{display:grid;grid-template-rows:auto minmax(340px,1fr) auto}.casehead{display:flex;justify-content:space-between;padding:14px 16px;border-bottom:1px solid var(--line);font:12px Consolas,monospace;text-transform:uppercase;letter-spacing:.08em}.imagewell{position:relative;display:grid;place-items:center;background:#24343e;overflow:hidden}.imagewell img{display:block;max-width:100%;max-height:64vh;object-fit:contain}.prompt{padding:17px 20px 20px;border-top:4px solid var(--cyan);font:650 18px/1.4 Georgia,serif}.prompt:before{content:"PROMPT";display:block;color:var(--cyan);font:700 10px Consolas,monospace;letter-spacing:.18em;margin-bottom:6px}.form{padding:18px 20px;overflow:auto;max-height:calc(100vh - 112px)}fieldset{border:0;padding:0;margin:0 0 18px}legend,.label{display:block;font:750 16px/1.35 "Segoe UI","Microsoft YaHei",Arial,sans-serif;letter-spacing:0;text-transform:none;margin-bottom:10px;color:var(--ink)}.required:after{content:" / required";color:var(--red);font-size:11px;font-weight:650}select,textarea{width:100%;border:1px solid var(--line);background:white;padding:10px;color:var(--ink)}select,.tri span,.checks span{font-size:14px;line-height:1.4}textarea{resize:vertical;min-height:76px}.tri{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}.tri label,.checks label{position:relative}.tri input,.checks input{position:absolute;opacity:0}.tri span,.checks span{display:block;border:1px solid var(--line);padding:8px;text-align:center;cursor:pointer}.tri input:checked+span,.checks input:checked+span{border-color:var(--cyan);background:#007f8612;color:#005e64;font-weight:700}.checks{display:grid;grid-template-columns:1fr 1fr;gap:5px}.checks span{text-align:left}.seal{position:relative;margin:22px -20px 16px;padding:24px 20px;background:repeating-linear-gradient(-45deg,#d8bd92 0 9px,#e8d7bd 9px 18px);border-block:1px solid #ad7a39}.seal:before{content:"BLIND REVIEW SEAL";display:block;font:900 12px Consolas,monospace;letter-spacing:.18em;color:#77460d;margin-bottom:9px}.reveal{width:100%;border:2px solid #75450d;background:#fff8ea;padding:13px;font-weight:850;cursor:pointer}.reveal:disabled{opacity:.45;cursor:not-allowed}.evidence-panel{display:none;border:1px solid var(--amber);background:#fff8ea;padding:13px;margin-bottom:16px}.evidence-panel.open{display:block}.scoregrid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.score{border-left:3px solid var(--amber);padding-left:8px}.score b{display:block;font:18px Consolas,monospace}.score small{color:var(--muted)}.next{width:100%;border:0;background:var(--ink);color:white;padding:14px;font-weight:850;cursor:pointer}.status{min-height:22px;color:var(--red);font-weight:650;margin:8px 0}.done{padding:60px;text-align:center}.done h2{font:800 40px "Arial Narrow",sans-serif}@media(max-width:900px){.topbar{grid-template-columns:1fr}.meter{width:100%}.desk{grid-template-columns:1fr}.form{max-height:none}.imagewell img{max-height:55vh}}@media(prefers-reduced-motion:no-preference){.evidence-panel.open{animation:open .25s ease-out}@keyframes open{from{opacity:0;transform:translateY(-6px)}}}
</style></head><body><div class="shell"><header class="topbar"><div><div class="mark">Evaluator forensics / sealed pass</div><div class="title">Look first. Explain scores second.</div></div><div class="meter"><div class="meter-row"><span id="count">Case 1 / 64</span><span id="saved">0 sealed</span></div><div class="track"><div class="fill" id="fill"></div></div></div><div class="actions"><button class="btn" id="download">Export CSV</button><button class="btn" id="reset">Reset</button></div></header><main class="desk" id="desk"><section class="evidence"><div class="casehead"><span id="casecode"></span><span id="pool"></span></div><div class="imagewell"><img id="image" alt="T2I audit case"></div><div class="prompt" id="prompt"></div></section><section class="form"><fieldset><label class="label required" for="reviewer">Reviewer ID</label><input id="reviewer" style="width:100%;padding:9px;border:1px solid var(--line)"></fieldset><fieldset><label class="label required" for="primary">Primary failure</label><select id="primary"><option value="">Choose one…</option>__PRIMARY__</select></fieldset><fieldset><legend>Secondary signals</legend><div class="checks">__SECONDARY__</div></fieldset><fieldset><legend class="required">Severity</legend><div class="tri" data-name="severity"><label><input type="radio" name="severity" value="minor"><span>Minor</span></label><label><input type="radio" name="severity" value="material"><span>Material</span></label><label><input type="radio" name="severity" value="catastrophic"><span>Catastrophic</span></label></div></fieldset><fieldset><legend class="required">Locality</legend><div class="tri"><label><input type="radio" name="locality" value="local"><span>Local</span></label><label><input type="radio" name="locality" value="distributed"><span>Distributed</span></label><label><input type="radio" name="locality" value="global"><span>Global</span></label></div></fieldset><fieldset><legend class="required">Pixel-verifiable</legend><div class="tri"><label><input type="radio" name="pixel" value="yes"><span>Yes</span></label><label><input type="radio" name="pixel" value="uncertain"><span>Uncertain</span></label><label><input type="radio" name="pixel" value="no"><span>No</span></label></div></fieldset><fieldset><label class="label" for="blindnote">Visual note — scores still sealed</label><textarea id="blindnote" placeholder="Describe only what the image and prompt show."></textarea></fieldset><div class="seal" id="seal"><button class="reveal" id="reveal">Seal visual judgment & reveal evidence</button></div><div class="evidence-panel" id="evidencePanel"><div class="scoregrid"><div class="score"><b id="s1"></b><small>Judge 1</small></div><div class="score"><b id="s2"></b><small>Judge 2</small></div><div class="score"><b id="human"></b><small>Human</small></div></div><p id="mechanism"></p><label class="label" for="revealednote">Mechanistic note</label><textarea id="revealednote"></textarea></div><div class="status" id="status"></div><button class="next" id="next" disabled>Save case & continue →</button></section></main></div><script>
const CASES=__CASES__; const KEY='t2i-failure-review-'+CASES.length; let state=JSON.parse(localStorage.getItem(KEY)||'{}'); let i=CASES.findIndex(c=>!state[c.sample_id]);if(i<0)i=CASES.length; let revealed=false; const $=id=>document.getElementById(id); const val=n=>document.querySelector('input[name="'+n+'"]:checked')?.value||'';
function pct(x){return Number(x).toFixed(3)} function selectedSecondary(){return [...document.querySelectorAll('input[name="secondary"]:checked')].map(x=>x.value)}
function render(){if(i>=CASES.length){$('desk').innerHTML='<div class="done"><h2>Review sealed.</h2><p>Export the CSV and retain it as a row-level private artifact.</p><button class="btn" onclick="download()">Export CSV</button></div>';return} let c=CASES[i];revealed=false;$('casecode').textContent='Case '+String(i+1).padStart(2,'0');$('pool').textContent='Blind pass';$('image').src=c.image_uri;$('prompt').textContent=c.prompt;$('count').textContent=`Case ${i+1} / ${CASES.length}`;$('saved').textContent=Object.keys(state).length+' sealed';$('fill').style.width=(Object.keys(state).length/CASES.length*100)+'%'; document.querySelectorAll('input[type=radio],input[type=checkbox]').forEach(x=>x.checked=false);$('primary').value='';$('blindnote').value='';$('revealednote').value='';$('reviewer').value=localStorage.getItem(KEY+'-reviewer')||'';$('evidencePanel').classList.remove('open');$('seal').style.display='block';$('next').disabled=true;$('status').textContent='';}
function required(){return $('reviewer').value.trim()&&$('primary').value&&val('severity')&&val('locality')&&val('pixel')}
function setNoFailureMode(){let active=$('primary').value==='no_clear_failure';document.querySelectorAll('input[name="secondary"]').forEach(x=>{let duplicate=x.value===$('primary').value;x.checked=duplicate?false:x.checked;x.disabled=active||duplicate;x.parentElement.style.display=duplicate?'none':''});for(let name of ['severity','locality','pixel']){document.querySelectorAll(`input[name="${name}"]`).forEach(x=>{x.checked=false;x.disabled=active;if(x.dataset.na)x.remove()});if(active){let hidden=document.createElement('input');hidden.type='radio';hidden.name=name;hidden.value='not_applicable';hidden.checked=true;hidden.dataset.na='1';hidden.hidden=true;document.querySelector(`input[name="${name}"]`).parentElement.appendChild(hidden)}}document.querySelectorAll('.checks,.tri').forEach(x=>x.style.opacity=active?'.45':'1')}
$('primary').onchange=setNoFailureMode;
let pixelHelp=document.createElement('p');pixelHelp.textContent='Pixel-verifiable means the error can be judged from the prompt and visible pixels alone, without external knowledge, hidden intent, or subjective preference.';pixelHelp.style.cssText='margin:7px 0 0;color:var(--muted);font-size:12px';document.querySelector('input[name="pixel"]').closest('fieldset').appendChild(pixelHelp);
let referenceCheck=document.createElement('fieldset');referenceCheck.innerHTML='<legend>Do you think the reference score is reasonable?</legend><div id="referenceQuestionable" class="tri"><label><input type="radio" name="referenceQuestionable" value="no"><span>Reasonable</span></label><label><input type="radio" name="referenceQuestionable" value="uncertain" checked><span>Uncertain</span></label><label><input type="radio" name="referenceQuestionable" value="yes"><span>Unreasonable</span></label></div><p style="color:var(--muted);font-size:12px">Choose Reasonable if the score matches what you see, Unreasonable if it clearly does not, or Uncertain if you cannot tell.</p>';$('mechanism').after(referenceCheck);document.head.insertAdjacentHTML('beforeend','<style>#referenceQuestionable input:checked+span{background:var(--ink);border-color:var(--ink);color:#fff;font-weight:800}</style>');let referenceControl=$('referenceQuestionable');Object.defineProperty(referenceControl,'value',{get(){return this.querySelector('input:checked')?.value||'uncertain'},set(value){let input=this.querySelector(`input[value="${value}"]`)||this.querySelector('input[value="uncertain"]');if(input)input.checked=true}});for(let row of Object.values(state))if(!row.reference_score_questionable)row.reference_score_questionable='uncertain';localStorage.setItem(KEY,JSON.stringify(state));
$('reveal').onclick=()=>{if(!required()){$('status').textContent='Complete reviewer ID, primary category, severity, locality, and verifiability first.';return} revealed=true;let c=CASES[i];localStorage.setItem(KEY+'-reviewer',$('reviewer').value.trim());$('s1').textContent=pct(c.judge_1_score);$('s2').textContent=pct(c.judge_2_score);$('human').textContent=pct(c.human_score_01);$('mechanism').textContent=`${c.stratum.replaceAll('_',' ')} · absolute error ${pct(c.absolute_error)} · ${c.generator}`;$('evidencePanel').classList.add('open');$('seal').style.display='none';$('next').disabled=false;$('status').textContent='';}
$('next').onclick=()=>{if(!revealed)return;let c=CASES[i];state[c.sample_id]={review_order:c.review_order,sample_id:c.sample_id,stratum:c.stratum,experiment_pool:c.experiment_pool,generator:c.generator,reviewer_id:$('reviewer').value.trim(),primary_category:$('primary').value,secondary_categories:selectedSecondary().join('|'),severity:val('severity'),locality:val('locality'),pixel_verifiable:val('pixel'),blind_visual_note:$('blindnote').value,revealed_mechanistic_note:$('revealednote').value,reference_score_questionable:$('referenceQuestionable').value};localStorage.setItem(KEY,JSON.stringify(state));i++;render()};
$('next').addEventListener('click',()=>setTimeout(()=>{$('referenceQuestionable').value='uncertain';setNoFailureMode();document.querySelector('.form').scrollTop=0},0));$('reset').addEventListener('click',()=>setTimeout(setNoFailureMode,0));
function csv(v){return '"'+String(v??'').replaceAll('"','""')+'"'} function download(){let rows=Object.values(state).sort((a,b)=>+a.review_order-+b.review_order);if(!rows.length)return;let h=Object.keys(rows[0]);let body=[h.join(','),...rows.map(r=>h.map(k=>csv(r[k])).join(','))].join('\r\n');let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([body],{type:'text/csv'}));a.download='failure_review_annotations_hidden_labels.csv';a.click();URL.revokeObjectURL(a.href)} $('download').onclick=download;$('reset').onclick=()=>{if(confirm('Delete all locally saved review answers?')){localStorage.removeItem(KEY);state={};i=0;render()}};render();
</script></body></html>'''


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--image-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args()
    result = build(args.review, args.image_root, args.output)
    args.receipt.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
