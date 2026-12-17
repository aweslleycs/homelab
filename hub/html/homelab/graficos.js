// Gráficos do console em canvas: linha que rola com o tempo, faixa de calor, mini-linha. Sem biblioteca.
const DESTAQUE = '#ff2b4e';
// paleta lida a cada quadro: segue o modo escuro (classe .escuro no <html>) sem recriar os gráficos
let TINTA, CINZA, FIO, RGB, FUNDO, TRILHO, ETQ;
function tema() { const e = document.documentElement.classList.contains('escuro');
  TINTA = e ? '#ececE8' : '#0c0c0d'; CINZA = e ? '#8f8f88' : '#8a8a84'; RGB = e ? '236,236,232' : '12,12,13'; FIO = `rgba(${RGB},.09)`;
  FUNDO = e ? '#1b1b1f' : '#fff'; TRILHO = e ? '#202024' : '#ececE8'; ETQ = e ? '#0d0d0f' : '#f4f4f2'; }
tema();
const tinta = (c) => (c === 'tinta' || c === '#0c0c0d' ? TINTA : c);
const M = '"Geist Mono", ui-monospace, monospace';
const ease = (u) => 1 - Math.pow(1 - u, 3);

// relógio comum: o dado novo entra pela direita em 5 s (sem salto)
export const RELOGIO = { t: 0, chegou: 0, atraso: 5, agora() { return this.t + Math.min((performance.now() - this.chegou) / 1000, this.atraso) - this.atraso; } };

function prepara(cv) {
  const ctx = cv.getContext('2d'); let w = 0, h = 0, dpr = 1;
  const mede = () => { const r = cv.getBoundingClientRect(); dpr = Math.min(devicePixelRatio || 1, 2); w = Math.max(10, r.width); h = Math.max(10, r.height); cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); };
  mede(); const ro = new ResizeObserver(mede); ro.observe(cv);
  return { ctx, get w() { return w; }, get h() { return h; }, get dpr() { return dpr; }, fim() { ro.disconnect(); } };
}

