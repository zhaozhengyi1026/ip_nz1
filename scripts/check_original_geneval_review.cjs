// Synthetic persistence/export checks, then read-only validation of the real package.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium}=require('../Temp/fresh-ui-browser-tests/node_modules/playwright');
(async()=>{
 const [input,output,count='24']=process.argv.slice(2),root=path.resolve(output),expected=Number(count);
 assert.ok([24,72].includes(expected));
 if(!input||!output||!root.startsWith(path.resolve('Temp')+path.sep)||fs.existsSync(root))throw Error('new project Temp output required');
 fs.mkdirSync(root,{recursive:true});
 const html=fs.readFileSync(input,'utf8'),line=html.match(/^const DATA=(.*);$/m);assert.ok(line);
 const original=JSON.parse(line[1]),fixture=JSON.parse(JSON.stringify(original));
 fixture.data_origin='synthetic_test';fixture.review_set_sha256='f'.repeat(64);fixture.items=fixture.items.slice(0,2);
 fixture.items.forEach((x,i)=>{x.item_id='item-'+(i?'b':'a').repeat(24);x.image='data:image/svg+xml;base64,'+Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240"><rect width="240" height="240" fill="${i?'blue':'red'}"/></svg>`).toString('base64');});
 const fixturePath=path.join(root,'synthetic-fixture.html');fs.writeFileSync(fixturePath,html.replace(/^const DATA=.*;$/m,'const DATA='+JSON.stringify(fixture)+';'));
 const context=await chromium.launchPersistentContext(path.join(root,'profile'),{headless:true,executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',viewport:{width:1440,height:1000}});
 try{
  const page=await context.newPage(),errors=[];page.on('pageerror',e=>errors.push(String(e)));
  await page.goto(pathToFileURL(fixturePath).href);await page.locator('#reviewer').fill('SYNTHETIC_UI_TEST');
  await page.locator('input[value=yes]').check();await page.locator('#notes').fill('=合成测试，"引号"');await page.locator('#next').click();
  await page.locator('input[value=uncertain]').check();await page.reload();assert.equal(await page.locator('input[value=uncertain]').isChecked(),true);
  assert.match(await page.locator('#progress').innerText(),/2 \/ 2/);
  async function download(button,name){const event=page.waitForEvent('download');await page.locator(button).click();const file=await event;const target=path.join(root,name);await file.saveAs(target);return target;}
  const backup=await download('#backup','synthetic-progress.json');
  const exported=JSON.parse(fs.readFileSync(await download('#exportJson','synthetic-annotations.json'),'utf8'));
  assert.equal(exported.data_origin,'synthetic_test');assert.equal(exported.reviews.length,2);assert.deepEqual(exported.reviews.map(r=>r.holistic_answer),['yes','uncertain']);
  assert.equal(exported.reviews[0].visual_notes,'=合成测试，"引号"');
  const csv=fs.readFileSync(await download('#exportCsv','synthetic-annotations.csv'),'utf8');assert.match(csv,/holistic_answer/);assert.ok(csv.includes("'=合成测试"));
  page.once('dialog',d=>d.accept());await page.locator('#reset').click();assert.equal(await page.locator('input:checked').count(),0);
  await page.locator('#restoreFile').setInputFiles(backup);await page.waitForFunction(()=>Object.values(state.rows).filter(complete).length===2);
  const wrong=JSON.parse(fs.readFileSync(backup,'utf8'));wrong.state.review_set_sha256='0'.repeat(64);const wrongPath=path.join(root,'synthetic-wrong-backup.json');fs.writeFileSync(wrongPath,JSON.stringify(wrong));
  await page.locator('#restoreFile').setInputFiles(wrongPath);await page.waitForFunction(()=>document.getElementById('status').textContent.includes('不匹配'));
  assert.equal(await page.evaluate(()=>Object.values(state.rows).filter(complete).length),2);
  await page.goto(pathToFileURL(path.resolve(input)).href);
  assert.equal(original.items.length,expected);assert.equal(await page.locator('#jump option').count(),expected);assert.equal(await page.locator('#conditions').isVisible(),false);
  assert.equal(await page.locator('input[type=radio]').count(),3);
  assert.equal(await page.locator('header #exportJson,header #exportCsv,header #backup,header #restore').count(),4);
  const loaded=await page.evaluate(async()=>await Promise.all(DATA.items.map(x=>new Promise(resolve=>{const i=new Image();i.onload=()=>resolve(i.naturalWidth>0);i.onerror=()=>resolve(false);i.src=x.image;}))));assert.ok(loaded.every(Boolean));assert.equal(loaded.length,expected);
  for(const [name,width,height] of [['desktop',1440,1000],['mobile',390,844]]){
   await page.setViewportSize({width,height});const a=await page.locator('.image-stage').boundingBox(),b=await page.locator('.prompt-card').boundingBox();assert.ok(b.y>=a.y+a.height-1);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await page.screenshot({path:path.join(root,name+'.png'),fullPage:true});
  }
  await page.locator('#jump').selectOption({value:String(expected-1)});await page.reload();assert.equal(await page.locator('#jump').inputValue(),String(expected-1));
  await page.locator('#language').click();assert.equal(await page.locator('#translation').isVisible(),false);await page.locator('#language').click();assert.equal(await page.locator('#translation').isVisible(),true);
  assert.equal(await page.locator('input:checked').count(),0);assert.equal(await page.evaluate(()=>Object.values(state.rows).filter(complete).length),0);assert.deepEqual(errors,[]);
  const receipt={passed:true,images_loaded:expected,real_answers_created:0,synthetic_answers:2,synthetic_export_restore_validated:true,wrong_study_backup_rejected:true,desktop_mobile_verified:true,whole_only:true,errors};
  fs.writeFileSync(path.join(root,'verification.json'),JSON.stringify(receipt,null,2));console.log(JSON.stringify(receipt));
 }finally{await context.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
