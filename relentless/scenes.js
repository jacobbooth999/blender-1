/* ============ "WORK SO HARD FAILING BECOMES IMPOSSIBLE" — vertical, ~27.5 s, loops ============ */
const S=[];
const l=i=>L[i].s, le=i=>L[i].e;
const SG=1290, NL=TIMING.lines.length;
const SEG=[0];for(let i=1;i<NL;i++)SEG.push(l(i)-.1);SEG.push(END);
function segAt(t){for(let i=SEG.length-2;i>=0;i--)if(t>=SEG[i])return i;return 0;}
const resetAt=l(NL-1)+.4;

/* ---------- word captions ---------- */
const CAP=[];TIMING.lines.forEach((ln,i)=>{if(i<1)return;const w=ln.text.split(' ');const tot=w.reduce((a,x)=>a+x.length+2,0);let t=ln.start;
  const words=w.map(x=>{const d=(ln.end-ln.start)*(x.length+2)/tot;const o={w:x.toUpperCase(),s:t,e:t+d};t+=d;return o;});
  let ch=[];words.forEach(o=>{const len=ch.reduce((a,x)=>a+x.w.length+1,0);if(ch.length>=3||len+o.w.length>15){CAP.push(ch);ch=[];}ch.push(o);});if(ch.length)CAP.push(ch);});
function captions(t){const ch=CAP.find(c=>t>=c[0].s-.02&&t<c[c.length-1].e+.08);if(!ch)return;const size=78,Y=1430;
  const widths=ch.map(o=>o.w.length*size*.8+30);const tw=widths.reduce((a,b)=>a+b,0)+(ch.length-1)*22;let x=540-tw/2;
  ch.forEach((o,k)=>{const cur=t>=o.s&&t<o.e+(k===ch.length-1?.08:0);const w=widths[k];const pk=cur?1+.08*(1-eo(P(t,o.s,.12))):1;
    g(`transform="translate(${x+w/2},${Y}) scale(${pk}) translate(${-(x+w/2)},${-Y})"`,()=>{if(cur)add(`<rect x="${x}" y="${Y-56}" width="${w}" height="96" rx="16" fill="#fff" filter="url(#glow)"/>`);
      add(`<text x="${x+w/2}" y="${Y+26}" font-size="${size}" font-weight="900" letter-spacing="1.5" text-anchor="middle" fill="${cur?'#000':'#fff'}" stroke="${cur?'none':'#000'}" stroke-width="6" paint-order="stroke">${o.w}</text>`);});x+=w+22;});}
function bigText(x,y,txt,size,op=1){add(`<text x="${x}" y="${y}" font-size="${size}" font-weight="900" letter-spacing="${size*.06}" text-anchor="middle" fill="#fff" fill-opacity="${op}" filter="url(#glowL)">${txt}</text>`);}
const AMB='#FFB547', RED='#ff5a4a';
/* ---------- props ---------- */
function hammer(x,y,s,rot){add(`<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})" filter="url(#glowS)"><rect x="-8" y="-10" width="16" height="130" rx="6" fill="#efefef"/><rect x="-46" y="-40" width="92" height="36" rx="8" fill="#0b0b0b" stroke="#fff" stroke-width="5"/></g>`);}
function wallW(x0,x1,y0,y1,crack,word='IMPOSSIBLE',split=0){const rows=Math.round((y1-y0)/62);
  [-1,1].forEach(sd=>{const dx=sd*split*620;add(`<clipPath id="wc${sd}"><path d="${sd<0?`M${x0-10},${y0-10} L540,${y0-10} L520,${(y0+y1)/2} L560,${y1+10} L${x0-10},${y1+10} Z`:`M${x1+10},${y0-10} L540,${y0-10} L520,${(y0+y1)/2} L560,${y1+10} L${x1+10},${y1+10} Z`}"/></clipPath><g clip-path="url(#wc${sd})" transform="translate(${dx},0) rotate(${sd*split*8},540,${y1})">`);
    for(let r=0;r<rows;r++)for(let c=0;c<9;c++){const x=x0+c*((x1-x0)/8)-(r%2?(x1-x0)/16:0),y=y0+r*62;add(`<rect x="${Math.max(x0,x)}" y="${y}" width="${Math.min(x1,x+(x1-x0)/8-6)-Math.max(x0,x)}" height="56" rx="5" fill="#0d0d0d" stroke="#fff" stroke-opacity=".55" stroke-width="3"/>`);}
    add(`<text x="540" y="${(y0+y1)/2+30}" font-size="96" font-weight="900" fill="#fff" text-anchor="middle" letter-spacing="6" filter="url(#glowS)">${word}</text></g>`);});
  if(crack>0&&split<=0){polyline([[540,y0],[520,y0+120],[556,y0+230],[524,(y0+y1)/2],[560,(y0+y1)/2+140],[530,y1-120],[560,y1]],crack,{sw:7,glow:'glow'});}}
