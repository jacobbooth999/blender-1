window.__G=g;
/* ============ "WOULD YOU BET ON YOURSELF?" — ~2:20 documentary ============ */
const BEATS=[];function B(s,e,fn,cam={}){BEATS.push({s,e,fn,cam});}
const GG=800, AMBER='#FFB547';
const dark=[[300,250,170,.035],[1650,780,200,.03],[1500,160,110,.03]];

/* ---------- subtitles: bold white, key words in amber ---------- */
const KEY=new Set("WATCH WATCHING WIN DESERVE DESERVED DISCIPLINE HONEST HONESTLY EVERYTHING EXCUSES STANDARDS BET CHANGE BELIEVE NOBODY BUILDING TONIGHT YOURSELF SOMEBODY EXTRAORDINARY ORDINARY FUTURE GRATEFUL DISAPPOINTED DIFFICULT PERFECT QUESTION SACRIFICES WORK NOW VERSION".split(" "));
const SUB=[];TIMING.lines.forEach(ln=>{const w=ln.text.split(' ');const chunks=[];let c=[];w.forEach(x=>{const len=c.join(' ').length;if(c.length>=7||len+x.length>40){chunks.push(c);c=[];}c.push(x);});if(c.length)chunks.push(c);
  const tot=w.join(' ').length;let t=ln.start;chunks.forEach(ch=>{const d=(ln.end-ln.start)*ch.join(' ').length/tot;SUB.push({s:t,e:t+d,w:ch});t+=d;});});
