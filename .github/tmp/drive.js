const {execFileSync,execSync}=require('child_process');const fs=require('fs');
const PKG='com.theentity.wiki';fs.mkdirSync('/tmp/shots',{recursive:true});
const sh=(...a)=>execFileSync('adb',['shell',...a],{encoding:'utf8',maxBuffer:1e9}).trim();
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
let fails=0;const check=(ok,msg)=>{console.log((ok?'PASS ':'FAIL ')+msg);if(!ok)fails++};
const shot=n=>fs.writeFileSync(`/tmp/shots/${n}.png`,execFileSync('adb',['exec-out','screencap','-p'],{maxBuffer:1e9}));
const front=()=>/com\.theentity\.wiki\/\.MainActivity/.test(sh('dumpsys activity activities | grep -E "ResumedActivity"'));
let ws,seq=0;
async function connect(){for(let i=0;i<60;i++){try{const pid=sh('pidof',PKG);execSync(`adb forward tcp:9333 localabstract:webview_devtools_remote_${pid}`);
 const t=(await(await fetch('http://127.0.0.1:9333/json')).json()).find(x=>x.type==='page');ws=new WebSocket(t.webSocketDebuggerUrl);await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j});
 if(await ev(`!!document.querySelector('[data-smoke-ready]')`))return}catch(e){}await sleep(1000)}shot('no-connect');throw new Error('app not ready')}
