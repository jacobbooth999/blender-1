const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1100,height:1100}});
await p.goto('file://'+__dirname+'/design.html');
await (await p.$('#d')).screenshot({path:__dirname+'/pfp-cassette-clear.png',omitBackground:true});await b.close();})();
