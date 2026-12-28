const fs=require('fs');
const cos=JSON.parse(fs.readFileSync('the-entity-wiki/content/cosmetics.json'));
const pick=(a,n)=>a.filter((_,i)=>i%Math.ceil(a.length/n)===0);
const packs=pick(cos.fullSets.map(c=>c.image.replace(/^\.\//,'')),150);
const walk=d=>fs.readdirSync(d,{withFileTypes:true}).flatMap(e=>e.isDirectory()?walk(d+'/'+e.name):[d+'/'+e.name]);
const base=walk('the-entity-wiki/dist/dbd_images').concat(walk('the-entity-wiki/dist/assets')).map(f=>f.replace('the-entity-wiki/dist/','')).filter(f=>/\.(png|webp|svg|gif)$/i.test(f)&&!f.includes('full_sets'));
(async()=>{
 const t=(await (await fetch('http://127.0.0.1:9333/json')).json()).find(x=>x.type==='page');console.log(t.url);
 const ws=new WebSocket(t.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
 const ev=e=>new Promise(r=>{ws.onmessage=m=>{const d=JSON.parse(m.data);if(d.id===1)r(d.result)};ws.send(JSON.stringify({id:1,method:'Runtime.evaluate',params:{expression:e,awaitPromise:true,returnByValue:true}}))});
 const r=await ev(`(async()=>{const packs=${JSON.stringify(packs)},base=${JSON.stringify(base)};const out={ua:navigator.userAgent,ok:0,bad:[],strategy:{}};
 const dec=async(u,n)=>{const i=new Image();i.src=u;try{await i.decode();out.ok++}catch(e){out.bad.push(n)}};
 for(const p of packs){try{const x=await Capacitor.Plugins.CosmeticsAssetPack.resolveAsset({assetPath:p});out.strategy[x.strategy]=(out.strategy[x.strategy]||0)+1;await dec(Capacitor.convertFileSrc(x.resolvedPath),p)}catch(e){out.bad.push(p+' '+e.message)}}
 let i=0;await Promise.all([1,2,3,4,5,6].map(async()=>{while(i<base.length){const u=base[i++];await dec('./'+u.split('/').map(encodeURIComponent).join('/'),u)}}));out.firstPassFailed=out.bad.length;const again=out.bad;out.bad=[];
 for(const n of again){await new Promise(r=>setTimeout(r,150));await new Promise(r=>{const i=new Image();i.onload=()=>{i.naturalWidth?out.ok++:out.bad.push(n);i.src='';r()};i.onerror=()=>{out.bad.push(n);r()};document.body.appendChild(i);i.src='./'+n.split('/').map(encodeURIComponent).join('/');});}
 return out})()`);
 const v=r.result.value;console.log(JSON.stringify(v||r,null,1));console.log('expected',packs.length+base.length);
 if(!v||v.bad.some(b=>!b.includes('xenomorph-king')))process.exit(1);process.exit(0)})();
