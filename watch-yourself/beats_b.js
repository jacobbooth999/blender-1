/* ================= WOULD YOU BET ON YOURSELF? — props ================= */
const RED='#ff5a4a', AMB=AMBER;
function ghost(x,gy,s=1,op=.8){add(`<ellipse cx="${x}" cy="${gy-90*s}" rx="${70*s}" ry="${120*s}" fill="#9fc3ff" opacity="${.06*op}" filter="url(#blur12)"/>`);personOutline(x,gy,s,op);}
let MONID=0;
function monitor(x,y,w,cam,time,fn,{rec=true,op=1}={}){const h=w*9/16,id='mn'+(MONID++);
  add(`<g opacity="${op}"><rect x="${x-w/2-10}" y="${y-h/2-10}" width="${w+20}" height="${h+20}" rx="14" fill="#050505" stroke="#fff" stroke-width="5" filter="url(#glowS)"/><clipPath id="${id}"><rect x="${x-w/2}" y="${y-h/2}" width="${w}" height="${h}" rx="6"/></clipPath><g clip-path="url(#${id})"><rect x="${x-w/2}" y="${y-h/2}" width="${w}" height="${h}" fill="#0c0c0c"/>`);
  g_(`transform="translate(${x-w/2},${y-h/2}) scale(${w/1920})"`,fn);
  for(let k=0;k<8;k++)add(`<rect x="${x-w/2}" y="${y-h/2+((k*h/8+T*40)%h)}" width="${w}" height="2" fill="#fff" opacity=".05"/>`);add('</g>');
  label(x-w/2+14,y-h/2+30,cam,{size:Math.max(14,w*.022),op:.85,weight:900,anchor:'start',sp:.1});if(time)label(x+w/2-14,y-h/2+30,time,{size:Math.max(14,w*.022),op:.85,weight:900,anchor:'end',sp:.1});
  if(rec&&Math.sin(T*5)>-.2)add(`<circle cx="${x+w/2-24}" cy="${y+h/2-24}" r="${Math.max(6,w*.01)}" fill="${RED}"/>`);add('</g>');}
function oddsBoard(x,y,line1,line2,col='#fff'){add(`<rect x="${x-330}" y="${y-140}" width="660" height="280" rx="24" fill="#0b0b0b" stroke="#fff" stroke-width="5" filter="url(#glowS)"/>`);label(x,y-80,'WOULD YOU BET ON THEM?',{size:24,op:.8,weight:900,sp:.16});
  title(x,y+20,line1,{size:96});label(x,y+90,line2,{size:26,op:.9,weight:900,sp:.12,fill:col});}
function chip(x,y,s=1,rot=0){add(`<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})"><circle r="46" fill="${AMB}" stroke="#000" stroke-width="4" filter="url(#glowS)"/><circle r="30" fill="none" stroke="#000" stroke-width="4" stroke-dasharray="8 8"/></g>`);}
function scale2(x,y,tilt,l,r){const a=tilt*16;add(`<line x1="${x}" y1="${y}" x2="${x}" y2="${y+330}" stroke="#fff" stroke-width="8"/><rect x="${x-90}" y="${y+330}" width="180" height="16" rx="8" fill="#fff"/>`);
  g_(`transform="rotate(${a},${x},${y})"`,()=>{add(`<line x1="${x-330}" y1="${y}" x2="${x+330}" y2="${y}" stroke="#fff" stroke-width="8"/>`);});
  [[-1,l],[1,r]].forEach(([sd,lab])=>{const px=x+sd*330*Math.cos(a*Math.PI/180),py=y+sd*330*Math.sin(a*Math.PI/180);add(`<line x1="${px}" y1="${py}" x2="${px-60}" y2="${py+120}" stroke="#fff" stroke-width="3"/><line x1="${px}" y1="${py}" x2="${px+60}" y2="${py+120}" stroke="#fff" stroke-width="3"/><path d="M${px-90},${py+120} Q${px},${py+170} ${px+90},${py+120} Z" fill="#0b0b0b" stroke="#fff" stroke-width="5" filter="url(#glowS)"/>`);label(px,py+215,lab,{size:24,op:.95,weight:900,sp:.1});});}