const ev=e=>new Promise((r,j)=>{const id=++seq;const to=setTimeout(()=>j(new Error('eval timeout')),90000);const h=m=>{const d=JSON.parse(m.data);if(d.id===id){clearTimeout(to);ws.removeEventListener('message',h);d.result?.exceptionDetails?j(new Error(d.result.exceptionDetails.exception?.description||'js error')):r(d.result.result.value)}};ws.addEventListener('message',h);ws.send(JSON.stringify({id,method:'Runtime.evaluate',params:{expression:e,awaitPromise:true,returnByValue:true}}))});
const launch=async()=>{sh('am','start','-W','-n',PKG+'/.MainActivity');await connect();await sleep(1500)};
const link=async q=>{sh(`am start -a android.intent.action.VIEW -d 'com.theentity.wiki://open?${q}' ${PKG}`);await sleep(2500)};
const back=async()=>{sh('input','keyevent','4');await sleep(1500)};
const view=()=>ev(`document.querySelector('[data-smoke-ready]').dataset.smokeView`);
const profile=()=>ev(`document.querySelector('[data-smoke-profile]')?.dataset.smokeProfile||''`);
const dialog=()=>ev(`document.querySelector('[role="alertdialog"]')?.innerText||''`);
const tap=async re=>{for(let i=0;i<10;i++){sh('uiautomator','dump','/sdcard/u.xml');const x=sh('cat','/sdcard/u.xml');const n=[...x.matchAll(/<node [^>]*>/g)].map(m=>m[0]).find(s=>re.test((s.match(/ text="([^"]*)"/)||[])[1]||''));
 if(n){const b=n.match(/bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"/).slice(1).map(Number);sh('input','tap',''+((b[0]+b[2])>>1),''+((b[1]+b[3])>>1));return true}await sleep(1000)}return false};
const db=JSON.parse(fs.readFileSync('the-entity-wiki/content/database.json'));const cos=JSON.parse(fs.readFileSync('the-entity-wiki/content/cosmetics.json'));
const [A,B]=db.killers;
const install=()=>console.log(execSync('java -jar /tmp/apps/bt.jar install-apks --apks=/tmp/apps/new.apks 2>&1',{encoding:'utf8'}).slice(-300));
(async()=>{
 console.log('Android',sh('getprop','ro.build.version.release'),'WebView',(sh('dumpsys webviewupdate').match(/Current WebView package.*/)||[''])[0]);
 try{sh('cmd','connectivity','airplane-mode','enable')}catch(e){console.log('airplane mode not set')}
 sh('logcat','-c');
 // Upgrade from 5.35.0
 console.log(execSync('adb install /tmp/apps/old.apk',{encoding:'utf8'}));
 await launch();
 if(process.env.MODE==='oldapp'){await link('view=profile&characterId='+A.id);check(await profile()===A.id,'5.35.0 opens '+A.name);await link('view=profile&characterId='+B.id);check(await profile()===B.id,'5.35.0 opens '+B.name);await sleep(5000);check(front(),'5.35.0 still open');process.exit(fails?1:0)}
 await ev(`localStorage.setItem('dbd_builds_v1',JSON.stringify([{id:'b1',name:'My build',role:'Survivor',perks:[],tags:[]}]));localStorage.setItem('dbd_matches_v1',JSON.stringify([{id:'m1',role:'Survivor',result:'Escaped'}]));1`);
 await ev(`setTimeout(()=>location.reload(),50);1`);await sleep(6000);await connect();await sleep(2000);
 check(JSON.parse(await ev(`localStorage.getItem('dbd_builds_v1')`)).length===1,'5.35.0 holds one build and one match');
 console.log('5.35.0 settings',(await ev(`localStorage.getItem('dbd_settings_v1')`)||'').slice(0,300));
 sh('input','keyevent','3');await sleep(3000);sh('am','force-stop',PKG);
 install();await launch();shot('upgraded');
 check(/versionCode=51 /.test(sh('dumpsys package '+PKG)),'version code 51 installed over 49');
 check(await ev('META.appVersion')==='5.36.1','app says 5.36.1');
 check(JSON.parse(await ev(`localStorage.getItem('dbd_builds_v1')`))[0]?.id==='b1','build kept after upgrade');
 check(JSON.parse(await ev(`localStorage.getItem('dbd_matches_v1')`))[0]?.id==='m1','match kept after upgrade');
 const s=JSON.parse(await ev(`localStorage.getItem('dbd_settings_v1')`));check(s.settingsVersion===2,'settings moved to version 2');
 check(!(await dialog()),'no notice after upgrade');
 // Fresh install
 sh('am','force-stop',PKG);execSync('adb uninstall '+PKG);install();await launch();shot('first-launch');
 check(await view()==='home','first launch opens Home');check(!(await dialog()),'no notice on first launch');
 // Android's Back button
 await link('view=profile&characterId='+A.id);check(await profile()===A.id,'link opens '+A.name);
 await link('view=profile&characterId='+B.id);check(await profile()===B.id,'link opens '+B.name);
 await back();check(await profile()===A.id,'Back returns to the first character');
 await back();check(await view()==='home'&&front(),'Back returns to Home');
 await link('view=killers');await link('view=settings');shot('settings');
 await ev(`document.querySelector('main button[aria-label="Back"]').click();1`);await sleep(800);check(await view()==='killers','on-screen arrow returns to Killers');
 await back();check(await view()==='home','Back does not reopen Settings');
 await link('view=buildLab');await ev(`document.querySelector('button[title="Controls & Tips"]').click();1`);await sleep(800);await back();
 check(await view()==='buildLab'&&!(await ev(`[...document.querySelectorAll('button')].some(b=>b.textContent.trim()==='Got it')`)),'Back closes the tips window first');
 await back();check(await view()==='home','Back returns to Home again');
 // Map drawings
 for(const [n,by] of [['Hartshorne Mall','diesermerlin'],['Fallen Refuge','Lethia'],['Disturbed Ward','Lethia'],["Freddy Fazbear's Pizza",'Lethia']]){const m=db.maps.find(x=>x.name===n);await link('view=map&mapId='+m.id);
  const r=await ev(`(()=>{const i=[...document.images].find(i=>i.src.includes('map_layouts_hens'));return (i?.naturalWidth||0)+' '+(i?.src.split('/').pop())+' '+(document.querySelector('main')||document.body).innerText.includes('Drawing by ${by}')})()`);
  check(/^[1-9]\d+ .+-[0-9a-f]{12}\.webp true$/.test(r),n+' drawing and credit: '+r);await back()}
 check(await view()==='home','Back from the maps returns to Home');
 // Backup file
 await link('view=settings');
 await ev(`[...document.querySelectorAll('button')].find(b=>b.textContent.trim()==='Download Backup File').click();1`);await sleep(4000);shot('backup');
 check(await tap(/^save$/i),'Android save screen opens');await sleep(4000);
 check(/Backup file saved/.test(await dialog()),'app confirms the backup file');shot('backup-done');
 const f=sh('ls /sdcard/Download /sdcard/Documents 2>/dev/null || true');check(/\.json/.test(f),'backup file is on the phone: '+f.replace(/\s+/g,' '));
 await back();if(await dialog())await ev(`[...document.querySelectorAll('[role="alertdialog"] button')].pop().click();1`);
 // Images
 const pick=(a,n)=>a.filter((_,i)=>i%Math.ceil(a.length/n)===0);const packs=pick(cos.fullSets.map(c=>c.image.replace(/^\.\//,'')),150);
 const r=await ev(`(async()=>{const o={ok:0,bad:[]};for(const p of ${JSON.stringify(packs)}){try{const x=await Capacitor.Plugins.CosmeticsAssetPack.resolveAsset({assetPath:p});const i=new Image();i.src=Capacitor.convertFileSrc(x.resolvedPath);await i.decode();o.ok++}catch(e){o.bad.push(p+' '+e.message)}}return o})()`);
 check(!r.bad.length,`cosmetic images load: ${r.ok}/${packs.length} ${r.bad.slice(0,3)}`);
 for(let i=0;i<8&&await view()!=='home';i++)await back();
 check(await view()==='home','Back reaches Home');shot('home');
 ws.close();await back();await sleep(1500);check(!front(),'Back on Home leaves the app');
 await launch();check(await view()==='home','app opens again');
 const log=sh('logcat -d -b crash');check(!log.includes(PKG),'no crash in the log');if(log.includes(PKG))console.log(log.slice(0,4000));
 console.log(fails?fails+' FAILED':'ALL PASSED');process.exit(fails?1:0)
})().catch(e=>{try{shot('error')}catch(_){}console.log('ERROR',e);try{console.log(sh('logcat -d -b crash').slice(0,3000))}catch(_){}process.exit(1)});
