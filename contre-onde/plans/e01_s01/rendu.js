// node rendu.js <dossier> [images séparées par des virgules] ; sans liste : les 2160 images
const{chromium}=require('playwright'),fs=require('fs'),path=require('path');(async()=>{const[,,out,ls]=process.argv;fs.mkdirSync(out,{recursive:true});
const fr=ls?ls.split(',').map(Number):[...Array(2160).keys()],b=await chromium.launch(),n=ls?1:4;
await Promise.all([...Array(n).keys()].map(async k=>{const p=await b.newPage({viewport:{width:1920,height:1080}});p.on('pageerror',e=>{console.error(e);process.exit(1)});await p.goto('file://'+path.join(__dirname,'scene.html'));
for(const f of fr.filter((_,i)=>i%n==k)){const d=await p.evaluate(f=>render(f),f);fs.writeFileSync(path.join(out,String(f).padStart(4,'0')+'.jpg'),Buffer.from(d.split(',')[1],'base64'))}}));await b.close()})()
