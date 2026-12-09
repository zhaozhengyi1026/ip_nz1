// Production UI inspection in a new disposable profile; never enters answers.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium}=require('../Temp/fresh-ui-browser-tests/node_modules/playwright');
(async()=>{
 const [input,output,countText]=process.argv.slice(2),count=Number(countText);
 if(!input||!output||!Number.isInteger(count)||count<1)throw Error('Usage: node script <index.html> <new Temp output> <expected images>');
 const root=path.resolve(output);if(!root.startsWith(path.resolve('Temp')+path.sep)||fs.existsSync(root))throw Error('new project Temp output required');
 fs.mkdirSync(root,{recursive:true});
 const browser=await chromium.launchPersistentContext(path.join(root,'profile'),{headless:true,executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',viewport:{width:1440,height:1000}});
 try{
  const page=await browser.newPage(),errors=[];page.on('pageerror',e=>errors.push(String(e)));
  await page.goto(pathToFileURL(path.resolve(input)).href);
  assert.equal(await page.locator('#jump option').count(),count);
  assert.equal(await page.locator('#conditions').isVisible(),true);
  assert.equal(await page.locator('#lock').count(),0);
  assert.equal(await page.locator('header #exportJson,header #exportCsv,header #backup,header #restore').count(),4);
  const images=await page.evaluate(async()=>await Promise.all(DATA.items.map(item=>new Promise(resolve=>{const i=new Image();i.onload=()=>resolve(i.naturalWidth>0);i.onerror=()=>resolve(false);i.src=item.image;}))));
  assert.equal(images.length,count);assert.ok(images.every(Boolean));
  for(const [name,width,height] of [['desktop',1440,1000],['mobile',390,844]]){
   await page.setViewportSize({width,height});
   const image=await page.locator('.image-stage').boundingBox(),prompt=await page.locator('.prompt-card').boundingBox();assert.ok(prompt.y>=image.y+image.height-1);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
   await page.screenshot({path:path.join(root,name+'.png'),fullPage:true});
  }
  await page.locator('#jump').selectOption({value:String(count-1)});await page.reload();assert.equal(await page.locator('#jump').inputValue(),String(count-1));
  await page.locator('#language').click();assert.equal(await page.locator('#translation').isVisible(),false);
  await page.locator('#language').click();assert.equal(await page.locator('#translation').isVisible(),true);
  assert.equal(await page.locator('input:checked').count(),0);
  assert.equal(await page.evaluate(()=>Object.values(state.rows).filter(complete).length),0);
  assert.deepEqual(errors,[]);
  const receipt={scope:'production_ui_readonly_not_human_review',passed:true,images_loaded:count,answers_created:0,checks:['immediate atomic questions','prompt below image','export backup in header','desktop mobile no overflow','refresh navigation','bilingual toggle'],errors};
  fs.writeFileSync(path.join(root,'verification.json'),JSON.stringify(receipt,null,2));console.log(JSON.stringify(receipt));
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
