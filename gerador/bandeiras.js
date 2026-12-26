// junta as bandeiras (npm flags-brasil, descompactado em ./package) em lib/brasil-bandeiras.webp
const {chromium}=require('playwright'),fs=require('fs');(async()=>{const b=await chromium.launch(),p=await b.newPage();
const D='package/flags/',U=JSON.parse(fs.readFileSync('lib/brasil.json')).uf.map(u=>u[0].toLowerCase());
const S=['br',...U].map(u=>[u,'data:image/svg+xml;base64,'+fs.readFileSync(D+(u==='br'?'br.svg':'uf/'+u+'.svg')).toString('base64')]);
const r=await p.evaluate(async S=>{const c=document.createElement('canvas');c.width=7*112;c.height=4*78+156;const x=c.getContext('2d');x.imageSmoothingQuality='high';const pos={};
for(let i=0;i<S.length;i++){const im=new Image();im.src=S[i][1];await im.decode();const as=im.naturalWidth/im.naturalHeight,br=i===0,W=br?220:108,h=Math.round(W/as),H=Math.min(h,br?154:76),w=Math.round(H*as);const X=br?2:((i-1)%7)*112+2,Y=br?1:157+Math.floor((i-1)/7)*78;x.drawImage(im,X,Y,w,H);pos[S[i][0].toUpperCase()]=[X,Y,w,H]}
return [c.toDataURL('image/webp',.86),pos]},S);
const f='lib/';fs.writeFileSync(f+'brasil-bandeiras.webp',Buffer.from(r[0].split(',')[1],'base64'));const j=JSON.parse(fs.readFileSync(f+'brasil.json'));j.bandeiras=r[1];fs.writeFileSync(f+'brasil.json',JSON.stringify(j));console.log(fs.statSync(f+'brasil-bandeiras.webp').size,JSON.stringify(r[1]));await b.close()})()
