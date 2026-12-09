const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1100,height:1100}});
await p.goto('file://'+__dirname+'/designs.html');
const names=['1-lyric-card','2-vinyl-quote','3-sound-bubble','4-play-lyrics','5-neon-note'];
for(let i=0;i<5;i++) await (await p.$('#d'+(i+1))).screenshot({path:__dirname+'/pfp-'+names[i]+'.png'});
await b.close();})();