function mirror(x,y,w,h){add(`<ellipse cx="${x}" cy="${y}" rx="${w/2}" ry="${h/2}" fill="#0d1218" stroke="#fff" stroke-width="7" filter="url(#glowS)"/>`);}
const scDesk=()=>{room(GG,true);deskL(960,GG);actor(860,GG,1.1,'write',{});};
const scBed=(ring)=>{room(GG,true);bed(900,GG);sleeper(900,GG,1);alarm(1200,GG-230,1.2,ring);};
const scGym=()=>{ground(GG,1,{op:.5});add(`<polygon points="900,0 1020,0 1220,${GG} 700,${GG}" fill="url(#cone)" opacity=".75"/>`);actor(960,GG,1.3,'lift',{});const u=(Math.sin(T*2.6)+1)/2;barbell(960,GG-130-lerp(-30,-125,u)*1.3-140,1.3);};
const scRun=()=>{rain(1);for(let k=0;k<3;k++)streetLight(300+k*600-((T*120)%600),GG);ground(GG,1,{op:.5});actor(960,GG,1.2,'run',{});};
const scScroll=()=>{room(GG,true);icon('couch',900,GG-80,4);actor(900,GG-80,1.1,'slump',{});phoneGlow(1010,GG-260,.8);};

/* ================= SCENES ================= */
/* 0-1 — step outside yourself */
B(0,2,()=>{
  SHOT(0,at(1),[[0,960,560,1.5,0],[at(1),960,560,1.65,0]],()=>{ground(GG,1,{op:.5});spotlight(960,GG,1.2,1);const p=eio(P(T,at(0,.6),1.4));actor(960,GG,1.2,'idle',{});if(p>0)ghost(lerp(960,1150,p),GG,1.2,.85*p);TXT(()=>head(at(0,.2),'IMAGINE YOU WERE SOMEBODY ELSE',{y:190,size:30}));});
  // over the ghost's shoulder: watching yourself
  SHOT(at(1),at(1,2.4),[[at(1),960,560,1.0,0],[at(1,2.4),960,560,1.15,0]],()=>{ground(GG,1,{op:.5});spotlight(820,GG,1.1,1);actor(820,GG,1.1,'idle',{});add(`<g filter="url(#dof2)" opacity=".9">`);personOutline(1320,1180,2.4,.9);add('</g>');});
  SHOT(at(1,2.4),1e9,[[at(1,2.4),960,540,1.3,0],[at(2,-.35),960,540,1.0,0]],()=>{ground(GG,1,{op:.5});actor(700,GG,1,'idle',{});ghost(1250,GG,1,.8);add(`<line x1="1180" y1="${GG-150}" x2="790" y2="${GG-150}" stroke="#9fc3ff" stroke-opacity=".35" stroke-width="3" stroke-dasharray="10 12"/>`);TXT(()=>big(at(1,2.8),'WATCH YOURSELF.',{y:250,size:96,outAt:at(2,-.4)}));});
});
/* 2-5 — the monitor wall: your days */
B(2,6,()=>{
  SHOT(at(2,-.35),at(3),[[at(2,-.35),960,520,1.0,0],[at(3),960,520,1.08,0]],()=>{const cams=[['CAM 01','6:02 AM',()=>scBed(true)],['CAM 02','9:40 AM',scDesk],['CAM 03','6:15 PM',scGym],['CAM 04','11:48 PM',scScroll]];
    cams.forEach(([c,tm,fn],k)=>monitor(560+(k%2)*800,330+Math.floor(k/2)*420,700,c,tm,fn));fgShoulder(960,1240,1.1);});
  SHOT(at(3),at(4),[[at(3),960,540,1.0,0],[at(4),960,540,1.12,0]],()=>{monitor(960,540,1300,'CAM 02','2:14 AM',()=>{room(GG,true);deskL(960,GG);actor(860,GG,1.1,'write',{});for(let k=0;k<5;k++)add(`<rect x="${1130}" y="${GG-176-k*24}" width="120" height="20" rx="4" fill="#0b0b0b" stroke="#fff" stroke-width="3"/>`);});TXT(()=>head(at(3,.4),'WHEN NOBODY IS AROUND',{y:150,size:28}));});
  SHOT(at(4),at(5),[[at(4),960,540,1.4,0],[at(5),960,540,1.5,0]],()=>{bigPhone(800,560,.75,0,{icons:['people','note','star']});const p=P(T,at(4,1.2),.3);add(`<rect x="660" y="430" width="280" height="90" rx="14" fill="#fff"/>`);label(800,486,'PARTY TONIGHT?',{size:24,op:1,weight:900,fill:'#000'});if(p>0){add(`<rect x="700" y="560" width="200" height="80" rx="40" fill="${AMB}" opacity="${p}"/>`);label(800,612,'NO.',{size:34,op:p,weight:900,fill:'#000'});}
    for(let k=0;k<3;k++)personOutline(1250+k*130-P(T,at(4,1.6),2)*300,GG+60,.9,.5);TXT(()=>head(at(4,.1),'THE SACRIFICES',{y:190,size:30}));});
  SHOT(at(5),1e9,[[at(5),900,560,1.2,0],[at(6,-.35),1100,560,1.25,0,'lin']],()=>{scRun();icon('flag',1600,GG-200,1.2);TXT(()=>head(at(5,.2),'ONE STEP CLOSER',{y:190,size:30}));});
});
/* 6-7 — one question: do they deserve to win? */
B(6,8,()=>{
  SHOT(at(6,-.35),at(7),[[at(6,-.35),960,540,1.0,0],[at(7),960,540,1.15,0]],()=>{add(`<circle cx="960" cy="500" r="200" fill="url(#bk)" fill-opacity=".14"/>`);qmark(960,560,220,1);TXT(()=>head(at(6,.1),'ONE QUESTION',{y:240,size:34}));});
  SHOT(at(7),1e9,[[at(7),960,560,1.2,0],[at(8,-.35),960,540,1.0,0]],()=>{ground(GG,1,{op:.5});actor(620,GG,1.1,'idle',{spot:.7});ghost(1340,GG,1.1,.85);
    add(`<rect x="760" y="300" width="400" height="200" rx="20" fill="#0b0b0b" stroke="#fff" stroke-width="5"/>`);label(960,360,'DESERVES TO WIN?',{size:26,op:.9,weight:900,sp:.12});[[860,'YES',AMB],[1060,'NO',RED]].forEach(([x,t2,c])=>{add(`<rect x="${x-70}" y="400" width="140" height="70" rx="35" fill="none" stroke="${c}" stroke-width="5"/>`);label(x,446,t2,{size:30,op:1,weight:900,fill:c});});
    const hv=Math.sin(T*1.6)*90;add(`<circle cx="${960+hv}" cy="470" r="14" fill="#9fc3ff" opacity=".7"/>`);});
});
/* 8-9 — going places, or all talk? */
B(8,10,()=>{
  SHOT(at(8,-.35),at(9),[[at(8,-.35),960,540,1.0,0],[at(9),960,540,1.1,0]],()=>{monitor(760,540,1100,'CAM 03','5:30 AM',scGym);const p=eo(P(T,at(8,1.5),1));drawPath('M1400,800 L1560,620 L1660,680 L1820,420',p,{sw:7});if(p>=1)add(`<path d="M1820,420 l-50,8 l30,30 Z" fill="#fff"/>`);TXT(()=>stamp(at(8,2.4),1600,320,'GOING PLACES',{size:52,col:AMB,rot:-6}));});
  SHOT(at(9),1e9,[[at(9),960,560,1.3,0],[at(10,-.35),960,560,1.4,0]],()=>{scScroll();[['"I\'M GONNA BE RICH"',.3],['"NEXT WEEK"',1.0],['"WHEN I\'M READY"',1.7]].forEach(([t2,d],k)=>pop(at(9,d),1250+k*40,320+k*110,()=>bubble(1250+k*40,320+k*110,300,t2,{size:18}),{snd:'pop',vol:.3}));grey(.8);TXT(()=>stamp(at(9,2.8),960,250,'ALL TALK.',{size:72,col:RED,rot:-6}));});
});
/* 10-12 — the image vs the daily actions */
B(10,13,()=>{
  SHOT(at(10,-.35),at(11),[[at(10,-.35),960,560,1.15,0],[at(11),960,560,1.0,0]],()=>{ground(GG,1,{op:.5});actor(560,GG,1.1,'think',{});const p=P(T,at(10,.8),.6);add(`<g opacity="${p}"><ellipse cx="1240" cy="440" rx="380" ry="230" fill="#0b0b0b" stroke="#fff" stroke-width="5" filter="url(#glowS)"/><circle cx="760" cy="640" r="22" fill="none" stroke="#fff" stroke-width="4"/><circle cx="700" cy="700" r="12" fill="none" stroke="#fff" stroke-width="4"/></g>`);if(p>0)ghost(1240,600,1,.85*p);});
  SHOT(at(11),at(12),[[at(11),1240,470,1.6,0],[at(12),1240,470,1.7,0]],()=>{add(`<ellipse cx="1240" cy="440" rx="380" ry="230" fill="#0b0b0b" stroke="#fff" stroke-width="5" filter="url(#glowS)"/>`);ghost(1240,600,1,.85);
    [['dollar',1010,340,'MONEY',.0],['key',1470,340,'FREEDOM',.7],['house',1010,560,'LIFESTYLE',1.4],['people',1470,560,'RESPECT',2.2]].forEach(([ic,x,y,n,d])=>pop(at(11,d),x,y,()=>{icon(ic,x,y-14,.8);label(x,y+44,n,{size:16,op:.95,weight:900,fill:AMB});},{snd:'pop',vol:.35}));});
  SHOT(at(12),1e9,[[at(12),960,560,1.0,0],[at(13,-.35),960,560,1.08,0]],()=>{const tl=eo(P(T,at(12,1.6),1.2));scale2(960,330,lerp(0,1,tl),'DAILY ACTIONS','THE FUTURE YOU WANT');TXT(()=>head(at(12,.2),'DO YOUR ACTIONS DESERVE IT?',{y:170,size:30}));});
});
/* 13 — ordinary effort */
B(13,14,()=>{
  SHOT(at(13,-.35),1e9,[[at(13,-.35),960,540,1.15,0],[at(14,-.35),960,540,1.0,0]],()=>{TXT(()=>{const p=P(T,at(13,.2),.3);add(`<g opacity="${p}">`);title(960,430,'ORDINARY EFFORT',{size:84});add('</g>');const q=P(T,at(13,1.2),.3);add(`<g opacity="${q}">`);title(960,560,'≠',{size:110});title(960,700,'EXTRAORDINARY RESULTS',{size:76});add('</g>');cue('hit',at(13,1.25),.5);});});
});
/* 14-15 — eight hours scrolling; someone else lives your dream */
B(14,16,()=>{
  SHOT(at(14,-.35),at(15),[[at(14,-.35),960,560,1.25,0],[at(15),960,560,1.4,0]],()=>{scScroll();clockSpin(1500,320,1.2,30);const h=Math.min(8,Math.floor(P(T,at(14),4)*8));label(1500,480,h+' HOURS',{size:34,op:1,weight:900,sp:.12,fill:RED});grey(.6);});
  SHOT(at(15),1e9,[[at(15),960,540,1.0,0],[at(16,-.35),1040,540,1.6,0]],()=>{bigPhone(1040,540,1.05,0,{icons:[]});add(`<clipPath id="phs"><rect x="${1040-180}" y="${540-340}" width="360" height="680" rx="20"/></clipPath><g clip-path="url(#phs)">`);sunrise(1040,560,90,1);mountain(1040,860,520,320);actor(1040+60,860-320*.95,.6,'cheer',{});add('</g>');
    add(`<g filter="url(#dof2)" opacity=".9">`);personOutline(420,1280,2.2,.8);add('</g>');TXT(()=>head(at(15,.4),'SOMEONE ELSE IS LIVING IT',{y:150,size:28}));});
});
/* 16 — honest with yourself: the mirror */
B(16,17,()=>{
  SHOT(at(16,-.35),1e9,[[at(16,-.35),960,560,1.0,0],[at(17,-.35),960,560,1.25,0]],()=>{ground(GG,1,{op:.5});mirror(1180,540,360,520);add(`<clipPath id="mir"><ellipse cx="1180" cy="540" rx="176" ry="256"/></clipPath><g clip-path="url(#mir)">`);ghost(1180,760,1.1,.9);add('</g>');actor(760,GG,1.25,'idle',{});
    TXT(()=>{const p=P(T,at(16,1.8),.3);if(p>0){add(`<g opacity="${p}">`);title(960,190,'NOT PERFECT. HONEST.',{size:66});add('</g>');}});});
});
/* 17-19 — three honest questions */
B(17,20,()=>{
  SHOT(at(17,-.35),at(18),[[at(17,-.35),960,540,1.3,0],[at(18),960,540,1.4,0]],()=>{const v=.55+.12*Math.sin(T*2);meter(560,520,800,v,'EVERYTHING YOU\'VE GOT?');label(1400,560,Math.round(v*100)+'%',{size:44,op:1,weight:900});qmark(960,360,90,.9);});
  SHOT(at(18),at(19),[[at(18),960,560,1.0,0],[at(19),960,560,1.12,0]],()=>{monitor(960,540,1300,'CAM 05','10:52 PM',()=>{for(let r=0;r<3;r++)for(let c=0;c<16;c++)add(`<rect x="${130+c*106}" y="${170+r*60}" width="86" height="40" rx="6" fill="none" stroke="#fff" stroke-opacity=".25" stroke-width="2.5"/>`);scGym();label(960,GG+60,'NOBODY FORCING YOU',{size:24,op:.8,weight:900});});});
  SHOT(at(19),1e9,[[at(19),960,560,1.1,0],[at(20,-.35),960,560,1.3,0]],()=>{const d=P(T,at(19,.6),2.4);room(GG,true);deskL(960,GG);actor(860,GG,1.1,'write',{});
    if(d<1)for(let k=0;k<30;k++){const x=(k*137)%1920,y=((k*97+T*200)%900)+100;add(`<rect x="${x}" y="${y}" width="12" height="20" fill="${k%3?'#fff':AMB}" opacity="${.7*(1-d)}" transform="rotate(${k*40+T*200},${x},${y})"/>`);}
    grey(d);TXT(()=>{if(d>.6){const p=P(T,at(19,2.4),.4);pillShape(960,200,'ALL THAT\'S LEFT: DISCIPLINE',{size:26});}});});
});
/* 20-22 — the person you're building: grateful or disappointed */
B(20,23,()=>{
  SHOT(at(20,-.35),at(21),[[at(20,-.35),600,560,1.2,0],[at(21),1300,560,1.2,0,'lin']],()=>{ground(GG,1,{op:.5});for(let k=0;k<8;k++)add(`<rect x="${200+k*240}" y="200" width="16" height="${GG-200}" fill="#fff" opacity=".12"/>`);actor(lerp(500,1300,P(T,at(20),3.5)),GG,1,'walk',{});ghost(1700,GG,1.25,.85);label(1700,GG+60,'FUTURE YOU',{size:22,op:.8,weight:900});});
  SHOT(at(21),at(22),[[at(21),960,560,1.0,0],[at(22),960,560,1.08,0]],()=>{sunrise(960,GG,150,1);ground(GG,1,{op:.5});actor(960,GG,1.4,'cheer',{});warm(1.2);
    TXT(()=>{checklist(['UP EARLY','DID THE WORK','KEPT PROMISES'].map((x,k)=>({text:x,ok:true,t:at(21,.3),mark:at(21,.6+k*.5)})),{x:110,y:340,w:520,rowH:90,t0:at(21,.2)});title(1500,250,'GRATEFUL.',{size:84});});});
  SHOT(at(22),1e9,[[at(22),960,560,1.0,0],[at(23,-.35),960,560,1.08,0]],()=>{ground(GG,1,{op:.5});actor(960,GG,1.4,'slump',{});grey(1.3);
    TXT(()=>{checklist(['"TOMORROW"','"TOO TIRED"','"NEXT WEEK"'].map((x,k)=>({text:x,ok:false,t:at(22,.2),mark:at(22,.5+k*.5)})),{x:110,y:340,w:520,rowH:90,t0:at(22,.1)});title(1500,250,'DISAPPOINTED.',{size:72});});});
});
/* 23-26 — tonight: watch your life again */
B(23,27,()=>{
  SHOT(at(23,-.35),at(24),[[at(23,-.35),960,560,1.25,0],[at(24),960,520,1.0,0]],()=>{room(GG,true);bed(900,GG);sleeper(900,GG,1);const p=eio(P(T,at(23,2.4),1.6));if(p>0)ghost(820,lerp(GG-60,GG-260,p),1,.8*p);TXT(()=>head(at(23,.2),'TONIGHT, BEFORE YOU SLEEP',{y:190,size:30}));});
  SHOT(at(24),at(25),[[at(24),960,540,1.0,0],[at(25),960,540,1.1,0]],()=>{monitor(960,540,1300,'CAM 02','HOW YOU WORK',scDesk);});
  SHOT(at(25),at(26),[[at(25),960,540,1.0,0],[at(26),960,540,1.1,0]],()=>{monitor(960,540,1300,'CAM 04','HOW YOU SPEND YOUR TIME',()=>{scScroll();clockSpin(1500,320,1.2,30);});},{whip:true});
  SHOT(at(26),1e9,[[at(26),960,540,1.3,0],[at(27,-.35),960,540,1.5,0]],()=>{monitor(960,540,1300,'CAM 04','1:07 AM',()=>{room(GG,true);bed(900,GG);const p=P(T,at(26,1.6),.6);sleeper(900,GG,1,p<1?[46,-30]:null);if(p<1)phoneGlow(860,GG-200,.7);else label(1150,GG-240,'PHONE DOWN.',{size:30,op:1,weight:900,fill:AMB});});TXT(()=>head(at(26,.2),'WHEN NOBODY IS WATCHING',{y:150,size:28}));});
});
/* 27-28 — would you bet on them? */
B(27,29,()=>{
  SHOT(at(27,-.35),at(28),[[at(27,-.35),960,540,1.0,0],[at(28),960,540,1.15,0]],()=>{orb(960,540,8,.9);TXT(()=>head(at(27,.1),'AND ASK YOURSELF',{y:440,size:34}));});
  SHOT(at(28),1e9,[[at(28),960,600,1.0,0],[at(29,-.35),960,560,1.25,0]],()=>{oddsBoard(960,380,'50 / 1','THE ODDS ON YOU');ground(GG,1,{op:.5});ghost(1300,GG,1.1,.85);const h=Math.sin(T*1.2)*14;chip(1300+60,GG-180+h,.8,T*20);actor(620,GG,1.05,'idle',{spot:.6});});
});
/* 29-31 — if the answer is no: change what you're doing */
B(29,32,()=>{
  SHOT(at(29,-.35),at(30),[[at(29,-.35),960,560,1.15,0],[at(30),960,560,1.0,0]],()=>{oddsBoard(960,380,'NO.','DON\'T FEEL SORRY FOR YOURSELF',RED);ground(GG,1,{op:.5});const u=P(T,at(29,1.2),.8);actor(960,GG,1.1,u<1?'slump':'idle',{});});
  // change: rapid montage, the odds shorten with every action
  const mont=[scBed,scDesk,scGym,scRun];
  for(let k=0;k<4;k++){const a=at(30,-.35)+k*((at(31,-.35)-at(30,-.35))/4),b=at(30,-.35)+(k+1)*((at(31,-.35)-at(30,-.35))/4);SHOT(a,b,[[a,960,540,1.05,0],[b,960,540,1.15,0]],()=>{mont[k](false);TXT(()=>{pillShape(960,180,['ALARM: OFF. UP.','THE WORK','THE REPS','THE MILES'][k],{size:26});});},{whip:true});}
  SHOT(at(31,-.35),1e9,[[at(31,-.35),960,560,1.0,0],[at(32,-.35),960,540,1.15,0]],()=>{const p=eio(P(T,at(31,.4),1.8));sunrise(960,GG,140,p);ground(GG,1,{op:.5});actor(960,GG,1.3,p>.95?'cheer':'idle',{});ghost(lerp(1350,960,p),GG,1.3,.85*(1-p));if(p>=1)ring(960,GG-150,at(31,2.2),{r0:60,r1:500,d:.9,op:.6});
    TXT(()=>oddsBoard(960,330,p<.5?'10 / 1':'FAVOURITE','THE ODDS ON YOU',AMB));warm(p);});
});
/* 32-33 — end card */
B(32,33,()=>{
  SHOT(at(32,-.35),1e9,[[at(32,-.35),960,540,1.1,0],[at(33)+4,960,540,1.0,0]],()=>{ground(GG,1,{op:.5});actor(960,GG,1.1,'idle',{spot:true});
    TXT(()=>{pop(at(32),960,420,()=>title(960,450,'THE NEXT VERSION.',{size:120}),{snd:'impact',d:.5});fadeIn(at(33),()=>label(960,540,'YOUR NEXT CHAPTER STARTS NOW',{size:30,op:.95,weight:900}));const fin=P(T,L[33].e+1.8,.8);if(fin>0)add(`<rect width="1920" height="1080" fill="#000" opacity="${fin}"/>`);});warm(1);});
});
/* ---------- assemble ---------- */
(function(){const list=BEATS.map((b,k)=>({s:k===0?0:L[b.s].s-.35,draw:b.fn,cam:b.cam}));list.forEach((x,k)=>{const e=k<list.length-1?list[k+1].s:END;S.push({s:x.s,e,draw:x.draw,cam:{zoom:0}});});})();
window.AFTER=t=>{add(`<rect x="0" y="0" width="1920" height="118" fill="#000"/><rect x="0" y="962" width="1920" height="118" fill="#000"/>`);subtitles(t);};