function subtitles(t){const s=SUB.find(x=>t>=x.s-.05&&t<x.e+.12);if(!s)return;const size=46;let html='';
  s.w.forEach((x,k)=>{const k2=x.replace(/[^A-Za-z']/g,'').toUpperCase().replace(/'S$|’S$/,'');html+=`<tspan fill="${KEY.has(k2)?AMBER:'#fff'}">${esc(x.toUpperCase())}${k<s.w.length-1?' ':''}</tspan>`;});
  add(`<text x="960" y="1020" font-size="${size}" font-weight="900" letter-spacing="2" text-anchor="middle" stroke="#000" stroke-width="7" paint-order="stroke">${html}</text>`);}

/* ---------- props ---------- */
function bed(x,g,s=1){add(`<g filter="url(#glowS)" stroke="#fff" stroke-width="4" fill="#0b0b0b"><rect x="${x-260*s}" y="${g-70*s}" width="${520*s}" height="${56*s}" rx="12"/><rect x="${x-260*s}" y="${g-170*s}" width="${28*s}" height="${170*s}" rx="8"/><rect x="${x+232*s}" y="${g-120*s}" width="${28*s}" height="${120*s}" rx="8"/></g>`);}
function sleeper(x,g,s=1,arm=null){g_(`transform="rotate(-90,${x-140*s},${g-70*s})"`,()=>person(x-140*s,g-70*s,.8*s,{ring:false,arm}));
  add(`<path d="M${x-110*s},${g-100*s} Q${x+60*s},${g-136*s} ${x+230*s},${g-104*s} L${x+230*s},${g-70*s} L${x-110*s},${g-70*s} Z" fill="#0b0b0b" stroke="#fff" stroke-width="3.5" filter="url(#glowS)"/>`);}
const g_=(a,f)=>window.__G(a,f);
function alarm(x,y,s,ringing){const sh=ringing?Math.sin(T*60)*5*s:0;icon('clock',x+sh,y,s);if(ringing)add(`<g stroke="#fff" stroke-width="3" opacity=".7" fill="none">${[0,1].map(i=>`<path d="M${x+48*s+i*14},${y-40*s} q12,10 0,22"/><path d="M${x-48*s-i*14},${y-40*s} q-12,10 0,22"/>`).join('')}</g>`);}
function phoneGlow(x,y,s=1){add(`<circle cx="${x}" cy="${y}" r="${90*s}" fill="url(#bk)" fill-opacity=".22"/>`);icon('phone',x,y,s);}
function deskL(x,g,lamp=true){add(`<g filter="url(#glowS)" stroke="#fff" stroke-width="4" fill="#0b0b0b"><rect x="${x-190}" y="${g-160}" width="380" height="20" rx="6"/><line x1="${x-170}" y1="${g-140}" x2="${x-170}" y2="${g}"/><line x1="${x+170}" y1="${g-140}" x2="${x+170}" y2="${g}"/></g>`);
  if(lamp){add(`<path d="M${x+130},${g-160} L${x+130},${g-280} L${x+80},${g-320}" stroke="#fff" stroke-width="4" fill="none"/><path d="M${x+40},${g-330} L${x+120},${g-310} L${x+90},${g-270} Z" fill="#fff"/><polygon points="${x+60},${g-290} ${x+100},${g-280} ${x+20},${g-160} ${x-120},${g-160}" fill="url(#cone)" opacity=".7"/>`);}}
function door(x,g,open=0,label_=null){add(`<rect x="${x-90}" y="${g-300}" width="180" height="300" fill="#141414" stroke="#fff" stroke-width="4" filter="url(#glowS)"/>`);if(open>0)add(`<rect x="${x-90}" y="${g-300}" width="${180*open}" height="300" fill="#fff" fill-opacity="${.55*open}"/>`);else add(`<circle cx="${x+60}" cy="${g-150}" r="7" fill="#fff"/>`);if(label_)label(x,g-320,label_,{size:16,op:.7});}
function rain(op=1){let d='';for(let k=0;k<90;k++){const x=((k*97+T*90)%2100)-80,y=((k*233+T*900)%1200)-60;d+=`<line x1="${x}" y1="${y}" x2="${x-10}" y2="${y+34}"/>`;}add(`<g stroke="#fff" stroke-opacity="${.28*op}" stroke-width="2">${d}</g>`);}
function windowNight(x,y,warm=0){add(`<rect x="${x-120}" y="${y-90}" width="240" height="180" rx="8" fill="${warm>0?'#2a1c0c':'#0a0a0a'}" stroke="#fff" stroke-width="4" filter="url(#glowS)"/><line x1="${x}" y1="${y-90}" x2="${x}" y2="${y+90}" stroke="#fff" stroke-width="3"/><line x1="${x-120}" y1="${y}" x2="${x+120}" y2="${y}" stroke="#fff" stroke-width="3"/>`);
  if(warm<=0){icon('moon',x-60,y-45,.45,.7);}else add(`<circle cx="${x+40}" cy="${y+60}" r="${50*warm}" fill="${AMBER}" opacity="${.6*warm}" filter="url(#blur12)"/>`);}
function shoe(x,y,s=1){add(`<path d="M${x-40*s},${y} L${x-40*s},${y-26*s} Q${x-10*s},${y-30*s} ${x},${y-18*s} L${x+40*s},${y-10*s} Q${x+50*s},${y-4*s} ${x+48*s},${y} Z" fill="#0b0b0b" stroke="#fff" stroke-width="3.5" filter="url(#glowS)"/>`);}
function barbell(x,y,s=1){add(`<g filter="url(#glowS)" stroke="#fff" stroke-width="5" fill="#0b0b0b"><line x1="${x-130*s}" y1="${y}" x2="${x+130*s}" y2="${y}"/><rect x="${x-120*s}" y="${y-40*s}" width="${22*s}" height="${80*s}" rx="5"/><rect x="${x+98*s}" y="${y-40*s}" width="${22*s}" height="${80*s}" rx="5"/></g>`);}
function wave(x0,y0,w,h,u,fn,o={}){return curve(fn,x0,y0,w,h,u,o);}
function stepCard(n,title,t0){const p=P(T,t0,.35),o=1-P(T,t0+2.0,.4);if(p<=0||o<=0)return;add(`<g opacity="${Math.min(p,o)}">`);
  add(`<rect x="0" y="80" width="1920" height="130" fill="#000" opacity=".6"/>`);label(960,128,`STEP ${n}`,{size:24,op:.7});title_(960,190,title,{size:52});add('</g>');cue('impact',t0,.35);}
function title_(x,y,t,o){title(x,y,t,o);}
function onText(t0,t1,lines,{y=420,size=74}={}){const p=P(T,t0,.5)*(1-P(T,t1-.4,.4));if(p<=0)return;add(`<g opacity="${p}"><rect x="0" y="${y-size*1.2}" width="1920" height="${lines.length*size*1.15+size*.8}" fill="#000" opacity=".55"/>`);lines.forEach((l2,i)=>title(960,y+i*size*1.15,l2,{size}));add('</g>');}
function promiseRow(x,y,txt,done){box(x-190,y-45,380,90,{r:16,op:.85});label(x-20,y+8,txt,{size:20,op:1,weight:900});if(done>0)check(x+160,y,1*back(done));}
function meter(x,y,w,v,lab){label(x,y-16,lab,{size:16,op:.75,anchor:'start',weight:900});add(`<rect x="${x}" y="${y}" width="${w}" height="26" rx="13" fill="none" stroke="#fff" stroke-width="2.5"/><rect x="${x+5}" y="${y+5}" width="${Math.max(16,(w-10)*clamp(v))}" height="16" rx="8" fill="#fff"/>`);}
function timeTag(x,y,txt){label(x,y,txt,{size:30,op:.9,weight:900,sp:.12});}

/* ================= V2: shot-based cinematography ================= */
/* ---------- camera ---------- */
function camAt(k){if(T<=k[0][0])return k[0].slice(1);for(let i=0;i<k.length-1;i++){const a=k[i],b=k[i+1];if(T<=b[0]){const u=(b[5]==='lin'?(x=>x):eio)((T-a[0])/Math.max(.001,b[0]-a[0]));return[lerp(a[1],b[1],u),lerp(a[2],b[2],u),lerp(a[3],b[3],u),lerp(a[4]||0,b[4]||0,u)];}}return k[k.length-1].slice(1);}
const FXD=`<filter id="mb" x="-20%" y="-5%" width="140%" height="110%"><feGaussianBlur stdDeviation="34 0"/></filter><filter id="dof" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="7"/></filter><filter id="dof2" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="16"/></filter><filter id="blur30" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="30"/></filter><filter id="sil"><feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0"/></filter>`;
let INSHOT=false,OVER=[];function TXT(f){if(INSHOT)OVER.push(f);else f();}
for(const nm of ['big','head','onText','timeTag']){const orig=window[nm];window[nm]=function(...a){if(INSHOT){OVER.push(()=>orig(...a));return;}orig(...a);};}
function SHOT(a,b,keys,fn,o={}){if(T<a||T>=b)return;add(FXD);const[fx,fy,z,r]=camAt(keys);const wb=o.whip&&T<a+.2?1:0;
  const shake=o.shake?o.shake*(Math.sin(T*71)*.6+Math.sin(T*43)*.4):0;
  INSHOT=true;OVER=[];g_(`transform="translate(${960+shake},${540+shake*.6}) rotate(${r}) scale(${z}) translate(${-fx},${-fy})" ${wb?'filter="url(#mb)"':''}`,fn);INSHOT=false;const ov=OVER;OVER=[];ov.forEach(f=>f());
  if(T<a+.06)add(`<rect width="1920" height="1080" fill="#fff" opacity="${(1-P(T,a,.06))*.08}"/>`);
  cue('whoosh',a,o.whip?.5:.12);}
/* ---------- character animation ---------- */
function actor(x,g,s,pose='idle',o={}){const t=T+(o.ph||0);let arm=null,arm2=null,bob=0,rot=0,sy=1;
  switch(pose){
    case 'idle':bob=Math.sin(t*2.2)*2.5*s;arm=[40,58+Math.sin(t*2.2)*2];break;
    case 'walk':{const c=Math.sin(t*7);bob=Math.abs(Math.cos(t*7))*7*s;arm=[38+c*24,46-Math.abs(c)*12];arm2=[-38+c*24,46-Math.abs(c)*12];rot=3;break;}
    case 'run':{const c=Math.sin(t*11);bob=Math.abs(Math.cos(t*11))*14*s;arm=[58+c*26,-18+c*32];arm2=[-34-c*26,-8-c*32];rot=9;break;}
    case 'type':arm=[96,-38+Math.sin(t*22)*6];arm2=[82,-30+Math.cos(t*19)*6];bob=Math.sin(t*2)*1.5;break;
    case 'lift':{const u=(Math.sin(t*2.6)+1)/2;arm=[105,lerp(-30,-125,u)];arm2=[-105,lerp(-30,-125,u)];bob=-u*5;break;}
    case 'slump':arm=[26,62];arm2=[-26,62];sy=.92;rot=-5;bob=Math.sin(t*1.3)*2;break;
    case 'cheer':arm=[44,-90+Math.sin(t*9)*8];arm2=[-44,-90+Math.cos(t*9)*8];bob=Math.abs(Math.sin(t*6))*10*s;break;
    case 'point':arm=[85,-28];bob=Math.sin(t*2)*2;break;
    case 'think':arm=[14,-34];bob=Math.sin(t*1.6)*1.5;break;
    case 'stretch':{const u=(Math.sin(t*1.8)+1)/2;arm=[lerp(44,95,u),lerp(-92,-40,u)];arm2=[lerp(-44,-95,u),lerp(-92,-40,u)];break;}
    case 'crouch':sy=.76;arm=[60,36];arm2=[-46,40];rot=12;break;
    case 'write':arm=[90,-36+Math.sin(t*14)*4];bob=Math.sin(t*2)*1.5;rot=6;break;}
  if(o.arm)arm=o.arm;if(o.arm2)arm2=o.arm2;if(o.flip)rot=-rot;
  g_(`transform="translate(${x},${g}) rotate(${rot}) scale(1,${sy}) translate(${-x},${-g})" ${o.sil?'filter="url(#sil)"':''}`,()=>person(x,g-bob*0,s,{arm,arm2,bob,op:o.op??1,ring:false,spot:o.spot||false}));}
function hand(x1,y1,x2,y2,w=40){const d=`M${x1},${y1} L${x2},${y2}`;add(`<path d="${d}" stroke="#0b0b0b" stroke-width="${w+10}" stroke-linecap="round"/><path d="${d}" stroke="#efefef" stroke-width="${w}" stroke-linecap="round" filter="url(#glowS)"/>`);}
function fgShoulder(x,y,s=1){add(`<g filter="url(#dof2)" opacity=".95"><circle cx="${x}" cy="${y-260*s}" r="${130*s}" fill="#050505"/><path d="M${x-260*s},${y+200} L${x-260*s},${y-60*s} Q${x-260*s},${y-150*s} ${x-150*s},${y-150*s} L${x+150*s},${y-150*s} Q${x+260*s},${y-150*s} ${x+260*s},${y-60*s} L${x+260*s},${y+200} Z" fill="#050505"/></g>`);
  add(`<g filter="url(#dof)" opacity=".5" fill="none" stroke="#fff" stroke-width="3"><circle cx="${x}" cy="${y-260*s}" r="${130*s}"/></g>`);}
function fgEdge(side,op=.9){const x=side<0?-40:1960;add(`<g filter="url(#dof2)" opacity="${op}"><rect x="${x-140}" y="-50" width="280" height="1200" fill="#030303"/></g>`);}
function bigClock(cx,cy,s,ring,txt='6:00'){const sh=ring?Math.sin(T*60)*6*s:0;add(`<circle cx="${cx+sh}" cy="${cy}" r="${200*s}" fill="url(#bk)" fill-opacity="${ring?.18:.08}"/>`);icon('clock',cx+sh,cy,5*s);
  if(ring)add(`<g stroke="#fff" stroke-width="${6*s}" fill="none" opacity=".8">${[0,1,2].map(i=>`<path d="M${cx+240*s+i*30*s},${cy-170*s} q${30*s},${30*s} 0,${60*s}"/><path d="M${cx-240*s-i*30*s},${cy-170*s} q${-30*s},${30*s} 0,${60*s}"/>`).join('')}</g>`);
  if(txt)label(cx+sh,cy+280*s,txt,{size:60*s,op:.95,weight:900,sp:.08});}
function bigPhone(cx,cy,s,scroll,o={}){const w=380*s,h=720*s;add(`<circle cx="${cx}" cy="${cy}" r="${520*s}" fill="url(#bk)" fill-opacity=".14"/><rect x="${cx-w/2}" y="${cy-h/2}" width="${w}" height="${h}" rx="${46*s}" fill="#0b0b0b" stroke="#fff" stroke-width="${6*s}" filter="url(#glowS)"/>`);
  const id='c'+(uid++);add(`<clipPath id="${id}"><rect x="${cx-w/2+16*s}" y="${cy-h/2+40*s}" width="${w-32*s}" height="${h-80*s}" rx="${20*s}"/></clipPath><g clip-path="url(#${id})">`);
  const ics=o.icons||['trophy','house','dollar','star','dumbbell','smile'];for(let k=0;k<8;k++){const yy=cy-h/2+40*s+(((k*190*s-scroll*600*s)%(8*190*s))+8*190*s)%(8*190*s)-60*s;
    add(`<rect x="${cx-w/2+34*s}" y="${yy}" width="${w-68*s}" height="${160*s}" rx="${14*s}" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="${3*s}"/>`);icon(ics[k%ics.length],cx-w/2+100*s,yy+80*s,.7*s,.85);
    add(`<rect x="${cx-w/2+160*s}" y="${yy+50*s}" width="${150*s}" height="${14*s}" rx="${7*s}" fill="#fff" fill-opacity=".5"/><rect x="${cx-w/2+160*s}" y="${yy+86*s}" width="${100*s}" height="${12*s}" rx="${6*s}" fill="#fff" fill-opacity=".3"/>`);}
  add('</g>');if(o.badge){add(`<circle cx="${cx+w/2-20*s}" cy="${cy-h/2+20*s}" r="${34*s}" fill="#fff"/>`);label(cx+w/2-20*s,cy-h/2+34*s,String(o.badge),{size:34*s,op:1,fill:'#000',weight:900,sp:0});}}
function streetLight(x,g,h=420){add(`<line x1="${x}" y1="${g}" x2="${x}" y2="${g-h}" stroke="#fff" stroke-opacity=".5" stroke-width="4"/><path d="M${x},${g-h} q40,0 50,30" stroke="#fff" stroke-opacity=".5" stroke-width="4" fill="none"/><polygon points="${x+30},${g-h+32} ${x+70},${g-h+32} ${x+150},${g} ${x-50},${g}" fill="url(#cone)" opacity=".5"/>`);}
function sunrise(cx,cy,r,p){add(`<circle cx="${cx}" cy="${cy}" r="${r*2.6}" fill="${AMBER}" opacity="${.16*p}" filter="url(#blur30)"/><circle cx="${cx}" cy="${cy}" r="${r}" fill="#fff" opacity="${.5+.45*p}" filter="url(#glow)"/>`);for(let k=0;k<14;k++){const a=k*Math.PI/7+T*.05;add(`<line x1="${cx+r*1.25*Math.cos(a)}" y1="${cy+r*1.25*Math.sin(a)}" x2="${cx+r*(1.7+.2*p)*Math.cos(a)}" y2="${cy+r*(1.7+.2*p)*Math.sin(a)}" stroke="#fff" stroke-opacity="${.3*p}" stroke-width="5"/>`);}}
function warm(op){add(`<rect width="1920" height="1080" fill="${AMBER}" opacity="${.10*op}" style="mix-blend-mode:overlay"/>`);}
function room(g,win=true,warmW=0){ground(g,1,{op:.35});if(win)windowNight(1500,330,warmW);}
/* ================= BUILD YOUR FUTURE — props ================= */
const BR=[];
function brick(x,y,w,h,t0,{lab=null,hi=false,fall=340,vol=.35,lsize=null}={}){const p=P(T,t0,.3);if(p<=0)return;
  const b=P(T,t0+.3,.22);const yy=p<1?y-fall*(1-p)*(1-p):y-Math.sin(b*Math.PI)*h*.12;
  if(p>=1&&b<1){for(let k=0;k<7;k++){const a=Math.PI+k*Math.PI/6,r=20+b*70;add(`<circle cx="${x+Math.cos(a)*r*1.6}" cy="${y+h/2+Math.sin(a)*r*.35}" r="${3*(1-b)+1}" fill="#fff" opacity="${.7*(1-b)}"/>`);}}
  add(`<rect x="${x-w/2}" y="${yy-h/2}" width="${w}" height="${h}" rx="${Math.min(10,h*.18)}" fill="${hi?'#1d1406':'#0b0b0b'}" stroke="${hi?AMBER:'#fff'}" stroke-width="${hi?5:4}" filter="url(#glowS)"/>`);
  if(lab)label(x,yy+(lsize||Math.min(22,h*.32))*.36,lab,{size:lsize||Math.min(22,h*.32),op:1,weight:900,sp:.12,fill:hi?AMBER:'#fff'});
  cue('brick',t0+.29,vol);}
function wall(x0,g,cols,rows,t0,dt,{w=120,h=56,gap=6,lab=null,from=0}={}){let k=0;for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){if(k>=from){const off=r%2?w/2:0;if(r%2&&c===cols-1){k++;continue;}brick(x0+c*(w+gap)+off,g-h/2-r*(h+gap),w,h-2,t0+(k-from)*dt,{vol:.2,fall:240});}k++;}}
function dust(x,y,t0,n=14,sp=160){const u=P(T,t0,.8);if(u<=0||u>=1)return;for(let k=0;k<n;k++){const a=-Math.PI*(k+.5)/n,r=u*sp*(.6+(k*37%10)/20);add(`<circle cx="${x+Math.cos(a)*r*1.4}" cy="${y+Math.sin(a)*r*.7+u*u*60}" r="${4*(1-u)+1}" fill="#fff" opacity="${.8*(1-u)}"/>`);}}
function globe(cx,cy,r,rot,op=1){add(`<g opacity="${op}"><circle cx="${cx}" cy="${cy}" r="${r*1.5}" fill="url(#bk)" fill-opacity=".12"/><circle cx="${cx}" cy="${cy}" r="${r}" fill="#0a0a0a" stroke="#fff" stroke-width="4" filter="url(#glowS)"/>`);
  let d='';for(let k=0;k<6;k++){const a=(k/6*Math.PI+rot)%Math.PI;const rx=Math.abs(Math.cos(a))*r;d+=`<ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${r}"/>`;}for(let k=1;k<5;k++){const y=cy-r+k*r*2/5;const rx=Math.sqrt(r*r-(y-cy)*(y-cy));d+=`<ellipse cx="${cx}" cy="${y}" rx="${rx}" ry="${rx*.12}"/>`;}
  add(`<g fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="2">${d}</g></g>`);}
