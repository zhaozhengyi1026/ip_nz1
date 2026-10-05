// Offline reading preview. No venue-format or all-page visual-certification claim.
import {spawn} from 'node:child_process';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {resolve, join} from 'node:path';
import {pathToFileURL} from 'node:url';
import {createHash} from 'node:crypto';

const [htmlArgument, outputArgument] = process.argv.slice(2);
if (!htmlArgument || !outputArgument) throw Error('usage: node script html unique-output-directory');
const html = resolve(htmlArgument), output = resolve(outputArgument);
await mkdir(output); // Reject reusing a previous run/profile/output.
const profile = join(output, 'browser-profile');
const browser = spawn('C:/Program Files/Google/Chrome/Application/chrome.exe', [
  '--headless', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
  '--remote-debugging-port=0', '--remote-debugging-address=127.0.0.1',
  '--user-data-dir='+profile, 'about:blank'
], {stdio:'ignore', windowsHide:true, env:{...process.env,TEMP:output,TMP:output}});
let socket, send;
try {
  let port;
  for (let attempt=0; attempt<100; attempt++) {
    try {port=(await readFile(join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0]; break;} catch {}
    await new Promise(resolve=>setTimeout(resolve,100));
  }
  if (!port) throw Error('browser endpoint unavailable');
  const pages=await (await fetch('http://127.0.0.1:'+port+'/json/list')).json();
  socket=new WebSocket(pages.find(page=>page.type==='page').webSocketDebuggerUrl);
  await new Promise((resolve,reject)=>{socket.onopen=resolve; socket.onerror=reject;});
  const pending=new Map(); let next=1;
  socket.onmessage=event=>{
    const message=JSON.parse(event.data), request=pending.get(message.id);
    if (!request) return;
    pending.delete(message.id); clearTimeout(request.timer);
    message.error ? request.reject(Error(JSON.stringify(message.error))) : request.resolve(message.result);
  };
  send=(method,params={})=>new Promise((resolve,reject)=>{
    const id=next++, timer=setTimeout(()=>{pending.delete(id); reject(Error('CDP timeout '+method));},15000);
    pending.set(id,{resolve,reject,timer}); socket.send(JSON.stringify({id,method,params}));
  });
  await send('Page.enable');
  await send('Emulation.setDeviceMetricsOverride',{width:1400,height:1300,deviceScaleFactor:1,mobile:false});
  await send('Page.navigate',{url:pathToFileURL(html).href});
  let ready=false;
  for(let attempt=0; attempt<100; attempt++) {
    const state=await send('Runtime.evaluate',{expression:'document.readyState',returnByValue:true});
    if(state.result.value==='complete'){ready=true; break;}
    await new Promise(resolve=>setTimeout(resolve,100));
  }
  if(!ready) throw Error('document unavailable');
  const state=await send('Runtime.evaluate',{expression:`(async()=>{
    await document.fonts.ready; await Promise.all([...document.images].map(image=>image.decode()));
    return {headings:document.querySelectorAll('h1').length, math:document.querySelectorAll('math').length,
      decodedImages:[...document.images].map(image=>({width:image.naturalWidth,height:image.naturalHeight})),
      viewport:innerWidth, bodyWidth:document.body.scrollWidth};})()`,awaitPromise:true,returnByValue:true});
  if(state.exceptionDetails) throw Error(JSON.stringify(state.exceptionDetails));
  const pdf=await send('Page.printToPDF',{printBackground:true,paperWidth:8.2677,paperHeight:11.6929,
    marginTop:.6,marginBottom:.6,marginLeft:.6,marginRight:.6});
  const bytes=Buffer.from(pdf.data,'base64');
  await writeFile(join(output,'reading.pdf'),bytes,{flag:'wx'});
  const report={...state.result.value,htmlSha256:createHash('sha256').update(await readFile(html)).digest('hex'),
    pdfSha256:createHash('sha256').update(bytes).digest('hex'),readingPreviewOnly:true};
  await writeFile(join(output,'receipt.json'),JSON.stringify(report,null,2),{flag:'wx'});
  console.log(JSON.stringify(report));
} finally {
  if(send) try {await send('Browser.close');} catch {}
  if(socket) socket.close();
  if(browser.exitCode===null) browser.kill();
}
