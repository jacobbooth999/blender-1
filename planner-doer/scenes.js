/* ============ "THE PLANNER vs THE DOER" — silent split-screen short, ~34 s ============
   Top: the planner (slow start, no mistakes, overthinks, built to last).
   Bottom: the doer (fast start, redoes work, adapts quickly, rough edges). Both finish — differently. */
const S=[];
const AMB='#FFB547', RED='#ff5a4a';
const LN=[{n:'THE PLANNER',top:300,g:880},{n:'THE DOER',top:990,g:1570}];
function bigText(x,y,txt,size,op=1,fill='#fff'){add(`<text x="${x}" y="${y}" font-size="${size}" font-weight="900" letter-spacing="${size*.04}" text-anchor="middle" fill="${fill}" fill-opacity="${op}" stroke="#000" stroke-width="${size*.05}" paint-order="stroke" filter="url(#glowS)">${txt}</text>`);}

/* ---------- progress of each house (0..1) ---------- */
function pPlan(t){if(t<9)return 0;if(t<18)return .45*P(t,9,9);if(t<21.5)return .45;return .45+.55*P(t,21.5,7.5);}
function pDoer(t){if(t<8.5)return .6*eo(P(t,.2,8.3));if(t<10.6)return .6;if(t<12.2)return .6-.25*eo(P(t,10.6,1.2));return .35+.65*P(t,12.2,16.8);}

/* ---------- props ---------- */
function hammer(x,y,s,rot){add(`<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})" filter="url(#glowS)"><rect x="-6" y="-8" width="12" height="90" rx="5" fill="#efefef"/><rect x="-32" y="-30" width="64" height="26" rx="6" fill="#0b0b0b" stroke="#fff" stroke-width="4"/></g>`);}
function tag(t0,x,y,txt,good,t1=99){const p=P(T,t0,.25),o=1-P(T,t1,.3);if(p<=0||o<=0)return;const sc=lerp(1.5,1,eo(p));const col=good?AMB:RED;const w=txt.length*20+90;
  g(`transform="translate(${x},${y}) scale(${sc}) translate(${-x},${-y})" opacity="${Math.min(1,p*2)*o}"`,()=>{add(`<rect x="${x-w/2}" y="${y-34}" width="${w}" height="64" rx="32" fill="#000" fill-opacity=".7" stroke="${col}" stroke-width="5"/>`);
    add(`<text x="${x-w/2+40}" y="${y+12}" font-size="38" font-weight="900" fill="${col}" text-anchor="middle">${good?'+':'−'}</text>`);label(x+18,y+11,txt,{size:28,op:1,weight:900,sp:.08,fill:'#fff'});});}