function speed(op=1,dir=1){let d='';for(let k=0;k<26;k++){const y=130+(k*131)%820,x=((k*389-T*2600*dir)%2400+2400)%2400-240,l=120+(k*53)%260;d+=`<line x1="${x}" y1="${y}" x2="${x+l}" y2="${y}"/>`;}add(`<g stroke="#fff" stroke-opacity="${.22*op}" stroke-width="3" stroke-linecap="round">${d}</g>`);}
function crack(x,y,s,p,op=1){const pts=[[0,0],[14,22],[-6,44],[18,70],[4,96],[24,124]].map(([a,b])=>[x+a*s,y+b*s]);polyline(pts,p,{sw:4*s,op,glow:'glowS'});}
function stamp(t0,x,y,txt,{rot=-8,size=64,col=null,outAt=null}={}){const p=P(T,t0,.22);if(p<=0)return;if(outAt&&T>outAt+.25)return;const o=outAt?1-P(T,outAt,.25):1;const sc=lerp(2.2,1,eo(p));const c=col||'#fff';const w=txt.length*size*.72+60;
  add(`<g opacity="${Math.min(1,p*2)*o}" transform="translate(${x},${y}) rotate(${rot}) scale(${sc})"><rect x="${-w/2}" y="${-size*.85}" width="${w}" height="${size*1.4}" rx="12" fill="#000" fill-opacity=".55" stroke="${c}" stroke-width="7"/><text x="0" y="${size*.36}" font-size="${size}" font-weight="900" fill="${c}" text-anchor="middle" letter-spacing="${size*.06}">${esc(txt)}</text></g>`);cue('impact',t0+.18,.55);}