export class Linha {
  constructor(cv, o = {}) {
    this.cv = cv; this.o = Object.assign({ janela: 900, min: 0, max: null, fmt: (v) => v.toFixed(0), limiar: null, eixo: true, tempo: true, series: [{ cor: TINTA, area: true }] }, o);
    this.p = prepara(cv); this.d = this.o.series.map(() => []); this.topo = this.o.max || 1; this.rev = 0; this.t0 = performance.now(); this.mx = -1;
    cv.addEventListener('pointermove', (e) => { const r = cv.getBoundingClientRect(); this.mx = e.clientX - r.left; });
    cv.addEventListener('pointerleave', () => { this.mx = -1; });
  }
  dados(arrs) { this.d = arrs.map((a) => a || []); }
  desenha() {
    tema(); const { ctx, w, h, dpr } = this.p, o = this.o, fim = RELOGIO.agora(), ini = fim - o.janela;
    this.rev = Math.min(1, (performance.now() - this.t0) / 1100);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, w, h);
    const padR = o.eixo ? 38 : 0, padB = o.tempo ? 16 : 0, padT = 6, cw = w - padR, ch = h - padB - padT;
    let mx = o.max ?? 0; if (o.max == null) { for (const a of this.d) for (const p of a) if (p[0] >= ini - 20 && p[1] > mx) mx = p[1]; mx = mx * 1.18 || 1; if (o.limiar) mx = Math.max(mx, o.limiar * 1.15); }
    this.topo += (mx - this.topo) * .08;
    const X = (t) => ((t - ini) / o.janela) * cw, Y = (v) => padT + ch - ((v - o.min) / (this.topo - o.min)) * ch;
    // grade
    ctx.font = `10px ${M}`; ctx.textBaseline = 'middle'; ctx.lineWidth = 1;
    for (let i = 0; i <= 3; i++) { const v = o.min + (this.topo - o.min) * i / 3, y = Math.round(Y(v)) + .5; ctx.strokeStyle = FIO; ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(cw, y); ctx.stroke(); if (o.eixo && i > 0) { ctx.fillStyle = CINZA; ctx.fillText((o.eixoFmt || o.fmt)(v), cw + 6, y); } }
    if (o.tempo) { ctx.fillStyle = CINZA; ctx.textBaseline = 'alphabetic'; const pas = o.janela / 3; for (let i = 0; i <= 3; i++) { const x = cw * i / 3, rot = i === 3 ? 'agora' : `−${Math.round((o.janela - pas * i) / 60)} min`; ctx.textAlign = i === 0 ? 'left' : i === 3 ? 'right' : 'center'; ctx.fillText(rot, x, h - 3); } ctx.textAlign = 'left'; }
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, cw * ease(this.rev), h); ctx.clip();
    this.d.forEach((a, si) => {
      const s0 = o.series[si] || o.series[0], s = { ...s0, cor: tinta(s0.cor) }; if (a.length < 2) return;
      const pts = []; for (let i = 0; i < a.length; i++) { const p = a[i]; if (p[0] < ini - 30 || !isFinite(p[1])) continue; pts.push([X(p[0]), Y(Math.max(o.min, p[1]))]); }
      if (pts.length < 2) return;
      const traca = () => { ctx.beginPath(); pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); };
      if (s.area) { traca(); ctx.lineTo(pts[pts.length - 1][0], padT + ch); ctx.lineTo(pts[0][0], padT + ch); ctx.closePath(); const g = ctx.createLinearGradient(0, padT, 0, padT + ch); g.addColorStop(0, s.cor === TINTA ? `rgba(${RGB},.14)` : `rgba(${RGB},.06)`); g.addColorStop(1, `rgba(${RGB},0)`); ctx.fillStyle = g; ctx.fill(); }
      ctx.setLineDash(s.traco ? [3, 3] : []); ctx.lineJoin = 'round'; ctx.lineWidth = s.larg || 1.5; ctx.strokeStyle = s.cor; traca(); ctx.stroke();
      if (o.limiar != null) { const yl = Y(o.limiar); ctx.save(); ctx.beginPath(); ctx.rect(0, 0, cw, yl); ctx.clip(); ctx.strokeStyle = DESTAQUE; ctx.lineWidth = (s.larg || 1.5) + .4; traca(); ctx.stroke(); ctx.restore(); }
      if (si === 0) { const [lx, ly] = pts[pts.length - 1]; ctx.setLineDash([]); ctx.fillStyle = s.cor; ctx.beginPath(); ctx.arc(lx, ly, 2.6, 0, 7); ctx.fill(); const pul = (performance.now() / 1400) % 1; ctx.strokeStyle = `rgba(${RGB},${.35 * (1 - pul)})`; ctx.beginPath(); ctx.arc(lx, ly, 3 + pul * 9, 0, 7); ctx.stroke(); }
    });
    ctx.setLineDash([]); ctx.restore();
    for (const mk of (o.marcas || [])) {   // incidentes: linha vertical no instante em que começaram
      if (mk.t < ini || mk.t > fim + 6) continue; const x = Math.round(Math.min(X(mk.t), cw - 1)) + .5;
      ctx.strokeStyle = DESTAQUE; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(x, padT); ctx.lineTo(x, padT + ch); ctx.stroke();
      ctx.font = `10px ${M}`; const tw = ctx.measureText(mk.txt).width + 10, bx = x + tw > cw ? x - tw : x;
      ctx.fillStyle = DESTAQUE; ctx.fillRect(bx, padT, tw, 16); ctx.fillStyle = '#fff'; ctx.textBaseline = 'middle'; ctx.fillText(mk.txt, bx + 5, padT + 8.5);
    }
    if (o.limiar != null) { const y = Math.round(Y(o.limiar)) + .5; ctx.strokeStyle = 'rgba(255,43,78,.55)'; ctx.setLineDash([2, 4]); ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(cw, y); ctx.stroke(); ctx.setLineDash([]); if (o.eixo) { ctx.fillStyle = '#fbfbf9'; ctx.fillRect(cw + 2, y - 7, padR, 14); ctx.fillStyle = DESTAQUE; ctx.font = `10px ${M}`; ctx.textBaseline = 'middle'; ctx.fillText((o.eixoFmt || o.fmt)(o.limiar), cw + 6, y); } }
    // leitura no ponteiro
    if (this.mx >= 0 && this.mx <= cw && this.d[0] && this.d[0].length) {
      const t = ini + (this.mx / cw) * o.janela; let best = null; for (const p of this.d[0]) if (!best || Math.abs(p[0] - t) < Math.abs(best[0] - t)) best = p;
      if (best) { const x = X(best[0]), y = Y(best[1]); ctx.strokeStyle = `rgba(${RGB},.35)`; ctx.beginPath(); ctx.moveTo(Math.round(x) + .5, padT); ctx.lineTo(Math.round(x) + .5, padT + ch); ctx.stroke();
        ctx.fillStyle = FUNDO; ctx.strokeStyle = TINTA; ctx.beginPath(); ctx.arc(x, y, 3.5, 0, 7); ctx.fill(); ctx.stroke();
        const d = new Date(best[0] * 1000), txt = `${o.fmt(best[1])}${o.un ? ' ' + o.un : ''} · ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}:${String(d.getSeconds()).padStart(2, '0')}`;
        ctx.font = `11px ${M}`; const tw = ctx.measureText(txt).width + 14, bx = Math.min(Math.max(x - tw / 2, 0), cw - tw), by = Math.max(padT, y - 30);
        ctx.fillStyle = TINTA; ctx.fillRect(bx, by, tw, 20); ctx.fillStyle = ETQ; ctx.textBaseline = 'middle'; ctx.fillText(txt, bx + 7, by + 10.5); }
    }
  }
  fim() { this.p.fim(); }
}

