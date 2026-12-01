/* THE HITMAN: city-chase extension for the KazChart engine.
 * Loaded after engine.js. It adds custom element types (city sets, character
 * rigs, props) and a per-shot camera. Each frame it draws them into SVG and
 * hands them to the engine as its raw `svg` element, so the engine's captions,
 * stamps, vignette and grain still apply on top.
 *
 * Any numeric field may be keyframed: [[t, value, ease?], ...] with t in
 * seconds from shot start; ease is 'lin' | 'out' | 'step' (default in-out).
 * Shot-level: cam: {x, y, zoom}, shake: amplitude keys.
 */
(function () {
  const K = window.KZ, baseRender = K.render;
  const OL = '#14171a', SW = 4;
  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, k) => a + (b - a) * k;
  const ease = k => { k = clamp(k); return k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2; };
  const easeOut = k => 1 - Math.pow(1 - clamp(k), 3);
  const rad = d => d * Math.PI / 180;
  const f = n => (+n).toFixed(1);
  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
  function rng(seed) { let s = seed >>> 0 || 1; return () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296; }
  let uid = 0; const id = p => p + (uid++);

  function kv(v, t) {
    if (!Array.isArray(v) || !Array.isArray(v[0])) return v;
    if (t <= v[0][0]) return v[0][1];
    for (let i = 0; i < v.length - 1; i++) {
      const a = v[i], b = v[i + 1];
      if (t < b[0]) {
        if (typeof a[1] !== 'number' || b[2] === 'step') return a[1];
        const k = (t - a[0]) / (b[0] - a[0]);
        return lerp(a[1], b[1], b[2] === 'lin' ? k : b[2] === 'out' ? easeOut(k) : ease(k));
      }
    }
    return v[v.length - 1][1];
  }
  const life = (e, t) => {
    let a = e.t0 != null ? easeOut((t - e.t0) / (e.fade || .3)) : 1;
    if (e.t1 != null) a *= 1 - easeOut((t - e.t1) / (e.fade || .3));
    return clamp(a) * (kv(e.opacity, t) ?? 1);
  };
  function polyAt(pts, k) { // point at fraction k along a polyline
    const L = []; let tot = 0;
    for (let i = 1; i < pts.length; i++) { const d = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); L.push(d); tot += d; }
    let d = clamp(k) * tot;
    for (let i = 0; i < L.length; i++) { if (d <= L[i]) { const q = d / L[i]; return [lerp(pts[i][0], pts[i + 1][0], q), lerp(pts[i][1], pts[i + 1][1], q), i]; } d -= L[i]; }
    const p = pts[pts.length - 1]; return [p[0], p[1], pts.length - 2];
  }
  const polyD = pts => 'M' + pts.map(p => f(p[0]) + ',' + f(p[1])).join(' L');
  function polyUpTo(pts, k) { const p = polyAt(pts, k); return [...pts.slice(0, p[2] + 1), [p[0], p[1]]]; }

  /* ================= characters ================= */
  const OUTFIT = {
    runner: { skin: '#e3b58e', hair: '#4a2c1a', top: '#f5a623', topD: '#c47a12', leg: '#2e3d4f', legD: '#1f2a36', shoe: '#ececec', ol: OL, sw: SW },
    hitman: { skin: '#d8bca6', hair: '#0e0f11', top: '#1d2025', topD: '#0d0f11', leg: '#272b30', legD: '#17191c', shoe: '#070707', tie: '#d63a33', shirt: '#e9e9e9', ol: OL, sw: SW, coat: true },
    driver: { skin: '#b9835c', hair: '#1e1612', top: '#3a7d6a', topD: '#285a4c', leg: '#3b3f44', legD: '#26292c', shoe: '#222', ol: OL, sw: SW },
  };
  const flatOutfit = c => ({ skin: c, hair: c, top: c, topD: c, leg: c, legD: c, shoe: c, ol: 'none', sw: 0, flat: true });
  const pt = (p, a, l) => [p[0] + Math.sin(rad(a)) * l, p[1] + Math.cos(rad(a)) * l]; // a: 0 = down, + = forward
  function seg(points, w, col, o) {
    const d = polyD(points);
    let s = o.sw ? `<path d="${d}" fill="none" stroke="${o.ol}" stroke-width="${w + o.sw * 2}" stroke-linecap="round" stroke-linejoin="round"/>` : '';
    return s + `<path d="${d}" fill="none" stroke="${col}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
  }
  function ik(A, T, l1, l2, sgn) {
    const dx = T[0] - A[0], dy = T[1] - A[1]; const d = Math.min(Math.hypot(dx, dy), l1 + l2 - .01);
    const a = Math.atan2(dy, dx), b = Math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1));
    return [A[0] + Math.cos(a + sgn * b) * l1, A[1] + Math.sin(a + sgn * b) * l1];
  }
  function pose(name, ph) {
    const leg = (p, A, Kb, base) => { const th = A * Math.sin(p); return [th, th - base - Kb * Math.max(0, Math.cos(p))]; };
    const s = Math.sin(ph), P = Math.PI;
    switch (name) {
      case 'run': return { lean: 17, legs: [leg(ph + P, 48, 105, 14), leg(ph, 48, 105, 14)], arms: [[42 * s, 42 * s + 100], [-42 * s, -42 * s + 100]] };
      case 'sprint': return { lean: 24, legs: [leg(ph + P, 55, 115, 16), leg(ph, 55, 115, 16)], arms: [[50 * s, 50 * s + 100], [-50 * s, -50 * s + 100]] };
      case 'walk': return { lean: 2, legs: [leg(ph + P, 24, 40, 4), leg(ph, 24, 40, 4)], arms: [[16 * s, 16 * s + 14], [-16 * s, -16 * s + 14]] };
      case 'stand': return { lean: 0, legs: [[-4, -4], [5, 5]], arms: [[-5, 4], [5, 12]] };
      case 'brace': return { lean: -14, legs: [[-24, -24], [28, 8]], arms: [[110, 150], [130, 165]], headTilt: -10 };
      case 'lean': return { lean: -8, legs: [[6, 0], [14, 8]], arms: [[-4, 2], [4, 8]], headTilt: 22, breathe: true };
      case 'bend': return { lean: 38, legs: [[-6, -10], [10, 0]], arms: [[60, 40], [70, 50]], headTilt: -30, breathe: true };
      case 'sit': return { lean: -28, hipY: -26, legs: [[118, 28], [126, 36]], arms: [[-38, -38], [-30, -30]] };
      case 'crouch': return { lean: 26, legs: [[112, -18], [122, -10]], arms: [[60, 20], [40, 100]], handF: 'mouth' };
      case 'phone': return { lean: 0, legs: [[-4, -4], [5, 5]], arms: [[-5, 4], [0, 0]], handF: 'ear' };
      case 'dive': return { lean: 70, legs: [[-30, -60], [10, -40]], arms: [[150, 160], [160, 170]] };
      default: return pose('stand', ph);
    }
  }
  function head(o, ot, look, threat, face) {
    const sw = ot.sw;
    let s = `<g transform="scale(${look ? -1 : 1} 1)">`;
    if (o.outfit === 'runner' && !ot.flat) s += `<path d="M-30,10 C-48,-10 -40,-38 -20,-30" fill="${ot.topD}" stroke="${ot.ol}" stroke-width="${sw}"/>`; // hood
    s += `<circle r="30" fill="${ot.skin}" stroke="${ot.ol}" stroke-width="${sw}"/>`;
    if (ot.flat) return s + '</g>';
    s += `<path d="M27,-2 L36,8 L27,12" fill="${ot.skin}" stroke="${ot.ol}" stroke-width="${sw * .8}" stroke-linejoin="round"/>`; // nose
    if (o.outfit === 'hitman') {
      s += `<path d="M-31,4 C-36,-30 -10,-40 18,-34 C30,-30 33,-20 31,-12 C14,-22 -6,-20 -18,-8 Z" fill="${ot.hair}" stroke="${ot.ol}" stroke-width="${sw}" stroke-linejoin="round"/>`;
      s += `<path d="M6,-12 L24,-9" stroke="${ot.ol}" stroke-width="5" stroke-linecap="round"/>`;
      s += threat ? `<circle cx="16" cy="-1" r="9" fill="#ff2a2a" opacity=".45"/><circle cx="16" cy="-1" r="4" fill="#ff4a3a"/>` : `<path d="M10,-1 L21,-1" stroke="${ot.ol}" stroke-width="4" stroke-linecap="round"/>`;
      s += `<path d="M14,17 L26,16" stroke="${ot.ol}" stroke-width="3" stroke-linecap="round"/>`;
    } else {
      s += `<path d="M-31,6 C-40,-28 -12,-44 14,-36 C22,-42 34,-34 30,-22 C26,-14 20,-20 14,-16 C8,-24 0,-18 -6,-14 C-10,-6 -16,0 -20,8 Z" fill="${ot.hair}" stroke="${ot.ol}" stroke-width="${sw}" stroke-linejoin="round"/>`;
      if (face === 'scared') s += `<ellipse cx="15" cy="-2" rx="7" ry="9" fill="#fff" stroke="${ot.ol}" stroke-width="2.5"/><circle cx="18" cy="-1" r="3.2" fill="${ot.ol}"/><path d="M6,-17 L22,-20" stroke="${ot.ol}" stroke-width="4" stroke-linecap="round"/><ellipse cx="20" cy="18" rx="5" ry="6" fill="#3a1414"/>`;
      else if (face === 'relief') s += `<path d="M9,-1 Q15,4 21,-1" fill="none" stroke="${ot.ol}" stroke-width="3.5" stroke-linecap="round"/><path d="M14,17 Q20,20 25,16" fill="none" stroke="${ot.ol}" stroke-width="3" stroke-linecap="round"/>`;
      else s += `<circle cx="16" cy="-2" r="4.5" fill="${ot.ol}"/><path d="M7,-14 L22,-14" stroke="${ot.ol}" stroke-width="4" stroke-linecap="round"/><path d="M15,17 L25,15" stroke="${ot.ol}" stroke-width="3" stroke-linecap="round"/>`;
      s += `<circle cx="-4" cy="4" r="6" fill="${ot.skin}" stroke="${ot.ol}" stroke-width="${sw * .7}"/>`;
    }
    return s + '</g>';
  }
  function figure(o, t) {
    const ot = OUTFIT[o.outfit] || flatOutfit(o.outfit || '#2b5163');
    const pname = kv(o.pose || 'stand', t);
    const ph = (o.ph0 || 0) + t * (o.speed || ({ run: 11, sprint: 13, walk: 6.2 }[pname] || 6));
    const P = pose(pname, ph);
    const TL = 88, SL = 88, UA = 62, FA = 60;
    const footRel = ([th, sh]) => pt(pt([0, 0], th, TL), sh, SL);
    const hipY = P.hipY ?? -Math.max(...P.legs.map(l => footRel(l)[1]));
    const H0 = [0, hipY + (P.breathe ? Math.sin(t * 7) * 2 : 0)];
    const lean = P.lean + (P.breathe ? Math.sin(t * 7) * 2 : 0);
    const S = pt(H0, 180 - lean, 120), headC = pt(S, 180 - lean - (P.headTilt || 0) * .3, 46);
    const sh = [S[0] - Math.sin(rad(lean)) * 8, S[1] + 10];
    const legPts = l => { const k = pt(H0, l[0], TL); return [H0, k, pt(k, l[1], SL)]; };
    const armPts = (a, which) => {
      if (which && P.handF) {
        const T = P.handF === 'mouth' ? [headC[0] + 22, headC[1] + 16] : [headC[0] - 2, headC[1] + 6];
        return [sh, ik(sh, T, UA, FA, P.handF === 'mouth' ? 1 : -1), T];
      }
      const e = pt(sh, a[0], UA); return [sh, e, pt(e, a[1], FA)];
    };
    const shoe = (pts, col) => { const p = pts[2]; return `<ellipse cx="${f(p[0] + 12)}" cy="${f(p[1] - 7)}" rx="22" ry="10" fill="${col}" stroke="${ot.ol}" stroke-width="${ot.sw}"/>`; };
    const hand = (pts) => { const p = pts[2]; return `<circle cx="${f(p[0])}" cy="${f(p[1])}" r="10" fill="${ot.skin}" stroke="${ot.ol}" stroke-width="${ot.sw * .8}"/>`; };
    const lb = legPts(P.legs[0]), lf = legPts(P.legs[1]), ab = armPts(P.arms[0], false), af = armPts(P.arms[1], true);
    const lw = ot.coat ? 25 : 27;
    let s = '';
    s += seg(ab, 19, ot.topD, ot) + hand(ab);
    s += seg(lb, lw, ot.legD, ot) + shoe(lb, ot.flat ? ot.shoe : (ot.coat ? ot.shoe : '#cfcfcf'));
    if (ot.coat) {
      s += seg(lf, lw, ot.leg, ot) + shoe(lf, ot.shoe);
      const u = [Math.sin(rad(lean)), -Math.cos(rad(lean))], n = [Math.cos(rad(lean)), Math.sin(rad(lean))];
      const sway = (P.legs[1][0] - P.legs[0][0]) * .35;
      const at = (b, du, dn) => [b[0] + u[0] * du + n[0] * dn, b[1] + u[1] * du + n[1] * dn];
      const pts = [at(S, 4, -30), at(S, 4, 30), at(H0, 0, 32), at(H0, -92, 40 + sway), at(H0, -96, -34 + sway * .6), at(H0, 0, -32)];
      s += `<path d="${polyD(pts)} Z" fill="${ot.top}" stroke="${ot.ol}" stroke-width="${ot.sw}" stroke-linejoin="round"/>`;
      s += `<path d="${polyD([at(S, 2, 26), at(S, -40, 30), at(S, -40, 22)])} Z" fill="${ot.shirt}"/>`;
      s += `<path d="${polyD([at(S, -2, 29), at(S, -62, 31)])}" stroke="${ot.tie}" stroke-width="6"/>`;
      s += `<path d="${polyD([at(S, 0, 18), at(S, -60, 34)])}" stroke="#000" stroke-opacity=".5" stroke-width="3" fill="none"/>`;
    } else {
      s += seg([H0, S], 58, ot.top, ot);
      if (!ot.flat) s += `<path d="${polyD([pt(H0, 180 - lean, 20), pt(S, 0, 4)])}" stroke="${ot.topD}" stroke-width="3" transform="translate(${f(Math.cos(rad(lean)) * 22)} 0)"/>`;
      s += seg(lf, lw, ot.leg, ot) + shoe(lf, ot.flat ? ot.shoe : '#ececec');
    }
    s += seg(af, 19, ot.top, ot) + hand(af);
    if (P.handF === 'ear' && !ot.flat) { const p = af[2]; s += `<rect x="${f(p[0] - 4)}" y="${f(p[1] - 26)}" width="12" height="30" rx="3" fill="#111" stroke="${ot.ol}" stroke-width="2"/>`; }
    const look = kv(o.look || 0, t) > .5;
    s += `<g transform="translate(${f(headC[0])} ${f(headC[1])}) rotate(${f((P.headTilt || 0) * .6)})">${head(o, ot, look, kv(o.threat || 0, t) > .5, o.face && kv(o.face, t))}</g>`;
    if (pname === 'crouch' && !ot.flat) s += seg(af, 19, ot.top, ot) + hand(af); // hand over the mouth sits in front
    return s;
  }
  function hitFront(o, t) { // front view, feet at 0,0
    const ot = OUTFIT.hitman, walk = kv(o.walk || 0, t), w = Math.sin(t * 6.2) * walk;
    const eyesUp = kv(o.eyesUp ?? 1, t), threat = kv(o.threat || 0, t) > .5;
    let s = `<g transform="translate(0 ${f(-Math.abs(w) * 6)})">`;
    s += `<rect x="-38" y="-190" width="30" height="${f(190 - w * 10)}" fill="${ot.leg}" stroke="${OL}" stroke-width="${SW}"/><rect x="8" y="-190" width="30" height="${f(190 + w * 10)}" fill="${ot.legD}" stroke="${OL}" stroke-width="${SW}"/>`;
    s += `<ellipse cx="-24" cy="${f(-4 - w * 10)}" rx="22" ry="11" fill="#070707" stroke="${OL}" stroke-width="${SW}"/><ellipse cx="24" cy="${f(-4 + w * 10)}" rx="22" ry="11" fill="#070707" stroke="${OL}" stroke-width="${SW}"/>`;
    s += `<path d="M-60,-330 L-84,-150 L-70,-120 L-58,-140 L-50,-300 Z" fill="${ot.topD}" stroke="${OL}" stroke-width="${SW}" stroke-linejoin="round"/><path d="M60,-330 L84,-150 L70,-120 L58,-140 L50,-300 Z" fill="${ot.topD}" stroke="${OL}" stroke-width="${SW}" stroke-linejoin="round"/>`;
    s += `<circle cx="-76" cy="-118" r="12" fill="${ot.skin}" stroke="${OL}" stroke-width="3"/><circle cx="76" cy="-118" r="12" fill="${ot.skin}" stroke="${OL}" stroke-width="3"/>`;
    s += `<path d="M-62,-336 C-30,-346 30,-346 62,-336 L70,-130 L-70,-130 Z" fill="${ot.top}" stroke="${OL}" stroke-width="${SW}" stroke-linejoin="round"/>`;
    s += `<path d="M-24,-340 L0,-262 L24,-340 Z" fill="${ot.shirt}"/><path d="M0,-326 L-7,-318 L0,-262 L7,-318 Z" fill="${ot.tie}"/>`;
    s += `<path d="M-26,-342 L0,-262 L-6,-130 M26,-342 L0,-262" stroke="#000" stroke-opacity=".55" stroke-width="3" fill="none"/>`;
    s += `<rect x="-14" y="-362" width="28" height="24" fill="${ot.skin}" stroke="${OL}" stroke-width="3"/>`;
    s += `<g transform="translate(0 -394)"><ellipse rx="34" ry="38" fill="${ot.skin}" stroke="${OL}" stroke-width="${SW}"/>`;
    s += `<path d="M-35,-4 C-40,-44 40,-48 35,-4 C30,-26 -30,-26 -35,-4 Z" fill="${ot.hair}" stroke="${OL}" stroke-width="${SW}" stroke-linejoin="round"/>`;
    const ey = lerp(6, 0, eyesUp);
    s += `<path d="M-22,${f(-10 + ey * .3)} L-6,${f(-5 + ey * .3)} M22,${f(-10 + ey * .3)} L6,${f(-5 + ey * .3)}" stroke="${OL}" stroke-width="5" stroke-linecap="round"/>`;
    s += threat ? `<circle cx="-13" cy="${f(4 + ey)}" r="10" fill="#ff2a2a" opacity=".45"/><circle cx="13" cy="${f(4 + ey)}" r="10" fill="#ff2a2a" opacity=".45"/><circle cx="-13" cy="${f(4 + ey)}" r="4.5" fill="#ff4a3a"/><circle cx="13" cy="${f(4 + ey)}" r="4.5" fill="#ff4a3a"/>`
      : `<circle cx="-13" cy="${f(4 + ey)}" r="4.5" fill="${OL}"/><circle cx="13" cy="${f(4 + ey)}" r="4.5" fill="${OL}"/>`;
    s += `<path d="M-10,24 L10,24" stroke="${OL}" stroke-width="3.5" stroke-linecap="round"/></g></g>`;
    return s;
  }
  function flatFront(col, sc) { return `<g transform="scale(${sc})"><rect x="-34" y="-190" width="68" height="190" rx="10" fill="${col}"/><path d="M-56,-330 C-30,-344 30,-344 56,-330 L60,-160 L-60,-160 Z" fill="${col}"/><circle cy="-380" r="34" fill="${col}"/></g>`; }

  /* ================= sets & props ================= */
  const X = {};
  const PAL = { wall: '#2b6273', line: '#22505d', stripe: '#cdbf98', ceil: '#0a161d', floor: '#11262e', skirt: '#0b1a20' };
  X.figure = (e, t) => {
    const lt = t - (e.t0 || 0);
    let x = kv(e.x, t), y = kv(e.y ?? 880, t);
    if (e.along) { const a = e.along; y = a.y0 + (x - a.x0) * (a.y1 - a.y0) / (a.x1 - a.x0); }
    const sc = kv(e.scale ?? 1, t), rot = kv(e.rot || 0, t), flip = kv(e.flip || 0, t) > .5 ? -1 : 1;
    return `<g transform="translate(${f(x)} ${f(y)}) rotate(${f(rot)}) scale(${f(sc * flip)} ${f(sc)})">${figure(e, lt)}</g>`;
  };
  X.hitFront = (e, t) => `<g transform="translate(${f(kv(e.x, t))} ${f(kv(e.y, t))}) scale(${f(kv(e.scale ?? 1, t))})">${hitFront(e, t)}</g>`;
  X.crowd = (e, t) => { // flat walking silhouettes
    const r = rng(e.seed || 3), cols = e.colors || ['#24495a', '#2c5568', '#1e3d4b', '#335d70'];
    let s = '';
    for (let i = 0; i < (e.n || 8); i++) {
      const x0 = lerp(e.x0 ?? -200, e.x1 ?? 2100, r()), vx = (e.vx ?? 60) * (.6 + r() * .8) * (r() < (e.leftShare ?? .5) ? -1 : 1);
      const sc = lerp(e.smin ?? .9, e.smax ?? 1.05, r()), col = cols[Math.floor(r() * cols.length)], ph0 = r() * 6;
      const x = x0 + vx * t, y = (e.y ?? 880) + (r() - .5) * (e.dy || 0);
      s += `<g transform="translate(${f(x)} ${f(y)}) scale(${f(sc * (vx < 0 ? -1 : 1))} ${f(sc)})">${figure({ outfit: col, pose: e.pose || 'walk', ph0, speed: 5 + r() * 2 }, t)}</g>`;
    }
    return s;
  };
  function tilePattern(pid, w, h, fill, line) {
    return `<pattern id="${pid}" width="${w}" height="${h}" patternUnits="userSpaceOnUse"><rect width="${w}" height="${h}" fill="${fill}"/><path d="M0,0.5 H${w} M0.5,0 V${h}" stroke="${line}" stroke-width="2"/></pattern>`;
  }
  function poster(x, y, w, h, seed) {
    const r = rng(seed), hue = ['#d65a3a', '#e3b04b', '#3a8fb0', '#6aa77a', '#c9c2b0', '#8c5aa8'];
    let s = `<rect x="${x - 8}" y="${y - 8}" width="${w + 16}" height="${h + 16}" fill="#0c1418" stroke="${OL}" stroke-width="3"/><rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${hue[Math.floor(r() * 6)]}"/>`;
    s += `<circle cx="${x + w * (.3 + r() * .4)}" cy="${y + h * .38}" r="${w * (.18 + r() * .14)}" fill="${hue[Math.floor(r() * 6)]}" opacity=".9"/>`;
    s += `<rect x="${x + 16}" y="${y + h * .72}" width="${w * .7}" height="12" fill="#fff" opacity=".85"/><rect x="${x + 16}" y="${y + h * .72 + 22}" width="${w * .45}" height="8" fill="#fff" opacity=".6"/>`;
    return s;
  }
  function sign(x, y, text, o = {}) {
    const w = o.w || text.length * 22 + 70;
    return `<g transform="translate(${x} ${y})"><path d="M${w * .2},-40 V-12 M${w * .8},-40 V-12" stroke="#0a0f12" stroke-width="5"/><rect x="0" y="-12" width="${w}" height="54" rx="4" fill="${o.bg || '#0f1518'}" stroke="${OL}" stroke-width="3"/>
      <text x="${w / 2}" y="24" font-family="Poppins" font-weight="700" font-size="28" fill="${o.fg || '#f2e35b'}" text-anchor="middle">${esc(text)}</text></g>`;
  }
  X.corridor = (e, t) => {
    const x0 = e.x0 ?? -800, x1 = e.x1 ?? 3200, ceil = e.ceil ?? 150, fl = e.floor ?? 880, pid = id('tl');
    let s = `<defs>${tilePattern(pid, 64, 32, PAL.wall, PAL.line)}<linearGradient id="${pid}c" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#eef6f2" stop-opacity=".16"/><stop offset="1" stop-color="#eef6f2" stop-opacity="0"/></linearGradient></defs>`;
    s += `<rect x="${x0}" y="${ceil}" width="${x1 - x0}" height="${fl - ceil}" fill="url(#${pid})"/>`;
    s += `<rect x="${x0}" y="${ceil + (fl - ceil) * .52}" width="${x1 - x0}" height="26" fill="${PAL.stripe}"/><rect x="${x0}" y="${ceil + (fl - ceil) * .52 + 26}" width="${x1 - x0}" height="8" fill="#1a3d48"/>`;
    for (let x = x0 + 260, i = 0; x < x1; x += 760, i++) if (!(e.noPosters || []).includes(i)) s += poster(x, ceil + 120, 230, 300, i * 7 + (e.seed || 1));
    s += `<rect x="${x0}" y="0" width="${x1 - x0}" height="${ceil}" fill="${PAL.ceil}"/><rect x="${x0}" y="${ceil - 6}" width="${x1 - x0}" height="10" fill="#060c10"/>`;
    for (let x = x0 + 100; x < x1; x += 560) s += `<path d="M${x},${ceil} L${x + 260},${ceil} L${x + 420},${fl} L${x - 160},${fl} Z" fill="url(#${pid}c)"/><rect x="${x}" y="${ceil - 22}" width="260" height="14" rx="6" fill="#f4f7ef" stroke="${OL}" stroke-width="3"/>`;
    (e.signs || []).forEach(g => { s += sign(g.x, ceil + 50, g.text, g); });
    s += `<rect x="${x0}" y="${fl - 14}" width="${x1 - x0}" height="14" fill="${PAL.skirt}"/><rect x="${x0}" y="${fl}" width="${x1 - x0}" height="${1300 - fl}" fill="${PAL.floor}"/>`;
    for (let x = x0 + 200; x < x1; x += 560) s += `<ellipse cx="${x + 130}" cy="${fl + 60}" rx="220" ry="16" fill="#cfe4e6" opacity=".05"/>`;
    s += `<path d="M${x0},${fl + 2} H${x1}" stroke="${OL}" stroke-width="4"/>`;
    return s;
  };
  X.corridorPersp = (e, t) => {
    const bx0 = 820, bx1 = 1100, by0 = 330, by1 = 600, pid = id('cp');
    const L = -300, R = 2220, T = -200, B = 1380;
    const D = d => 1 - 1 / (1 + d * 2.2); // depth easing toward the back
    let s = `<defs><linearGradient id="${pid}f" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#0d2028"/><stop offset="1" stop-color="#1d4350"/></linearGradient>
      <radialGradient id="${pid}b" cx=".5" cy=".5" r=".7"><stop offset="0" stop-color="#5d9aa6"/><stop offset="1" stop-color="#2f6675"/></radialGradient></defs>`;
    s += `<path d="M${L},${T} L${bx0},${by0} L${bx0},${by1} L${L},${B} Z" fill="${PAL.wall}"/><path d="M${R},${T} L${bx1},${by0} L${bx1},${by1} L${R},${B} Z" fill="#265766"/>`;
    s += `<path d="M${L},${T} L${R},${T} L${bx1},${by0} L${bx0},${by0} Z" fill="${PAL.ceil}"/><path d="M${L},${B} L${bx0},${by1} L${bx1},${by1} L${R},${B} Z" fill="url(#${pid}f)"/>`;
    for (let k = 0; k <= 1.001; k += 1 / 14) { // horizontal tile rows converge
      s += `<path d="M${L},${f(lerp(T, B, k))} L${bx0},${f(lerp(by0, by1, k))} M${R},${f(lerp(T, B, k))} L${bx1},${f(lerp(by0, by1, k))}" stroke="${PAL.line}" stroke-width="2"/>`;
    }
    for (let i = 1; i < 26; i++) { const d = D(i / 3); s += `<path d="M${f(lerp(L, bx0, d))},${f(lerp(T, by0, d))} L${f(lerp(L, bx0, d))},${f(lerp(B, by1, d))} M${f(lerp(R, bx1, d))},${f(lerp(T, by0, d))} L${f(lerp(R, bx1, d))},${f(lerp(B, by1, d))}" stroke="${PAL.line}" stroke-width="${f(2.5 - d * 1.5)}"/>`; }
    const k1 = .56, k2 = .6;
    s += `<path d="M${L},${f(lerp(T, B, k1))} L${bx0},${f(lerp(by0, by1, k1))} L${bx0},${f(lerp(by0, by1, k2))} L${L},${f(lerp(T, B, k2))} Z M${R},${f(lerp(T, B, k1))} L${bx1},${f(lerp(by0, by1, k1))} L${bx1},${f(lerp(by0, by1, k2))} L${R},${f(lerp(T, B, k2))} Z" fill="${PAL.stripe}" opacity=".85"/>`;
    for (let i = 0; i < 9; i++) { const d = D(i / 1.6 + .15), cy = lerp(T + 60, by0, d), w = lerp(260, 40, d), h = lerp(30, 5, d); s += `<rect x="${f(960 - w / 2)}" y="${f(cy)}" width="${f(w)}" height="${f(h)}" rx="${f(h / 2)}" fill="#f4f7ef"/><path d="M${f(960 - w / 2)},${f(cy + h)} L${f(960 + w / 2)},${f(cy + h)} L${f(960 + w * 1.6)},${f(lerp(B, by1, d))} L${f(960 - w * 1.6)},${f(lerp(B, by1, d))} Z" fill="#eef6f2" opacity=".035"/>`; }
    s += `<rect x="${bx0}" y="${by0}" width="${bx1 - bx0}" height="${by1 - by0}" fill="url(#${pid}b)"/>`;
    if (e.backSign) s += `<rect x="${bx0 + 60}" y="${by0 + 20}" width="${bx1 - bx0 - 120}" height="40" rx="3" fill="#0f1518"/><text x="960" y="${by0 + 49}" font-family="Poppins" font-weight="700" font-size="24" fill="#f2e35b" text-anchor="middle">${esc(e.backSign)}</text>`;
    s += `<ellipse cx="960" cy="${by1 + 140}" rx="300" ry="40" fill="#cfe4e6" opacity=".05"/>`;
    return s;
  };
  X.flatFront = (e, t) => { let s = ''; (e.people || []).forEach(p => { s += `<g transform="translate(${f(kv(p.x, t))} ${f(kv(p.y, t))})" opacity="${p.op ?? 1}">${flatFront(p.c || '#1f3d4b', kv(p.s ?? .5, t))}</g>`; }); return s; };
  X.stairs = (e, t) => {
    const { x0, y0, x1, y1 } = e, n = e.steps || 16, pid = id('st');
    let s = `<defs>${tilePattern(pid, 64, 32, PAL.wall, PAL.line)}</defs><rect x="-800" y="-300" width="3600" height="1700" fill="url(#${pid})"/>`;
    s += `<rect x="-800" y="-300" width="3600" height="200" fill="${PAL.ceil}"/>`;
    for (let i = 0; i < 4; i++) { const px = lerp(x0, x1, (i + .5) / 4) - 120, py = lerp(y0, y1, (i + .5) / 4) - 520; s += poster(px, py, 200, 260, 40 + i); }
    s += `<path d="M${x0 - 600},${y0} L${x0},${y0} L${x1},${y1} L${x1 + 900},${y1} L${x1 + 900},1500 L${x0 - 600},1500 Z" fill="#0f2229"/>`;
    for (let i = 0; i < n; i++) {
      const xa = lerp(x0, x1, i / n), xb = lerp(x0, x1, (i + 1) / n), ya = lerp(y0, y1, i / n), yb = lerp(y0, y1, (i + 1) / n);
      s += `<path d="M${f(xa)},${f(ya)} L${f(xb)},${f(ya)} L${f(xb)},${f(yb)}" fill="none" stroke="#2c5866" stroke-width="5"/><path d="M${f(xa)},${f(ya)} L${f(xb)},${f(ya)} L${f(xb)},${f(ya + 10)} L${f(xa)},${f(ya + 10)} Z" fill="#d9c27a" opacity=".55"/>`;
    }
    s += `<path d="M${x0 - 600},${y0 - 150} L${x0},${y0 - 150} L${x1},${y1 - 150} L${x1 + 900},${y1 - 150}" fill="none" stroke="${OL}" stroke-width="16" stroke-linejoin="round"/><path d="M${x0 - 600},${y0 - 150} L${x0},${y0 - 150} L${x1},${y1 - 150} L${x1 + 900},${y1 - 150}" fill="none" stroke="#9fb4b9" stroke-width="8" stroke-linejoin="round"/>`;
    for (let i = 0; i <= 6; i++) { const px = lerp(x0, x1, i / 6), py = lerp(y0, y1, i / 6); s += `<path d="M${f(px)},${f(py - 150)} V${f(py)}" stroke="#9fb4b9" stroke-width="6"/>`; }
    (e.signs || []).forEach(g => { s += sign(g.x, g.y, g.text, g); });
    return s;
  };
  X.platform = (e, t) => {
    const part = e.part || 'back', pid = id('pf'), name = e.name || 'HALLOW ST';
    if (part === 'back') {
      let s = `<defs>${tilePattern(pid, 64, 32, '#2f6878', '#24525f')}</defs><rect x="-800" y="-300" width="3600" height="1100" fill="url(#${pid})"/>`;
      s += `<path d="M-800,-300 L2800,-300 L2800,60 C1900,-40 0,-40 -800,60 Z" fill="${PAL.ceil}"/>`;
      for (let x = -600; x < 2800; x += 900) s += `<rect x="${x}" y="300" width="560" height="110" rx="6" fill="#0f1518" stroke="${OL}" stroke-width="4"/><rect x="${x + 16}" y="316" width="528" height="78" fill="#f1ede1"/><text x="${x + 280}" y="372" font-family="Poppins" font-weight="800" font-size="52" letter-spacing="4" fill="#14171a" text-anchor="middle">${esc(name)}</text>`;
      for (let x = -150; x < 2800; x += 900) s += poster(x, 160, 200, 300, x + 11) ;
      s += `<rect x="-800" y="640" width="3600" height="200" fill="#0b171c"/><path d="M-800,700 H2800 M-800,760 H2800" stroke="#5a6a70" stroke-width="6"/>`;
      for (let x = -800; x < 2800; x += 90) s += `<rect x="${x}" y="772" width="50" height="10" fill="#1d2a30"/>`;
      return s;
    }
    let s = `<rect x="-800" y="800" width="3600" height="600" fill="#1a3640"/><rect x="-800" y="800" width="3600" height="16" fill="#c9cfc8"/><rect x="-800" y="832" width="3600" height="14" fill="#f2c94c"/>`;
    s += `<path d="M-800,800 H2800" stroke="${OL}" stroke-width="4"/>`;
    for (let x = -800; x < 2800; x += 120) s += `<path d="M${x},860 L${x - 80},1400" stroke="#173039" stroke-width="3"/>`;
    return s;
  };
  function trainCar(x, y, len, o, t, r) {
    const top = y - 330, ht = 320, open = o.doors || 0;
    let s = `<rect x="${x}" y="${top}" width="${len}" height="${ht}" rx="28" fill="#c3ccd0" stroke="${OL}" stroke-width="${SW}"/>`;
    s += `<rect x="${x}" y="${top + 228}" width="${len}" height="24" fill="#3a8fb0"/><rect x="${x}" y="${top + 26}" width="${len}" height="10" fill="#9eabb0"/>`;
    const doors = [len * .22, len * .72];
    for (let wx = x + 40; wx < x + len - 120; wx += 150) {
      if (doors.some(d => Math.abs(wx + 50 - (x + d)) < 120)) continue;
      s += `<rect x="${wx}" y="${top + 62}" width="104" height="120" rx="10" fill="#0e1d25" stroke="${OL}" stroke-width="3"/>`;
      if (r() < .7) s += `<g transform="translate(${wx + 30 + r() * 40} ${top + 182}) scale(.42)" opacity=".8">${flatFront('#2a4552', 1)}</g>`;
      s += `<path d="M${wx + 14},${top + 160} L${wx + 60},${top + 70}" stroke="#fff" stroke-opacity=".12" stroke-width="10"/>`;
    }
    doors.forEach(d => {
      const dx = x + d - 60, slide = open * 52;
      s += `<rect x="${dx}" y="${top + 40}" width="120" height="${ht - 44}" fill="${open > .05 ? '#e9dcb4' : '#0e1d25'}"/>`;
      if (open > .05 && o.inside) s += `<g transform="translate(${dx + 60} ${top + ht - 6}) scale(.5)">${flatFront('#7b8a86', 1)}</g>`;
      s += `<rect x="${f(dx - slide)}" y="${top + 40}" width="60" height="${ht - 44}" fill="#b4bec2" stroke="${OL}" stroke-width="3"/><rect x="${f(dx + 60 + slide)}" y="${top + 40}" width="60" height="${ht - 44}" fill="#b4bec2" stroke="${OL}" stroke-width="3"/>`;
      s += `<rect x="${f(dx - slide + 12)}" y="${top + 62}" width="36" height="110" rx="6" fill="#0e1d25"/><rect x="${f(dx + 72 + slide)}" y="${top + 62}" width="36" height="110" rx="6" fill="#0e1d25"/>`;
    });
    s += `<rect x="${x + 60}" y="${y - 12}" width="160" height="24" rx="8" fill="#151b1e"/><rect x="${x + len - 220}" y="${y - 12}" width="160" height="24" rx="8" fill="#151b1e"/>`;
    return s;
  }
  X.train = (e, t) => {
    const x = kv(e.x, t), y = e.y ?? 790, len = e.carLen || 900, n = e.cars || 3, r = rng(e.seed || 9);
    const o = { doors: kv(e.doors || 0, t), inside: e.inside };
    let s = '';
    for (let i = 0; i < n; i++) s += trainCar(x + i * (len + 24), y, len, o, t, r) + (i < n - 1 ? `<rect x="${x + i * (len + 24) + len - 4}" y="${y - 260}" width="32" height="200" fill="#252c30"/>` : '');
    const nose = e.dir === 1 ? x + n * (len + 24) - 24 : x;
    s += `<circle cx="${nose + (e.dir === 1 ? -40 : 40)}" cy="${y - 70}" r="14" fill="#fff6d0" stroke="${OL}" stroke-width="3"/><circle cx="${nose + (e.dir === 1 ? -40 : 40)}" cy="${y - 70}" r="40" fill="#fff6d0" opacity=".2"/>`;
    const spd = Math.abs(kv(e.blur || 0, t));
    if (spd > 0) for (let i = 0; i < 14; i++) { const yy = y - 320 + i * 22 + (i * 37 % 13); s += `<path d="M${x - 200 - (i * 97 % 300)},${yy} h${-180 * spd}" stroke="#d8e6ea" stroke-opacity="${.25 * spd}" stroke-width="4" stroke-linecap="round"/>`; }
    return s;
  };
  X.tunnel = (e, t) => {
    const v = e.speed ?? 2400;
    let s = `<rect x="-800" y="-300" width="3600" height="1700" fill="#070d11"/><path d="M-800,120 C200,40 1700,40 2800,120" stroke="#13222a" stroke-width="40" fill="none"/>`;
    for (let i = 0; i < 6; i++) s += `<path d="M-800,${200 + i * 26} H2800" stroke="#16262e" stroke-width="5"/>`;
    for (let i = 0; i < 8; i++) { const x = ((i * 520 - t * v) % 4160 + 4160) % 4160 - 1100; s += `<rect x="${f(x)}" y="300" width="${f(160 + v * .08)}" height="12" rx="6" fill="#ffd27a" opacity=".9"/><rect x="${f(x - 40)}" y="280" width="${f(240 + v * .08)}" height="52" rx="26" fill="#ffd27a" opacity=".12"/>`; }
    s += `<rect x="-800" y="790" width="3600" height="600" fill="#05090c"/>`;
    return s;
  };
  X.trainInterior = (e, t) => {
    const pid = id('ti'), wx0 = e.wx0 ?? 520, wx1 = e.wx1 ?? 1400, wy0 = 210, wy1 = 690, scroll = kv(e.scroll || 0, t);
    let s = `<defs><clipPath id="${pid}"><rect x="${wx0}" y="${wy0}" width="${wx1 - wx0}" height="${wy1 - wy0}" rx="26"/></clipPath>${tilePattern(pid + 'p', 48, 24, '#3a7787', '#2b5c69')}</defs>`;
    s += `<rect x="-800" y="-300" width="3600" height="1700" fill="#a9b8b6"/><rect x="-800" y="-300" width="3600" height="360" fill="#ccd6d2"/><rect x="-800" y="40" width="3600" height="26" fill="#eef4ee"/>`;
    s += `<g clip-path="url(#${pid})">`;
    const out = e.outside || 'platform';
    if (out === 'tunnel') {
      s += `<rect x="${wx0}" y="${wy0}" width="${wx1 - wx0}" height="${wy1 - wy0}" fill="#070d11"/>`;
      for (let i = 0; i < 6; i++) { const x = ((i * 420 - t * (e.v ?? 2600)) % 2520 + 2520) % 2520 + wx0 - 600; s += `<rect x="${f(x)}" y="${wy0 + 150}" width="300" height="10" rx="5" fill="#ffd27a" opacity=".8"/>`; }
    } else {
      s += `<g transform="translate(${f(-scroll)} 0)"><rect x="${wx0 - 4000}" y="${wy0}" width="9000" height="${wy1 - wy0}" fill="url(#${pid}p)"/>`;
      for (let x = -2780; x < 5000; x += 1100) s += `<rect x="${x}" y="${wy0 + 70}" width="420" height="80" rx="5" fill="#0f1518"/><rect x="${x + 12}" y="${wy0 + 82}" width="396" height="56" fill="#f1ede1"/><text x="${x + 210}" y="${wy0 + 124}" font-family="Poppins" font-weight="800" font-size="38" letter-spacing="3" fill="#14171a" text-anchor="middle">${esc(e.name || 'HALLOW ST')}</text>`;
      s += `<rect x="${wx0 - 4000}" y="${wy1 - 70}" width="9000" height="70" fill="#1a3640"/><rect x="${wx0 - 4000}" y="${wy1 - 70}" width="9000" height="8" fill="#f2c94c"/>`;
      if (e.crowd) s += X.crowd({ ...e.crowd, y: wy1 - 30 }, t);
      if (e.hitman) s += `<g transform="translate(${f(kv(e.hitman.x, t))} ${wy1 - 30}) scale(${f(kv(e.hitman.scale ?? .9, t))})">${hitFront(e.hitman, t)}</g>`;
      s += '</g>';
    }
    s += `<path d="M${wx0},${wy1} L${wx0 + 260},${wy0}" stroke="#fff" stroke-opacity=".1" stroke-width="60"/><path d="M${wx0 + 360},${wy1} L${wx0 + 520},${wy0}" stroke="#fff" stroke-opacity=".07" stroke-width="22"/></g>`;
    s += `<rect x="${wx0}" y="${wy0}" width="${wx1 - wx0}" height="${wy1 - wy0}" rx="26" fill="none" stroke="#56646a" stroke-width="22"/><rect x="${wx0}" y="${wy0}" width="${wx1 - wx0}" height="${wy1 - wy0}" rx="26" fill="none" stroke="${OL}" stroke-width="4"/>`;
    s += `<rect x="-800" y="760" width="3600" height="80" fill="#3a8fb0"/><rect x="-800" y="840" width="3600" height="600" fill="#5f6d70"/><path d="M-800,760 H2800 M-800,840 H2800" stroke="${OL}" stroke-width="4"/>`;
    (e.poles || [300, 1640]).forEach(px => { s += `<rect x="${px - 12}" y="-300" width="24" height="1700" fill="#f2c94c" stroke="${OL}" stroke-width="4"/>`; });
    return s;
  };
  X.metroMap = (e, t) => {
    const k1 = kv(e.trainK || 0, t), k2 = kv(e.hitK || 0, t);
    const A = [330, 620], B = [1560, 360];
    const tr = [A, [640, 620], [860, 840], [1320, 840], [1560, 600], B];
    const hm = [A, [560, 460], [1080, 300], B];
    let s = `<rect x="-400" y="-300" width="2800" height="1700" fill="#0b1d2a"/>`;
    for (let x = -400; x < 2400; x += 60) s += `<path d="M${x},-300 V1400" stroke="#123040" stroke-width="2"/>`;
    for (let y = -300; y < 1400; y += 60) s += `<path d="M-400,${y} H2400" stroke="#123040" stroke-width="2"/>`;
    s += `<path d="M120,980 L700,420 L1400,420 L1800,120" fill="none" stroke="#3b4b55" stroke-width="16" stroke-linejoin="round"/><path d="M200,200 L900,200 L1250,560 L1850,560" fill="none" stroke="#3b4b55" stroke-width="16" stroke-linejoin="round"/>`;
    s += `<path d="${polyD(tr)}" fill="none" stroke="#1f4e66" stroke-width="22" stroke-linejoin="round"/><path d="${polyD(hm)}" fill="none" stroke="#5a1a1e" stroke-width="12" stroke-dasharray="26 16" stroke-linejoin="round"/>`;
    if (k1 > 0) s += `<path d="${polyD(polyUpTo(tr, k1))}" fill="none" stroke="#3a8fb0" stroke-width="22" stroke-linejoin="round" stroke-linecap="round"/>`;
    if (k2 > 0) s += `<path d="${polyD(polyUpTo(hm, k2))}" fill="none" stroke="#e5383b" stroke-width="12" stroke-dasharray="26 16" stroke-linejoin="round" stroke-linecap="round"/>`;
    [[640, 620], [860, 840], [1320, 840], [1560, 600], [700, 420], [1400, 420], [900, 200]].forEach(p => { s += `<circle cx="${p[0]}" cy="${p[1]}" r="12" fill="#e8eef2" stroke="${OL}" stroke-width="4"/>`; });
    [[A, e.from || 'HALLOW ST', -1], [B, e.to || 'MERIDIAN', 1]].forEach(([p, n, side]) => {
      s += `<circle cx="${p[0]}" cy="${p[1]}" r="26" fill="#fff" stroke="${OL}" stroke-width="6"/><text x="${p[0] + side * 44}" y="${p[1] + 12}" font-family="Poppins" font-weight="800" font-size="34" letter-spacing="2" fill="#eef2f3" text-anchor="${side < 0 ? 'end' : 'start'}">${esc(n)}</text>`;
    });
    const pa = polyAt(tr, k1), pb = polyAt(hm, k2);
    s += `<rect x="${f(pa[0] - 30)}" y="${f(pa[1] - 18)}" width="60" height="36" rx="10" fill="#3a8fb0" stroke="#fff" stroke-width="4"/><text x="${f(pa[0])}" y="${f(pa[1] + 9)}" font-family="Poppins" font-weight="800" font-size="22" fill="#fff" text-anchor="middle">YOU</text>`;
    s += `<circle cx="${f(pb[0])}" cy="${f(pb[1])}" r="24" fill="#e5383b" stroke="#fff" stroke-width="4"/><circle cx="${f(pb[0])}" cy="${f(pb[1])}" r="8" fill="#14171a"/>`;
    if (k2 >= 1) { const pk = clamp((t - (e.arriveT ?? 0)) / .8); s += `<circle cx="${B[0]}" cy="${B[1]}" r="${f(30 + pk * 90)}" fill="none" stroke="#e5383b" stroke-width="5" opacity="${f(1 - pk)}"/>`; }
    return s;
  };
  X.escalator = (e, t) => {
    const { x0, y0, x1, y1 } = e, m = (y1 - y0) / (x1 - x0), pid = id('es');
    let s = '';
    if (e.wall !== false) {
      s += `<defs>${tilePattern(pid, 64, 32, PAL.wall, PAL.line)}</defs><rect x="-800" y="-300" width="3600" height="1700" fill="url(#${pid})"/>`;
      for (let i = 0; i < 5; i++) { const px = lerp(x0, x1, i / 4) - 80, py = lerp(y0, y1, i / 4) - 560; s += `<g transform="translate(${f(px)} ${f(py)}) skewY(${f(Math.atan(m) * 180 / Math.PI)})">${poster(0, 0, 180, 240, 70 + i)}</g>`; }
      for (let i = 0; i < 6; i++) { const px = lerp(x0, x1, i / 5); s += `<circle cx="${f(px)}" cy="${f(lerp(y0, y1, i / 5) - 700)}" r="16" fill="#f4f7ef"/><circle cx="${f(px)}" cy="${f(lerp(y0, y1, i / 5) - 700)}" r="60" fill="#f4f7ef" opacity=".08"/>`; }
    }
    const off = (t * (e.speed ?? 60)) % 44;
    let teeth = `M${x0},${y0}`;
    for (let x = x0 - 44 + off; x < x1; x += 44) { const xa = Math.max(x, x0), ya = y0 + (xa - x0) * m, xb = Math.min(x + 44, x1), yb = y0 + (xb - x0) * m; teeth += ` L${f(xa)},${f(ya)} L${f(xa)},${f(yb)} L${f(xb)},${f(yb)}`; }
    s += `<path d="M${x0},${y0} L${x1},${y1} L${x1},${y1 + 120} L${x0},${y0 + 120} Z" fill="#141f24"/>`;
    s += `<path d="${teeth}" fill="none" stroke="#7d8d92" stroke-width="5"/>`;
    s += `<path d="M${x0},${y0 + 8} L${x1},${y1 + 8} L${x1},${y1 + 400} L${x0},${y0 + 400} Z" fill="#20323a" stroke="${OL}" stroke-width="4"/>`;
    s += `<path d="M${x0},${y0 + 30} L${x1},${y1 + 30}" stroke="#f2c94c" stroke-width="5" opacity=".7"/>`;
    return s;
  };
  X.escRail = (e, t) => { // glass balustrade + handrail, drawn in front of the rider
    const { x0, y0, x1, y1 } = e, h = e.h ?? 150;
    return `<path d="M${x0},${y0} L${x1},${y1} L${x1},${y1 - h} L${x0},${y0 - h} Z" fill="#bfe0e6" opacity=".16"/><path d="M${x0},${y0 - h} L${x1},${y1 - h}" stroke="${OL}" stroke-width="22" stroke-linecap="round"/><path d="M${x0},${y0 - h} L${x1},${y1 - h}" stroke="#20262a" stroke-width="14" stroke-linecap="round"/>`;
  };
  X.door = (e, t) => {
    const x = e.x, fl = e.floor ?? 880, w = e.w ?? 230, h = e.h ?? 420, open = kv(e.open || 0, t), pid = id('dr');
    let s = `<defs><radialGradient id="${pid}" cx=".5" cy=".6" r=".8"><stop offset="0" stop-color="#ffe7b8"/><stop offset="1" stop-color="#e59a52"/></radialGradient></defs>`;
    s += `<rect x="${x - 18}" y="${fl - h - 18}" width="${w + 36}" height="${h + 18}" fill="#11191d" stroke="${OL}" stroke-width="4"/>`;
    s += `<rect x="${x}" y="${fl - h}" width="${w}" height="${h}" fill="${e.inside || `url(#${pid})`}"/>`;
    if (open > 0 && !e.inside) s += `<path d="M${x + w},${fl} L${x + w + 260 * open},${fl + 140} L${x - 120 * open},${fl + 140} L${x},${fl} Z" fill="#ffd9a0" opacity="${.18 * open}"/>`;
    const dw = w * (1 - open * .82);
    s += `<path d="M${x},${fl - h} L${f(x + dw)},${f(fl - h - open * 30)} L${f(x + dw)},${f(fl + open * 30)} L${x},${fl} Z" fill="${e.color || '#5c6a70'}" stroke="${OL}" stroke-width="4" stroke-linejoin="round"/>`;
    if (open < .5) s += `<rect x="${x + 20}" y="${fl - h * .5}" width="${f(dw - 40)}" height="16" rx="8" fill="#c9d1d3" stroke="${OL}" stroke-width="3"/>`;
    if (e.label) {
      const lw = e.label.length * 19 + 90;
      s += `<rect x="${x + w / 2 - lw / 2}" y="${fl - h - 90}" width="${lw}" height="56" rx="6" fill="#1f8f4e" stroke="${OL}" stroke-width="4"/>`;
      s += `<g transform="translate(${x + w / 2 - lw / 2 + 34} ${fl - h - 40}) scale(.11)" fill="#fff"><circle cx="40" cy="-330" r="40"/><path d="M0,-280 L80,-270 L120,-170 L190,-150 L180,-120 L100,-140 L70,-200 L50,-110 L120,-40 L110,0 L80,0 L80,-30 L10,-90 L-40,0 L-80,0 L-10,-160 L0,-220 L-60,-160 L-90,-180 Z"/></g>`;
      s += `<text x="${x + w / 2 + 22}" y="${fl - h - 52}" font-family="Poppins" font-weight="800" font-size="26" letter-spacing="2" fill="#fff" text-anchor="middle">${esc(e.label)}</text>`;
    }
    return s;
  };
  X.street = (e, t) => {
    const pid = id('sk'), x0 = e.x0 ?? -900, x1 = e.x1 ?? 4500, r = rng(e.seed || 21);
    let s = `<defs><linearGradient id="${pid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${e.skyTop || '#1d4f66'}"/><stop offset=".75" stop-color="${e.skyBot || '#e39a5b'}"/></linearGradient></defs>`;
    s += `<rect x="${x0}" y="-400" width="${x1 - x0}" height="1400" fill="url(#${pid})"/>`;
    s += `<circle cx="${e.sunX ?? 1300}" cy="560" r="150" fill="#ffd9a0" opacity=".5"/><circle cx="${e.sunX ?? 1300}" cy="560" r="300" fill="#ffd9a0" opacity=".12"/>`;
    let far = `M${x0},700`;
    for (let x = x0; x < x1; x += 140 + r() * 120) { const hh = 380 + r() * 260; far += ` L${f(x)},${f(hh)} L${f(x + 120)},${f(hh)}`; }
    s += `<path d="${far} L${x1},700 L${x1},900 L${x0},900 Z" fill="#1f4252" opacity=".9"/>`;
    const awn = ['#2f6878', '#b5473a', '#cdbf98', '#3e7a5c'], shops = e.shops || ['CAFE', 'BOOKS', 'PHARMACY', 'BAKERY', 'NEWS', 'LAUNDRY', 'HOTEL', 'DELI'];
    for (let x = x0, i = 0; x < x1; i++) {
      const bw = 380 + r() * 220, bh = 520 + r() * 260, top = 880 - bh, col = ['#3b5560', '#4a4440', '#34505c', '#5a4d44', '#2d4752'][Math.floor(r() * 5)];
      s += `<rect x="${f(x)}" y="${f(top)}" width="${f(bw)}" height="${f(bh)}" fill="${col}" stroke="${OL}" stroke-width="4"/><rect x="${f(x - 8)}" y="${f(top - 16)}" width="${f(bw + 16)}" height="18" fill="#22343b" stroke="${OL}" stroke-width="3"/>`;
      for (let wy = top + 40; wy < 640; wy += 110) for (let wx = x + 36; wx < x + bw - 80; wx += 110) s += `<rect x="${f(wx)}" y="${f(wy)}" width="64" height="76" fill="${r() < .35 ? '#f2c46a' : '#1b2b33'}" stroke="${OL}" stroke-width="3"/>`;
      const aw = awn[i % 4];
      s += `<rect x="${f(x + 20)}" y="690" width="${f(bw - 40)}" height="190" fill="#14262d" stroke="${OL}" stroke-width="4"/><rect x="${f(x + 34)}" y="712" width="${f(bw - 68)}" height="168" fill="#f2c46a" opacity=".35"/>`;
      s += `<path d="M${f(x + 10)},660 L${f(x + bw - 10)},660 L${f(x + bw)},712 L${f(x)},712 Z" fill="${aw}" stroke="${OL}" stroke-width="4" stroke-linejoin="round"/>`;
      s += `<text x="${f(x + bw / 2)}" y="${646}" font-family="Poppins" font-weight="800" font-size="30" letter-spacing="3" fill="#f1ede1" text-anchor="middle">${shops[i % shops.length]}</text>`;
      x += bw + 10;
    }
    s += `<rect x="${x0}" y="880" width="${x1 - x0}" height="60" fill="#56636a"/><path d="M${x0},880 H${x1}" stroke="${OL}" stroke-width="4"/>`;
    for (let x = x0; x < x1; x += 120) s += `<path d="M${x},880 L${x - 20},940" stroke="#46525a" stroke-width="3"/>`;
    s += `<rect x="${x0}" y="940" width="${x1 - x0}" height="16" fill="#8a9599"/><rect x="${x0}" y="956" width="${x1 - x0}" height="500" fill="#262e33"/>`;
    for (let x = x0; x < x1; x += 260) s += `<rect x="${x}" y="1030" width="140" height="10" fill="#d9d4c0" opacity=".7"/>`;
    for (let x = x0 + 300; x < x1; x += 900) s += `<rect x="${x}" y="420" width="12" height="460" fill="#1a2328" stroke="${OL}" stroke-width="3"/><path d="M${x + 6},430 q40,-30 80,0" fill="none" stroke="#1a2328" stroke-width="10"/><circle cx="${x + 86}" cy="440" r="14" fill="#ffe7b8"/><circle cx="${x + 86}" cy="440" r="50" fill="#ffe7b8" opacity=".15"/>`;
    return s;
  };
  X.cyclist = (e, t) => {
    const x = kv(e.x, t), y = e.y ?? 1010, sc = e.scale ?? 1.1, sp = t * 14, ot = OUTFIT.driver;
    const wheel = cx => `<circle cx="${cx}" cy="0" r="62" fill="none" stroke="${OL}" stroke-width="12"/><circle cx="${cx}" cy="0" r="62" fill="none" stroke="#3b4146" stroke-width="5"/>` + [0, 1, 2].map(i => `<path d="M${f(cx + Math.cos(sp + i * 2.1) * 58)},${f(Math.sin(sp + i * 2.1) * 58)} L${f(cx - Math.cos(sp + i * 2.1) * 58)},${f(-Math.sin(sp + i * 2.1) * 58)}" stroke="#7a8288" stroke-width="3"/>`).join('');
    let s = `<g transform="translate(${f(x)} ${f(y - 62 * sc)}) scale(${-sc} ${sc})">${wheel(-110)}${wheel(110)}`;
    s += `<path d="M-110,0 L-20,-90 L80,-90 L110,0 M-20,-90 L0,0 L80,-90 M80,-90 L70,-140 L100,-150" fill="none" stroke="#c94a3a" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>`;
    const k = Math.sin(sp) * 30;
    s += seg([[-20, -150], [20 + k * .5, -80 - k * .3], [0 + k, -10]], 24, ot.leg, ot);
    s += seg([[-20, -150], [60, -260]], 52, ot.top, ot) + seg([[50, -250], [100, -200], [100, -150]], 18, ot.top, ot);
    s += `<g transform="translate(78 -300)">${head({ outfit: 'driver' }, ot, false, false)}</g><path d="M50,-326 C60,-350 110,-350 116,-316 Z" fill="#f2c94c" stroke="${OL}" stroke-width="4"/>`;
    return s + '</g>';
  };
  X.alley = (e, t) => {
    const pid = id('br'), fl = e.floor ?? 880;
    let s = `<defs><pattern id="${pid}" width="96" height="40" patternUnits="userSpaceOnUse"><rect width="96" height="40" fill="#4b3935"/><path d="M0,1 H96 M0,21 H96 M1,0 V20 M49,20 V40" stroke="#33262303" stroke-width="0"/><path d="M0,1 H96 M0,21 H96 M1,1 V21 M49,21 V41" stroke="#2f2320" stroke-width="3"/></pattern>
      <radialGradient id="${pid}l" cx=".5" cy="0" r="1"><stop offset="0" stop-color="#ffe2a8" stop-opacity=".35"/><stop offset="1" stop-color="#ffe2a8" stop-opacity="0"/></radialGradient></defs>`;
    s += `<rect x="-900" y="-400" width="4800" height="${fl + 400}" fill="url(#${pid})"/>`;
    s += `<rect x="-900" y="-400" width="4800" height="1600" fill="#0a1820" opacity=".35"/>`;
    for (let x = -700; x < 3800; x += 640) s += `<rect x="${x}" y="200" width="120" height="160" fill="#16232a" stroke="${OL}" stroke-width="4"/><path d="M${x + 30},200 V360 M${x + 60},200 V360 M${x + 90},200 V360" stroke="#55606a" stroke-width="5"/>`;
    for (let x = -500; x < 3800; x += 1300) { s += `<path d="M${x},-400 V${fl}" stroke="#2a3439" stroke-width="18"/><path d="M${x},-400 V${fl}" stroke="${OL}" stroke-width="24" opacity=".4"/>`; }
    for (let x = -300; x < 3800; x += 1500) {
      s += `<path d="M${x},120 H${x + 420} M${x},300 H${x + 420} M${x + 20},120 L${x + 380},300 M${x},120 V300 M${x + 420},120 V300" stroke="#1c252a" stroke-width="10" fill="none"/>`;
    }
    (e.lamps || [400, 1600, 2800]).forEach(lx => { s += `<path d="M${lx},-400 V40" stroke="#111" stroke-width="4"/><path d="M${lx - 40},40 h80 l-20,26 h-40 Z" fill="#1a2226" stroke="${OL}" stroke-width="3"/><circle cx="${lx}" cy="70" r="12" fill="#ffe7b8"/><path d="M${lx - 30},66 L${lx + 30},66 L${lx + 330},${fl} L${lx - 330},${fl} Z" fill="url(#${pid}l)"/>`; });
    if (e.mouth != null) s += `<rect x="${e.mouth - 2000}" y="-400" width="2000" height="${fl + 400}" fill="#e7a868"/><rect x="${e.mouth - 2000}" y="${fl - 300}" width="2000" height="300" fill="#56636a" opacity=".7"/><rect x="${e.mouth - 14}" y="-400" width="28" height="${fl + 400}" fill="#2a1f1c" stroke="${OL}" stroke-width="4"/>`;
    s += `<rect x="-900" y="${fl}" width="4800" height="700" fill="#1c2427"/><path d="M-900,${fl} H3900" stroke="${OL}" stroke-width="4"/>`;
    (e.puddles || [300, 1200, 2100]).forEach((px, i) => { s += `<ellipse cx="${px}" cy="${fl + 90 + (i % 2) * 60}" rx="${160 + i * 30}" ry="20" fill="#35525e" opacity=".7"/>`; });
    (e.bins || []).forEach(bx => { s += `<rect x="${bx}" y="${fl - 180}" width="260" height="180" rx="6" fill="#2f5d50" stroke="${OL}" stroke-width="4"/><path d="M${bx - 10},${fl - 186} h280 l-10,-26 h-260 Z" fill="#244a40" stroke="${OL}" stroke-width="4"/><rect x="${bx + 30}" y="${fl - 140}" width="200" height="12" fill="#244a40"/>`; });
    return s;
  };
  X.loading = (e, t) => {
    const x = e.x, fl = e.floor ?? 880, w = e.w ?? 380, h = e.h ?? 420, sh = e.shutter ?? .35;
    let s = `<rect x="${x - 26}" y="${fl - h - 30}" width="${w + 52}" height="${h + 30}" fill="#1a1d1f" stroke="${OL}" stroke-width="4"/>`;
    s += `<rect x="${x}" y="${fl - h}" width="${w}" height="${h}" fill="#070b0d"/>`;
    if (e.light !== false) s += `<rect x="${x + w * .55}" y="${fl - h + 60}" width="70" height="140" fill="#f2c46a" opacity=".55"/>`;
    s += `<rect x="${x + 30}" y="${fl - 120}" width="110" height="120" fill="#3a2e24" stroke="${OL}" stroke-width="3"/><rect x="${x + 150}" y="${fl - 80}" width="90" height="80" fill="#4a3a2c" stroke="${OL}" stroke-width="3"/>`;
    s += `<rect x="${x}" y="${fl - h}" width="${w}" height="${h * sh}" fill="#6b767b" stroke="${OL}" stroke-width="4"/>`;
    for (let y = fl - h + 14; y < fl - h + h * sh; y += 16) s += `<path d="M${x},${y} H${x + w}" stroke="#55606a" stroke-width="3"/>`;
    for (let i = 0; i < 8; i++) s += `<path d="M${x - 26},${fl - h + i * 54} l26,-26" stroke="#f2c94c" stroke-width="10"/><path d="M${x + w},${fl - h + i * 54} l26,-26" stroke="#f2c94c" stroke-width="10"/>`;
    s += `<rect x="${x + w / 2 - 120}" y="${fl - h - 90}" width="240" height="44" rx="4" fill="#f2c94c" stroke="${OL}" stroke-width="3"/><text x="${x + w / 2}" y="${fl - h - 58}" font-family="Poppins" font-weight="800" font-size="24" letter-spacing="2" fill="#14171a" text-anchor="middle">LOADING BAY</text>`;
    return s;
  };
  X.van = (e, t) => {
    const x = kv(e.x, t), fl = e.floor ?? 880, sc = e.scale ?? 1, dir = e.dir ?? 1, roll = x / 46;
    const wheel = cx => `<g transform="translate(${cx} -52)"><circle r="52" fill="#16191b" stroke="${OL}" stroke-width="4"/><circle r="22" fill="#9aa3a8"/><path d="M${f(Math.cos(roll) * 20)},${f(Math.sin(roll) * 20)} L${f(-Math.cos(roll) * 20)},${f(-Math.sin(roll) * 20)}" stroke="#5a6267" stroke-width="5"/></g>`;
    let s = `<g transform="translate(${f(x)} ${fl}) scale(${dir * sc} ${sc})"><ellipse cx="0" cy="0" rx="380" ry="18" fill="#000" opacity=".35"/>`;
    s += `<path d="M-340,-60 L-340,-360 Q-340,-380 -320,-380 L150,-380 Q190,-380 210,-350 L300,-220 Q340,-210 340,-170 L340,-60 Z" fill="#dfe2dc" stroke="${OL}" stroke-width="${SW}" stroke-linejoin="round"/>`;
    s += `<path d="M168,-350 L250,-230 L168,-230 Z" fill="#1d3440" stroke="${OL}" stroke-width="3" stroke-linejoin="round"/><path d="M60,-350 L60,-80 M150,-350 L150,-80" stroke="${OL}" stroke-width="3"/>`;
    s += `<rect x="-310" y="-250" width="330" height="70" rx="6" fill="#3a8fb0"/><text x="-145" y="-202" font-family="Poppins" font-weight="800" font-size="34" letter-spacing="2" fill="#fff" text-anchor="middle">SWIFT PARCELS</text>`;
    s += `<rect x="-340" y="-96" width="680" height="36" fill="#b9bdb7" stroke="${OL}" stroke-width="3"/><rect x="310" y="-150" width="30" height="20" rx="4" fill="#ffe7b8"/>`;
    if (e.driver) s += `<g transform="translate(200 -260) scale(.55)">${head({ outfit: 'driver' }, OUTFIT.driver, false, false)}</g>`;
    s += wheel(-200) + wheel(210) + '</g>';
    if (e.exhaust != null && t > e.exhaust) for (let i = 0; i < 4; i++) { const k = ((t - e.exhaust) * 1.4 + i * .25) % 1; s += `<circle cx="${f(x - dir * sc * (350 + k * 160))}" cy="${f(fl - 70 - k * 60)}" r="${f(16 + k * 40)}" fill="#9aa3a8" opacity="${f(.5 * (1 - k))}"/>`; }
    return s;
  };
  X.vanClose = (e, t) => { // low angle close-up beside the van's rear wheel
    const vx = kv(e.vx || 0, t), roll = vx / 120;
    let s = `<rect x="-800" y="-300" width="3600" height="1700" fill="#2a2120"/>`;
    s += `<rect x="-800" y="-300" width="3600" height="700" fill="#3c2d2a"/>`;
    for (let y = -300; y < 400; y += 60) s += `<path d="M-800,${y} H2800" stroke="#2a1f1c" stroke-width="5"/>`;
    s += `<rect x="-800" y="400" width="3600" height="1000" fill="#1c2427"/><ellipse cx="1300" cy="980" rx="420" ry="40" fill="#35525e" opacity=".6"/>`;
    s += `<g transform="translate(${f(vx)} 0)"><rect x="-900" y="-300" width="2400" height="520" fill="#dfe2dc" stroke="${OL}" stroke-width="6"/><rect x="-900" y="160" width="2400" height="70" fill="#b9bdb7" stroke="${OL}" stroke-width="5"/>`;
    s += `<rect x="-900" y="230" width="2400" height="60" fill="#0e1113"/>`;
    s += `<g transform="translate(560 560) rotate(${f(roll * 57)})"><circle r="250" fill="#141719" stroke="${OL}" stroke-width="6"/><circle r="110" fill="#9aa3a8" stroke="${OL}" stroke-width="5"/>${[0, 1, 2, 3, 4].map(i => `<circle cx="${f(Math.cos(i * 1.256) * 64)}" cy="${f(Math.sin(i * 1.256) * 64)}" r="12" fill="#5a6267"/>`).join('')}${Array.from({ length: 24 }, (_, i) => `<path d="M${f(Math.cos(i * .2618) * 230)},${f(Math.sin(i * .2618) * 230)} L${f(Math.cos(i * .2618) * 250)},${f(Math.sin(i * .2618) * 250)}" stroke="#2a2f33" stroke-width="10"/>`).join('')}</g></g>`;
    return s;
  };
  X.shoes = (e, t) => { // hitman's shoes and trouser hems, side view, large
    const x = kv(e.x, t), y = e.y ?? 960, sc = e.scale ?? 1, step = kv(e.step || 0, t);
    const lift = Math.max(0, Math.sin(step * Math.PI)) * 60, fwd = (step % 2) * 0;
    const one = (dx, up, col) => `<g transform="translate(${f(dx)} ${f(-up)})"><rect x="-40" y="-560" width="120" height="460" fill="${col}" stroke="${OL}" stroke-width="5"/><path d="M-50,-110 L90,-110 Q200,-100 230,-40 Q240,0 200,0 L-60,0 Q-70,-50 -50,-110 Z" fill="#0a0a0a" stroke="${OL}" stroke-width="5" stroke-linejoin="round"/><path d="M80,-90 Q150,-80 200,-40" stroke="#fff" stroke-opacity=".25" stroke-width="6" fill="none"/></g>`;
    const ph = step % 2, a = ph < 1 ? lift : 0, b = ph >= 1 ? lift : 0;
    return `<g transform="translate(${f(x)} ${y}) scale(${-sc} ${sc})">${one(-130, b, '#17191c')}${one(60, a, '#272b30')}</g>`;
  };
  X.breath = (e, t) => {
    let s = '';
    for (let i = 0; i < 3; i++) { const k = clamp((t - e.t - i * .12) / 1.2); if (k <= 0 || k >= 1) continue; s += `<circle cx="${f(e.x + k * 90 + i * 14)}" cy="${f(e.y - k * 30)}" r="${f(10 + k * 30)}" fill="#e9f1f2" opacity="${f(.4 * (1 - k))}"/>`; }
    return s;
  };
  X.speed = (e, t) => { // horizontal speed lines (world)
    let s = ''; const r = rng(e.seed || 4);
    for (let i = 0; i < (e.n || 10); i++) { const y = lerp(e.y0 ?? 400, e.y1 ?? 900, r()), x = (e.x || 0) - ((t * 1800 + r() * 2000) % 2000) + 1000, l = 120 + r() * 200; s += `<path d="M${f(x)},${f(y)} h${f(l)}" stroke="#e9f1f2" stroke-opacity="${e.op ?? .25}" stroke-width="4" stroke-linecap="round"/>`; }
    return s;
  };
  X.track = (e, t) => { // reticle that follows a point (world)
    const x = kv(e.x, t), y = kv(e.y, t), r = e.r || 120, k = easeOut((t - (e.t0 || 0)) / .5);
    if (k <= 0) return ''; const rr = lerp(r * 1.8, r, k), c = e.color || '#f2e35b';
    return `<g opacity="${f(k)}"><circle cx="${f(x)}" cy="${f(y)}" r="${f(rr)}" fill="none" stroke="${c}" stroke-width="4"/><path d="M${f(x - rr - 30)},${f(y)} h40 M${f(x + rr - 10)},${f(y)} h40 M${f(x)},${f(y - rr - 30)} v40 M${f(x)},${f(y + rr - 10)} v40" stroke="${c}" stroke-width="4"/></g>`;
  };
  X.scrim = (e, t) => `<defs><linearGradient id="scr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="${e.strength ?? .7}"/></linearGradient></defs><rect x="0" y="${e.y ?? 760}" width="1920" height="${1080 - (e.y ?? 760)}" fill="url(#scr)"/>`;
  X.title = (e, t) => {
    const k = easeOut((t - (e.t0 || 0)) / .6); if (k <= 0) return '';
    return `<g opacity="${f(k)}"><text x="960" y="${f(560 + (1 - k) * 20)}" font-family="Poppins" font-weight="900" font-size="150" letter-spacing="24" fill="#eef2f3" text-anchor="middle">${esc(e.text)}</text><rect x="${f(960 - 420 * easeOut((t - (e.t0 || 0) - .3) / .6))}" y="600" width="${f(840 * easeOut((t - (e.t0 || 0) - .3) / .6))}" height="8" fill="#e5383b"/></g>`;
  };

  /* ================= frame hook ================= */
  function expand(spec, t) {
    const i = spec.shots.findIndex(s => t >= s.start && t < s.end), si = i < 0 ? spec.shots.length - 1 : i;
    const shot = spec.shots[si], lt = t - shot.start;
    if (!shot.elements.some(e => X[e.type])) return spec;
    uid = 0;
    const cam = shot.cam || {}, z = kv(cam.zoom ?? 1, lt), cx = kv(cam.x ?? 960, lt), cy = kv(cam.y ?? 540, lt);
    const amp = kv(shot.shake || 0, lt), sx = amp * Math.sin(lt * 71), sy = amp * Math.cos(lt * 53);
    let world = '', out = [], placed = false;
    for (const e of shot.elements) {
      if (!X[e.type]) { out.push(e); continue; }
      const a = life(e, lt); if (a <= 0) continue;
      const svg = X[e.type](e, lt); const g = a < 1 ? `<g opacity="${f(a)}">${svg}</g>` : svg;
      if (e.layer === 'overlay') { out.push({ type: 'svg', layer: 'overlay', t0: -1, fade: .001, markup: g }); continue; }
      world += g;
      if (!placed) { out.push({ type: 'svg', layer: 'world', t0: -1, fade: .001, markup: '' }); placed = out.length - 1; }
    }
    if (placed !== false) out[placed].markup = `<g transform="translate(${f(960 + sx)} ${f(540 + sy)}) scale(${z.toFixed(4)}) translate(${f(-cx)} ${f(-cy)})">${world}</g>`;
    const shots = spec.shots.slice(); shots[si] = { ...shot, bg: shot.bg || { rays: false, particles: false, depth: 1 }, elements: out };
    return { ...spec, shots };
  }
  K.render = (spec, t) => baseRender(expand(spec, t), t);
})();