function stamp(t0,x,y,txt,col,rot=-6,size=80){const p=P(T,t0,.2);if(p<=0)return;const sc=lerp(2.1,1,eo(p));const w=txt.length*size*.7+70;
  g(`transform="translate(${x},${y}) rotate(${rot}) scale(${sc})" opacity="${Math.min(1,p*2)}"`,()=>{add(`<rect x="${-w/2}" y="${-size*.85}" width="${w}" height="${size*1.4}" rx="14" fill="#000" fill-opacity=".6" stroke="${col}" stroke-width="8"/><text x="0" y="${size*.34}" font-size="${size}" font-weight="900" fill="${col}" text-anchor="middle" letter-spacing="${size*.06}">${txt}</text>`);});cue('impact',t0+.15,.55);}
function attempt(n,y,op=1){label(540,y,'ATTEMPT #'+Math.round(n).toLocaleString('en-US'),{size:40,op,weight:900,sp:.16,fill:AMB});}

/* ---------- hook: hammering a wall called IMPOSSIBLE ---------- */
/* hook: the character builds a wall brick by brick at impossible speed (accelerating, with motion-blur ghosts) */
const PILE=330,COLS=5,ROWS=5,BW=104,BH=58,WX0=540;
const tripPhase=t=>3.2*t+1.6*t*t;                       // trips completed; accelerates from ~3 to ~13 bricks/s
const slot=i=>{const r=Math.floor(i/COLS),c=i%COLS;return[WX0+c*(BW+6)+(r%2?BW/2:0),SG-BH/2-r*(BH+6)];};
function brickAt(x,y,col='#fff',w=BW,h=BH){add(`<rect x="${x-w/2}" y="${y-h/2}" width="${w}" height="${h}" rx="7" fill="#0b0b0b" stroke="${col}" stroke-width="4" filter="url(#glowS)"/>`);}
function builderAt(tt){const ph=tripPhase(tt),n=Math.floor(ph),f=ph-n;const [sx_,sy_]=slot(Math.min(n,COLS*ROWS-1));const tx=sx_-90;
  const x=f<.5?lerp(PILE+60,tx,eio(f*2)):lerp(tx,PILE+60,eio((f-.5)*2));return{x,f,n,sy:sy_};}