function chair(x,g,s=1){add(`<g stroke="#fff" stroke-width="4" fill="#0b0b0b" filter="url(#glowS)"><rect x="${x-46*s}" y="${g-90*s}" width="${92*s}" height="16"/><line x1="${x-40*s}" y1="${g-74*s}" x2="${x-40*s}" y2="${g}"/><line x1="${x+40*s}" y1="${g-74*s}" x2="${x+40*s}" y2="${g}"/><rect x="${x+30*s}" y="${g-190*s}" width="16" height="${110*s}"/></g>`);}
function clockSpin(x,y,s,sp){add(`<circle cx="${x}" cy="${y}" r="${80*s}" fill="#0b0b0b" stroke="#fff" stroke-width="5" filter="url(#glowS)"/>`);const a1=T*sp,a2=T*sp/12;
  add(`<line x1="${x}" y1="${y}" x2="${x+Math.sin(a1)*62*s}" y2="${y-Math.cos(a1)*62*s}" stroke="#fff" stroke-width="5" stroke-linecap="round"/><line x1="${x}" y1="${y}" x2="${x+Math.sin(a2)*40*s}" y2="${y-Math.cos(a2)*40*s}" stroke="#fff" stroke-width="7" stroke-linecap="round"/>`);
  for(let k=0;k<12;k++){const a=k*Math.PI/6;add(`<circle cx="${x+Math.sin(a)*70*s}" cy="${y-Math.cos(a)*70*s}" r="3" fill="#fff" opacity=".6"/>`);}}