function bar(x,y,v,col){add(`<rect x="${x}" y="${y}" width="230" height="26" rx="13" fill="none" stroke="#fff" stroke-opacity=".7" stroke-width="3"/><rect x="${x+4}" y="${y+4}" width="${Math.max(0,222*v)}" height="18" rx="9" fill="${col}"/>`);label(x+268,y+21,Math.round(v*100)+'%',{size:22,op:.9,weight:900,sp:.04});}
/* a house built in stages. crooked: the doer's slightly off version */
function house(x,g,p,{crooked=0,neat=false,mistake=0}={}){const W_=360,H_=240;const sk=crooked;
  if(p>0){const f=clamp(p/.12);add(`<rect x="${x-W_/2-20}" y="${g-16}" width="${(W_+40)*f}" height="16" fill="#fff" opacity=".85"/>`);}
  const wallP=clamp((p-.12)/.5);const rows=8,bh=H_/rows;for(let r=0;r<rows;r++){const rp=clamp(wallP*rows-r);if(rp<=0)break;const y=g-16-(r+1)*bh;const off=r%2?bh*1.0:0;const n=5;
    for(let c=0;c<n;c++){if(c>=Math.ceil(rp*n))break;const bw=W_/n;const xx=x-W_/2+c*bw+(r%2?-bw/2:0);const x0=Math.max(x-W_/2,xx),x1=Math.min(x+W_/2,xx+bw);const lean=sk*(r*1.6)+(neat?0:Math.sin(r*3+c)*sk*2);
      add(`<rect x="${x0+lean+2}" y="${y+2}" width="${x1-x0-4}" height="${bh-4}" rx="3" fill="#0b0b0b" stroke="${neat?'#fff':'#e8e8e8'}" stroke-width="3"/>`);}}
  if(p>=.62){const o=clamp((p-.62)/.08);const dx=neat?0:sk*10;add(`<g opacity="${o}"><rect x="${x-34+(neat?0:sk*22)}" y="${g-16-130}" width="68" height="130" rx="6" fill="#141414" stroke="#fff" stroke-width="4"/><rect x="${x-150+dx}" y="${g-16-200}" width="72" height="62" rx="5" fill="${AMB}" opacity=".85"/><rect x="${x+78+dx}" y="${g-16-(neat?200:212)}" width="72" height="62" rx="5" fill="${AMB}" opacity=".85"/></g>`);}
  if(p>=.72){const rp=eo(clamp((p-.72)/.2));const ry=g-16-H_-sk*14;const peak=ry-150*rp;const tilt=neat?0:sk*26;add(`<path d="M${x-W_/2-30},${ry} L${x+tilt},${peak} L${x+W_/2+30},${ry+(neat?0:sk*10)}" fill="#0b0b0b" stroke="#fff" stroke-width="6" stroke-linejoin="round" filter="url(#glowS)"/>`);}
  if(p>=.94){const o=clamp((p-.94)/.06);const cx_=x+(neat?100:120),cy_=g-16-H_-90;add(`<g opacity="${o}"><rect x="${cx_}" y="${cy_-70}" width="40" height="${neat?80:90}" fill="#0b0b0b" stroke="#fff" stroke-width="4" transform="rotate(${neat?0:sk*14},${cx_+20},${cy_})"/></g>`);}}
function blueprint(x,y,w,h,prog,ver){add(`<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="10" fill="#0d1a2a" stroke="#fff" stroke-width="4"/>`);let d='';for(let k=1;k<8;k++)d+=`M${x+k*w/8},${y} L${x+k*w/8},${y+h} `;for(let k=1;k<6;k++)d+=`M${x},${y+k*h/6} L${x+w},${y+k*h/6} `;add(`<path d="${d}" stroke="#7fb3ff" stroke-opacity=".25" stroke-width="1.5"/>`);
  const cx=x+w/2,b=y+h-26;drawPath(`M${cx-90},${b} L${cx-90},${b-90} L${cx},${b-150} L${cx+90},${b-90} L${cx+90},${b} Z M${cx-20},${b} L${cx-20},${b-50} L${cx+20},${b-50} L${cx+20},${b}`,prog,{sw:3,glow:'glowS'});
  if(ver)label(x+w-14,y+30,ver,{size:20,op:.9,weight:900,anchor:'end',fill:AMB});}
function rainIn(y0,y1,op){if(op<=0)return;let d='';for(let k=0;k<60;k++){const x=((k*97+T*120)%1180)-50,y=y0+((k*233+T*1100)%(y1-y0));d+=`<line x1="${x}" y1="${y}" x2="${x-10}" y2="${y+30}"/>`;}add(`<g stroke="#fff" stroke-opacity="${.35*op}" stroke-width="2.5">${d}</g>`);}