function hookScene(t,frozen){const tt=frozen?0:Math.min(t,3.05);const cx=540;
  label(cx,560,'BRICK #'+(1247+Math.min(builderAt(tt).n+(builderAt(tt).f>=.5?1:0),COLS*ROWS)).toLocaleString("en-US"),{size:64,op:1,weight:900,sp:.14,fill:AMB});
  g(`transform="translate(540,1000) scale(1.32) translate(-668,-1130)"`,()=>{ground(SG,1,{op:.5});
  // brick pile
  for(let r=0;r<3;r++)for(let c=0;c<3-r;c++)brickAt(PILE-70+c*72+r*36,SG-22-r*44,'#fff',66,38);
  const b=builderAt(tt);const placed=Math.min(b.n+(b.f>=.5?1:0),COLS*ROWS);
  for(let i=0;i<placed;i++){const[x,y]=slot(i);const age=(tt-0)-0;brickAt(x,y,i===placed-1?AMB:'#fff');}
  // speed lines + motion-blur ghosts
  const spd=frozen?0:clamp((3.2+3.2*tt)/12);for(let j=0;j<10;j++){const y=SG-60-j*26;add(`<line x1="${b.x-40-120*spd}" y1="${y}" x2="${b.x-40-120*spd-160*spd}" y2="${y}" stroke="#fff" stroke-opacity="${.25*spd}" stroke-width="4"/>`);}
  for(let j=4;j>=1;j--){if(frozen)break;const gb=builderAt(Math.max(0,tt-j*.025));g(`opacity="${.12*(5-j)}"`,()=>person(gb.x,SG,1.15,{ring:false}));}
  const reach=b.f<.5?[70,lerp(-30,-(SG-b.sy)+40,clamp(b.f*2))]:[50,30];person(b.x,SG,1.15,{ring:false,arm:reach,arm2:[reach[0]-14,reach[1]+10],bob:frozen?0:Math.abs(Math.sin(tt*30))*6});
  if(b.f<.5)brickAt(b.x+70,SG-150,'#fff',66,38);
  if(!frozen)for(let i=0;i<24;i++){const tp=(-3.2+Math.sqrt(3.2*3.2+4*1.6*(i+.5)))/(2*1.6);if(tp<3.05)cue('tick',tp,.6);}
  });cue('whoosh',.05,.5);}