function mountain(cx,g,w,h,op=1){add(`<path d="M${cx-w/2},${g} L${cx-w*.12},${g-h*.72} L${cx-w*.02},${g-h*.6} L${cx+w*.1},${g-h} L${cx+w/2},${g} Z" fill="#0b0b0b" stroke="#fff" stroke-opacity="${op}" stroke-width="5" stroke-linejoin="round" filter="url(#glowS)"/><path d="M${cx+w*.02},${g-h*.84} L${cx+w*.1},${g-h} L${cx+w*.17},${g-h*.82}" stroke="#fff" stroke-opacity="${op*.8}" stroke-width="4" fill="none"/>`);}
function tower(cx,g,floors,p,{w=300,fh=90,lit=1,ghost=false}={}){const n=Math.floor(floors*clamp(p)+1e-6);for(let i=0;i<n;i++){const y=g-(i+1)*fh;const ww=w-i*8;
    add(`<rect x="${cx-ww/2}" y="${y}" width="${ww}" height="${fh-6}" rx="6" fill="${ghost?'none':'#0b0b0b'}" stroke="#fff" stroke-opacity="${ghost?.3:1}" stroke-width="4" ${ghost?'stroke-dasharray="10 10"':'filter="url(#glowS)"'}/>`);
    if(!ghost)for(let k=0;k<4;k++){const on=((i*4+k)*7%10)/10<lit;add(`<rect x="${cx-ww/2+24+k*(ww-48)/4}" y="${y+22}" width="${(ww-48)/4-18}" height="${fh-50}" rx="4" fill="${on?AMBER:'#222'}" opacity="${on?.85:1}"/>`);}}
  if(p>=1&&!ghost){add(`<path d="M${cx-w/2+floors*4-20},${g-floors*fh} L${cx},${g-floors*fh-90} L${cx+w/2-floors*4+20},${g-floors*fh}" fill="none" stroke="#fff" stroke-width="5" filter="url(#glowS)"/>`);}}