/* ---------- one lane ---------- */
function lane(i,t,op=1){const L=LN[i];const g=L.g;add(`<g opacity="${op}">`);ground(g,1,{op:.5});
  if(i===0){// PLANNER
    const pp=pPlan(t);const hx=700;house(hx,g,pp,{neat:true});
    const ver=t<18?'v1':('v'+Math.min(7,1+Math.floor((t-18)/.5)));
    if(t<9.5){blueprint(80,g-380,300,250,P(t,.3,6),'v1');person(230,g,1.05,{ring:false,arm:[70,-60+Math.sin(t*9)*6]});icon('clock',420,g-360,.8,.8);}
    else if(t>=18&&t<21.5){blueprint(80,g-380,300,250,1,ver);person(230,g,1.05,{ring:false,arm:[14,-34],arm2:[-30,52]});label(230,g-420,'?',{size:60,op:.8,weight:900,fill:AMB});}
    else{const px=hx-W_off(pp);person(px,g,1.05,{ring:false,arm:[60,-40]});hammer(px+62,g-150,1,-30+Math.sin(t*8)*25);if(t<29)for(let j=0;j<4;j++)if(Math.sin(t*8)>.97)0;}
    tag(2.4,540,L.top+130,'SLOW TO START',false,8.6);tag(10.6,540,L.top+130,'NO MISTAKES',true,17.6);tag(18.2,540,L.top+130,'OVERTHINKS',false,24.4);tag(24.8,540,L.top+130,'BUILT TO LAST',true,29.4);}
  if(i===1){// DOER
    const pd=pDoer(t);const hx=640;const crooked=t<12.2?.7:.45;
    if(t>=10.6&&t<12.8){const f=P(t,10.6,1.6);for(let j=0;j<8;j++){const x=hx-120+j*34,y=g-150+f*f*150-(j%3)*20;add(`<rect x="${x}" y="${Math.min(g-14,y)}" width="30" height="20" rx="3" fill="#0b0b0b" stroke="#fff" stroke-width="3" transform="rotate(${f*90*(j%2?1:-1)},${x+15},${y+10})"/>`);}}
    house(hx,g,pd,{crooked});
    const rain=P(t,17.4,.6)*(1-P(t,22.8,.6));rainIn(L.top,g,rain);if(rain>0&&pd<.72){add(`<path d="M${hx-220},${g-16-250} L${hx+220},${g-16-262}" stroke="${AMB}" stroke-width="12" stroke-linecap="round"/>`);}
    const px=hx-230,sw=Math.sin(t*14);person(px,g,1.05,{ring:false,arm:[64,-30+sw*30],bob:Math.abs(sw)*3});hammer(px+66,g-120+sw*18,1,-40+sw*35);
    tag(2.4,540,L.top+130,'STARTS FAST',true,8.6);tag(10.6,540,L.top+130,'REDOES WORK',false,17.6);tag(18.2,540,L.top+130,'ADAPTS QUICKLY',true,24.4);tag(24.8,540,L.top+130,'ROUGH EDGES',false,29.4);}
  pillShape(170,L.top+40,L.n,{size:24,dark:i===1});const v=i===0?pPlan(t):pDoer(t);if(t<29.6)bar(740,L.top+26,v,i===0?'#fff':AMB);
  add('</g>');}
const W_off=p=>250;

/* ---------- main ---------- */
S.push({s:0,e:END+1,cam:{zoom:0},draw:()=>{const t=T;
  const fin=eio(P(t,29.6,.8));
  [0,1].forEach(i=>lane(i,t));
  add(`<line x1="0" y1="935" x2="1080" y2="935" stroke="#fff" stroke-opacity=".25" stroke-width="3"/>`);
  // hook title
  const ho=1-P(t,2.3,.3);if(ho>0)add(`<g opacity="${ho}"><rect x="70" y="150" width="940" height="110" rx="55" fill="#fff" filter="url(#glow)"/><text x="540" y="226" font-size="50" font-weight="900" letter-spacing="2" text-anchor="middle" fill="#000">PLANNER vs DOER</text></g>`);
  if(t>2.6&&t<29.4)label(540,220,'SAME HOUSE. DIFFERENT WAY.',{size:30,op:.75*P(t,2.6,.4)*(1-P(t,29,.3)),weight:900,sp:.12});
  // the ending: both houses done
  if(fin>0){add(`<rect width="1080" height="1920" fill="#000" opacity="${.35*fin}"/>`);
    [[LN[0].top,'PRECISE.'],[LN[1].top,'CREATIVE.']].forEach(([y,w],j)=>{label(540,y+145,w,{size:48,op:fin,weight:900,sp:.14,fill:AMB});});
    if(t>30.2){const p=back(P(t,30.2,.4));g(`transform="translate(540,230) scale(${p}) translate(-540,-230)"`,()=>{bigText(540,210,'BOTH GOT THERE.',84);});}
    if(t>31.6){add(`<rect x="0" y="880" width="1080" height="150" fill="#000" opacity="${.85*P(t,31.6,.3)}"/>`);bigText(540,950,'PLAN LIKE A PLANNER.',58,P(t,31.6,.3));bigText(540,1015,'MOVE LIKE A DOER.',58,P(t,32.2,.3),AMB);}}
  label(1040,58,'THE NEXT VERSION',{size:16,op:.45,anchor:'end',weight:800});
}});