/* ---------- segments ---------- */
function stage(vs,t,k,reset){const cx=540;
  if(vs===0||reset){hookScene(reset?0:t,reset);return;}
  if(vs===11){vs=10;k=SEG[10];}
  ground(SG,1,{op:.5});
  if(vs===1){// not lucky, not talented — relentless
    [['NOT LUCKY.','dice',0,false],['NOT TALENTED.','star',.85,false],['RELENTLESS.',null,1.75,true]].forEach(([w,ic,d,good],j)=>{const y=430+j*230;const p=P(t,k+d,.25);if(p<=0)return;
      if(ic){icon(ic,250,y-20,1.3,p);cross(250,y-20,1.2,.9,P(t,k+d+.25,.2));}stamp(k+d,good?540:640,y,w,good?AMB:'#fff',-4,good?84:64);});
    const u=clamp((t-k-1.7)/1.2);if(u>0){person(lerp(100,980,u),SG,1.1,{spot:.8,ring:false,arm:[60,-20+Math.sin(t*22)*30],arm2:[-40,20],bob:Math.abs(Math.sin(t*14))*10});}return;}
  if(vs===2){// fail, fail, fail... make a hundred more
    const n=Math.floor(clamp((t-k-.2)/1.8)*100);for(let j=0;j<100;j++){if(j>=n)break;const x=180+(j%10)*80,y=400+Math.floor(j/10)*75;if(j===99)check(x,y,.9);else cross(x,y,.55,.8,1);}
    label(cx,1220,n+' / 100',{size:44,op:.9,weight:900,sp:.12,fill:AMB});for(let j=0;j<12;j++)cue('tick',k+.2+j*.15,.3);return;}
  if(vs===3){// they sleep, you train — the leaderboard flips
    const p=P(t,k+1.2,.6);const rows=[['YOU',p],['THEM',1-p]];rows.forEach(([n,s],j)=>{const y=lerp(470,620,j===0?1-eo(p):eo(p));add(`<rect x="250" y="${y-50}" width="580" height="100" rx="20" fill="${n==='YOU'?'#1d1406':'#0b0b0b'}" stroke="${n==='YOU'?AMB:'#fff'}" stroke-width="5"/>`);label(330,y+14,j===0?(p>.5?'#2':'#1'):(p>.5?'#1':'#2'),{size:40,op:1,weight:900});label(560,y+14,n,{size:44,op:1,weight:900,sp:.12,fill:n==='YOU'?AMB:'#fff'});});
    icon('moon',300,880,1,.7);g(`transform="rotate(-90,330,${SG-40})"`,()=>person(330,SG-40,.85,{ring:false,op:.55}));label(300,SG+60,'THEM: ASLEEP',{size:24,op:.7,weight:900});
    person(780,SG,1.1,{spot:true,ring:false,arm:[44,-90+Math.sin(t*6)*30],arm2:[-44,-90+Math.sin(t*6)*30]});label(780,SG+60,'YOU: 11:58 PM',{size:24,op:.9,weight:900,fill:AMB});cue('whoosh',k+1.2,.6);return;}
  if(vs===4){// every hour tilts the odds
    const u=clamp((t-k)/3.0);const ang=lerp(-80,72,eo(u));const cy=900;add(`<path d="M190,${cy} A350,350 0 0 1 890,${cy}" fill="none" stroke="#fff" stroke-opacity=".3" stroke-width="40" stroke-linecap="round"/><path d="M190,${cy} A350,350 0 0 1 ${540+350*Math.sin(ang*Math.PI/180)},${cy-350*Math.cos(ang*Math.PI/180)}" fill="none" stroke="${AMB}" stroke-width="40" stroke-linecap="round" filter="url(#glowS)"/>`);
    add(`<line x1="540" y1="${cy}" x2="${540+300*Math.sin(ang*Math.PI/180)}" y2="${cy-300*Math.cos(ang*Math.PI/180)}" stroke="#fff" stroke-width="10" stroke-linecap="round"/><circle cx="540" cy="${cy}" r="22" fill="#fff"/>`);
    label(cx,cy+90,'ODDS OF SUCCESS',{size:34,op:.85,weight:900,sp:.18});label(cx,cy-120,Math.round(lerp(3,97,eo(u)))+'%',{size:90,op:1,weight:900,sp:.02});
    icon('clock',540,430,1.2);label(cx,530,'+'+Math.floor(u*2000)+' HOURS',{size:34,op:.9,weight:900,sp:.12,fill:AMB});for(let j=0;j<8;j++)cue('tick',k+j*.38,.35);return;}
  if(vs===5){// not if — when
    const sw=P(t,k+.9,.25);bigText(cx,560,'IF?',170,1-.6*sw);if(sw>0)add(`<line x1="380" y1="520" x2="${380+320*sw}" y2="520" stroke="${RED}" stroke-width="16" stroke-linecap="round"/>`);
    if(t>k+1.5){const pp=back(P(t,k+1.5,.35));g(`transform="translate(540,820) scale(${pp}) translate(-540,-820)"`,()=>add(`<text x="540" y="870" font-size="190" font-weight="900" fill="${AMB}" text-anchor="middle" letter-spacing="8" filter="url(#glowL)">WHEN.</text>`));cue('impact',k+1.55,.8);}
    person(cx,SG,1.1,{spot:true,ring:false});return;}
  if(vs===6||vs===7){// talent and luck get walked past
    const crowd=(t-k)*120;for(let j=0;j<7;j++){const x=((j*170+crowd)%1300)-110;personOutline(x,SG,1,.45);}
    if(vs===6){add(`<circle cx="540" cy="700" r="200" fill="url(#bk)" fill-opacity=".12"/>`);icon('star',540,680,3.4);label(cx,920,'TALENT',{size:44,op:1,weight:900,sp:.16});}
    else{add(`<circle cx="540" cy="700" r="200" fill="url(#bk)" fill-opacity=".12"/>`);icon('clover',540,680,3.4);label(cx,920,'LUCK',{size:44,op:1,weight:900,sp:.16});}
    bigText(cx,420,'IGNORED.',100,P(t,k+.6,.25));return;}
  if(vs===8){// the one who won't stop: doors give way one after another
    const u=clamp((t-k)/2.4);for(let j=0;j<3;j++){const x=330+j*240,o=P(t,k+.4+j*.6,.3);add(`<rect x="${x-80}" y="${SG-330}" width="160" height="330" fill="${o>0?'#fff':'#141414'}" fill-opacity="${o>0?.25+.6*o:1}" stroke="#fff" stroke-width="5" filter="url(#glowS)"/>`);cue('thunk',k+.4+j*.6,.5);}
    person(lerp(160,960,u),SG,1.15,{spot:.9,ring:false,arm:[60,-20+Math.sin(t*22)*30],arm2:[-40,20],bob:Math.abs(Math.sin(t*14))*10});bigText(cx,460,"CAN'T BE IGNORED.",80,P(t,k+1.4,.3),AMB);return;}
  if(vs===9){// work like it's already decided
    add(`<rect x="300" y="380" width="480" height="560" rx="14" fill="#0b0b0b" stroke="#fff" stroke-width="6" filter="url(#glowS)"/>`);label(cx,450,'THE RESULT',{size:30,op:.8,weight:900,sp:.16});
    const p=P(t,k+.8,.35);if(p>0)check(cx,680,3.2*back(p));label(cx,880,'DECIDED',{size:44,op:P(t,k+1.1,.3),weight:900,sp:.16,fill:AMB});
    person(170,SG,1.1,{ring:false,arm:[70,-60]});return;}
  if(vs===10){// the final blow: IMPOSSIBLE breaks into I'M POSSIBLE
    const hitT=k+.5,sp=eo(P(t,hitT,.7));if(sp>0){add(`<circle cx="540" cy="760" r="${200+sp*400}" fill="${AMB}" opacity="${.22*sp}" filter="url(#glowL)"/><circle cx="540" cy="780" r="160" fill="#fff" opacity="${.9*sp}" filter="url(#glow)"/>`);}
    wallW(150,930,420,1100,1,'IMPOSSIBLE',sp);const sw=t<hitT?Math.sin((t-k)*12):1;person(360,SG,1.25,{ring:false,arm:[70,-60+sw*40],arm2:[50,-40+sw*30]});hammer(450,SG-200+sw*50,1.1,-70+sw*50);
    if(sp>.5){const pp=back(P(t,hitT+.35,.35));g(`transform="translate(540,360) scale(${pp}) translate(-540,-360)"`,()=>add(`<text x="540" y="390" font-size="100" font-weight="900" fill="${AMB}" text-anchor="middle" letter-spacing="4" stroke="#000" stroke-width="6" paint-order="stroke" filter="url(#glowL)">I'M POSSIBLE.</text>`));}
    cue('impact',hitT,1);cue('win',hitT+.3,.6);if(sp>0&&sp<1)add(`<rect width="1080" height="1920" fill="#fff" opacity="${.35*(1-sp)}"/>`);return;}
}