function blueprint(op=1){let d='';for(let x=0;x<=1920;x+=80)d+=`M${x},0 L${x},1080 `;for(let y=0;y<=1080;y+=80)d+=`M0,${y} L1920,${y} `;add(`<path d="${d}" stroke="#fff" stroke-opacity="${.06*op}" stroke-width="1.5"/>`);}
function hammer(x,y,s,rot){add(`<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})" filter="url(#glowS)"><rect x="-8" y="-10" width="16" height="120" rx="6" fill="#efefef"/><rect x="-44" y="-38" width="88" height="34" rx="8" fill="#0b0b0b" stroke="#fff" stroke-width="5"/></g>`);}
function keyIcon(x,y,s,op=1){add(`<g transform="translate(${x},${y}) scale(${s})" opacity="${op}" filter="url(#glow)"><circle cx="-70" cy="0" r="44" fill="none" stroke="${AMBER}" stroke-width="16"/><path d="M-26,0 L90,0 M60,0 L60,34 M84,0 L84,26" stroke="${AMBER}" stroke-width="16" stroke-linecap="round" fill="none"/></g>`);}
function flash(t0,op=.6,d=.18){const u=P(T,t0,d);if(u>0&&u<1)add(`<rect width="1920" height="1080" fill="#fff" opacity="${op*(1-u)}"/>`);}
function grey(op){add(`<rect width="1920" height="1080" fill="#000" opacity="${.35*op}"/>`);}
function ticket(x,y,s,txt,rot=0){add(`<g transform="translate(${x},${y}) rotate(${rot}) scale(${s})"><rect x="-120" y="-60" width="240" height="120" rx="14" fill="#0b0b0b" stroke="#fff" stroke-width="5" filter="url(#glowS)"/><line x1="-60" y1="-60" x2="-60" y2="60" stroke="#fff" stroke-dasharray="8 8" stroke-width="3"/><text x="30" y="16" font-size="44" font-weight="900" fill="#fff" text-anchor="middle">${txt}</text></g>`);}
function fork(x,g,p,{l='QUIT',r='IMPROVE',pick=0}={}){add(`<path d="M${x},${g} L${x},${g-120} L${x-260},${g-360} M${x},${g-120} L${x+260},${g-360}" stroke="#fff" stroke-width="14" stroke-linecap="round" fill="none" opacity=".9" filter="url(#glowS)"/>`);
  pillShape(x-300,g-400,l,{size:24,dark:pick<=0});pillShape(x+300,g-400,r,{size:24,dark:pick<=0?true:false});}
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