// faixa de calor: uma linha por núcleo, uma coluna por amostra
export class Calor {
  constructor(cv, o = {}) { this.cv = cv; this.o = Object.assign({ janela: 900, rotulos: [] }, o); this.p = prepara(cv); this.d = []; this.t0 = performance.now(); }
  dados(arrs) { this.d = arrs; }
  desenha() {
    tema();
    const { ctx, w, h, dpr } = this.p, o = this.o, fim = RELOGIO.agora(), ini = fim - o.janela, n = this.d.length; if (!n) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, w, h);
    const padL = 30, cw = w - padL - 38, rh = (h - (n - 1) * 3) / n, rev = ease(Math.min(1, (performance.now() - this.t0) / 1300));
    ctx.font = `10px ${M}`; ctx.textBaseline = 'middle';
    this.d.forEach((a, r) => {
      const y = r * (rh + 3); ctx.fillStyle = CINZA; ctx.fillText(o.rotulos[r] || `C${r}`, 0, y + rh / 2);
      ctx.fillStyle = TRILHO; ctx.fillRect(padL, y, cw, rh);
      for (let i = 0; i < a.length; i++) {
        const [t, v] = a[i], t2 = a[i + 1] ? a[i + 1][0] : t + 15; if (t2 < ini) continue;
        const x = padL + Math.max(0, (t - ini) / o.janela) * cw, x2 = padL + Math.min(1, (t2 - ini) / o.janela) * cw; if (x > padL + cw * rev) break;
        const k = Math.max(0, Math.min(1, v / 100));
        ctx.fillStyle = v >= 90 ? DESTAQUE : `rgba(${RGB},${(.06 + k * .9).toFixed(3)})`; ctx.fillRect(x, y, Math.max(1, x2 - x - .6), rh);
      }
      const ult = a[a.length - 1]; if (ult) { ctx.fillStyle = ult[1] >= 90 ? DESTAQUE : TINTA; ctx.fillText(`${ult[1].toFixed(0)}%`, padL + cw + 6, y + rh / 2); }
    });
  }
  fim() { this.p.fim(); }
}

// mini-linha (latência dos serviços): sem eixo, só o desenho
export function mini(cv, a, cor = 'tinta') {
  tema(); cor = tinta(cor);
  const r = cv.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 2), w = r.width, h = r.height; if (!w) return;
  if (cv.width !== Math.round(w * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
  const ctx = cv.getContext('2d'); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, w, h);
  const v = (a || []).slice(-60).map((p) => p[1]).filter(isFinite); if (v.length < 2) return;
  const mn = Math.min(...v), mx = Math.max(...v), rg = mx - mn || 1;
  ctx.beginPath(); v.forEach((y, i) => { const X = (i / (v.length - 1)) * w, Y = h - 2 - ((y - mn) / rg) * (h - 4); i ? ctx.lineTo(X, Y) : ctx.moveTo(X, Y); });
  ctx.strokeStyle = cor; ctx.lineWidth = 1.2; ctx.stroke();
}