/* ---------- main ---------- */
S.push({s:0,e:END+1,cam:{zoom:0},draw:()=>{
  const t=T,seg=segAt(t),k=SEG[seg];const reset=seg===NL-1&&t>resetAt;const vs=reset?0:seg;
  const punch=1+.04*(1-eo(P(t,k,.35)));const shk=(vs===0&&!reset&&t<3.05)?(((3.2*t+1.6*t*t)%1)>.5&&((3.2*t+1.6*t*t)%1)<.62?5:0):0;
  add(`<circle cx="540" cy="700" r="480" fill="url(#bk)" fill-opacity=".05"/>`);
  g(`transform="translate(${540+shk},800) scale(${punch}) translate(-540,-800)"`,()=>stage(vs,t,k,reset));
  const so=reset?P(t,resetAt,.2):1-P(t,2.8,.3);if(so>0)add(`<g opacity="${so}"><rect x="90" y="140" width="900" height="110" rx="55" fill="#fff" filter="url(#glow)"/><text x="540" y="216" font-size="44" font-weight="900" letter-spacing="1" text-anchor="middle" fill="#000">HOW TO MAKE FAILURE IMPOSSIBLE</text></g>`);
  label(1040,58,'THE NEXT VERSION',{size:16,op:.45,anchor:'end',weight:800});
  const hb=t<le(0)+.1?1:(reset?P(t,resetAt,.15):0);
  if(hb>0){add(`<g opacity="${hb}"><rect x="0" y="1335" width="1080" height="190" fill="#fff" filter="url(#glow)"/><text x="540" y="1458" font-size="74" font-weight="900" letter-spacing="1" text-anchor="middle" fill="#000">WORK THIS HARD.</text></g>`);}
  else captions(t);
  const fl=1-P(t,k,.12);if(seg>0&&fl>0&&!reset)add(`<rect width="${W}" height="${H}" fill="#fff" opacity="${fl*.12}"/>`);
  if(seg>0)cue('whoosh',k,.4);cue('hit',0,.6);cue('whoosh',resetAt,.4);
}});
