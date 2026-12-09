'use strict';
const DATA=/*__ORIGINAL_REVIEW_DATA__*/null;
const $=id=>document.getElementById(id),ANSWERS=['yes','no','uncertain'];
const TEXT={zh:{title:'图片核对',reviewerLabel:'审阅编号',reset:'重置',language:'English',promptLabel:'这张图应该画什么',whole:'整张图是否满足文字中的要求？',yes:'满足',no:'不满足',uncertain:'不确定',notesLabel:'备注（可不填）：哪里看不清、哪个词或规则拿不准。',prev:'上一张',next:'保存并下一张',reopen:'重新评这张',exportJson:'导出结果 JSON',exportCsv:'导出结果 CSV',backup:'备份未完成记录',restore:'恢复备份',backupHint:'可以分次完成。刷新会保留本浏览器进度；换路径、换电脑或清理浏览器前请先备份。请独立作答。',saved:'已保存到本浏览器。',storageError:'浏览器无法保存，请立即备份。',need:'请填写审阅编号并完成本图判断。',noRows:'尚无完成记录。',badBackup:'备份不匹配或无效，当前记录未改。',imported:'备份已恢复。',resetConfirm:'清空本包在本浏览器中的记录？请先备份。',reopenConfirm:'清空本张判断并重填？备注保留。',complete:'已完成'},en:{title:'Image review',reviewerLabel:'Reviewer ID',reset:'Reset',language:'中文',promptLabel:'What the picture should show',whole:'Does the image meet the requirements in the prompt?',yes:'Meets it',no:'Does not meet it',uncertain:'Uncertain',notesLabel:'Optional note: what is unclear or hard to judge.',prev:'Previous',next:'Save and next',reopen:'Review this image again',exportJson:'Export results JSON',exportCsv:'Export results CSV',backup:'Back up all progress',restore:'Restore backup',backupHint:'You can finish in multiple sessions. Refresh keeps this browser’s progress. Back up before moving files, changing computers or clearing the browser. Review independently.',saved:'Saved in this browser.',storageError:'Browser storage unavailable; back up now.',need:'Enter a reviewer ID and judge this image.',noRows:'No completed images yet.',badBackup:'Backup does not match or is invalid; current records are unchanged.',imported:'Backup restored.',resetConfirm:'Clear this package’s records in this browser? Back up first.',reopenConfirm:'Clear this image’s judgment? Notes are kept.',complete:'Completed'}};
const KEY='original-geneval-review-'+DATA.review_set_sha256;
const empty=()=>({schema_version:1,review_set_sha256:DATA.review_set_sha256,reviewer_id:'',index:0,language:'zh',rows:{}});
let state=empty(),storageGood=true;
function valid(s){
 if(!s||s.schema_version!==1||s.review_set_sha256!==DATA.review_set_sha256||!Number.isInteger(s.index)||s.index<0||s.index>=DATA.items.length||!['zh','en'].includes(s.language)||typeof s.reviewer_id!=='string'||s.reviewer_id.length>80||!s.rows||typeof s.rows!=='object'||Array.isArray(s.rows))throw Error('invalid state');
 const ids=new Set(DATA.items.map(x=>x.item_id));
 for(const [id,r] of Object.entries(s.rows))if(!ids.has(id)||!r||!(r.answer===null||ANSWERS.includes(r.answer))||typeof r.notes!=='string'||r.notes.length>10000||(r.answer!==null&&(typeof r.answered_at!=='string'||!Number.isFinite(Date.parse(r.answered_at)))))throw Error('invalid row');
 return s;
}
try{const raw=localStorage.getItem(KEY);if(raw)state=valid(JSON.parse(raw));}catch(e){storageGood=false;}
const w=()=>TEXT[state.language],current=()=>state.rows[DATA.items[state.index].item_id]??={answer:null,notes:'',answered_at:null};
const complete=r=>r&&ANSWERS.includes(r.answer);
function message(text){$('status').textContent=text;}
function save(){try{localStorage.setItem(KEY,JSON.stringify(state));storageGood=true;message(w().saved);}catch(e){storageGood=false;message(w().storageError);}}
function render(){
 const words=w(),item=DATA.items[state.index],r=current();document.documentElement.lang=state.language==='zh'?'zh-CN':'en';
 for(const id of ['title','reviewerLabel','reset','language','promptLabel','notesLabel','prev','next','reopen','exportJson','exportCsv','backup','restore','backupHint'])$(id).textContent=words[id];
 $('reviewer').value=state.reviewer_id;$('image').src=item.image;$('prompt').textContent=item.prompt_en;$('translation').textContent=item.prompt_zh;$('translation').hidden=state.language!=='zh';
 $('intro').textContent=DATA['instructions_'+state.language];$('conditions').hidden=true;$('synthetic').hidden=DATA.data_origin!=='synthetic_test';
 $('progress').textContent=`${state.index+1} / ${DATA.items.length} · ${words.complete} ${Object.values(state.rows).filter(complete).length} / ${DATA.items.length}`;
 const field=document.createElement('fieldset'),legend=document.createElement('legend'),choices=document.createElement('div');legend.textContent=words.whole;choices.className='answers';field.append(legend,choices);
 for(const answer of ANSWERS){const label=document.createElement('label'),input=document.createElement('input'),span=document.createElement('span');input.type='radio';input.name='whole';input.value=answer;input.checked=r.answer===answer;span.textContent=words[answer];input.onchange=()=>{r.answer=answer;r.answered_at=new Date().toISOString();save();render();};label.append(input,span);choices.append(label);}
 $('whole').replaceChildren(field);$('notes').value=r.notes;$('notes').maxLength=10000;$('prev').disabled=state.index===0;$('reopen').disabled=!complete(r);
 $('jump').replaceChildren(...DATA.items.map((x,i)=>{const o=document.createElement('option');o.value=i;o.textContent=`${i+1}${complete(state.rows[x.item_id])?' ✓':''}`;o.selected=i===state.index;return o;}));
 if(state.index===DATA.items.length-1)$('next').textContent=state.language==='zh'?'保存本张':'Save image';if(!storageGood)message(words.storageError);
}
function go(index){state.index=index;save();render();$('form').scrollTop=0;if(innerWidth<=760)$('form').scrollIntoView({block:'start',behavior:'instant'});}
$('reviewer').oninput=()=>{state.reviewer_id=$('reviewer').value;save();};$('notes').oninput=()=>{current().notes=$('notes').value;save();};
$('prev').onclick=()=>go(Math.max(0,state.index-1));$('jump').onchange=()=>go(Number($('jump').value));$('next').onclick=()=>{if(!state.reviewer_id.trim()||!complete(current())){message(w().need);return;}go(Math.min(DATA.items.length-1,state.index+1));};
$('language').onclick=()=>{state.language=state.language==='zh'?'en':'zh';save();render();};
$('reopen').onclick=()=>{if(!confirm(w().reopenConfirm))return;const r=current();r.answer=null;r.answered_at=null;save();render();};$('reset').onclick=()=>{if(!confirm(w().resetConfirm))return;state=empty();save();render();};
function download(name,content,type){const u=URL.createObjectURL(new Blob([content],{type})),a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);}
const exportName=suffix=>'geneval1-'+DATA.review_set_sha256.slice(0,12)+'-'+suffix;
function results(){
 if(!state.reviewer_id.trim())throw Error(w().need);
 const reviews=DATA.items.filter(x=>complete(state.rows[x.item_id])).map(x=>({item_id:x.item_id,image_sha256:x.image_sha256,judgment_complete:true,holistic_answer:state.rows[x.item_id].answer,visual_notes:state.rows[x.item_id].notes,answered_at:state.rows[x.item_id].answered_at}));
 if(!reviews.length)throw Error(w().noRows);
 return {schema_version:1,study_kind:DATA.study_kind,data_origin:DATA.data_origin,blind:true,review_set_sha256:DATA.review_set_sha256,protocol_sha256:DATA.protocol_sha256,review_protocol:'original_geneval_bridge_whole_only_v1',reviewer_id:state.reviewer_id.trim(),reviews};
}
$('exportJson').onclick=()=>{try{download(exportName('annotations.json'),JSON.stringify(results(),null,2),'application/json');}catch(e){message(e.message);}};
function cell(v){let s=String(v);if(/^[=+\-@\t\r\n]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';}
$('exportCsv').onclick=()=>{try{const out=results(),fields=['schema_version','study_kind','data_origin','blind','review_set_sha256','protocol_sha256','review_protocol','reviewer_id','item_id','image_sha256','judgment_complete','holistic_answer','visual_notes','answered_at'];const lines=[fields.join(',')];for(const row of out.reviews){const v={...out,...row};lines.push(fields.map(k=>cell(v[k])).join(','));}download(exportName('annotations.csv'),'\uFEFF'+lines.join('\r\n'),'text/csv;charset=utf-8');}catch(e){message(e.message);}};
$('backup').onclick=()=>download(exportName('progress.json'),JSON.stringify({kind:'original_geneval_progress_backup',state},null,2),'application/json');$('restore').onclick=()=>$('restoreFile').click();
$('restoreFile').onchange=async()=>{const file=$('restoreFile').files[0];if(!file)return;try{if(file.size>10000000)throw Error('oversize');const b=JSON.parse(await file.text());if(b.kind!=='original_geneval_progress_backup')throw Error('wrong kind');const candidate=valid(b.state);state=candidate;save();render();message(storageGood?w().imported:w().storageError);}catch(e){message(w().badBackup);}$('restoreFile').value='';};
render();
