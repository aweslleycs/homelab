// Orbe do assistente: esfera de pontos girando devagar dentro de anéis de HUD.
// desenhaOrbe() desenha num contexto 2D qualquer (também na tela da máquina, no pátio);
// criaOrbe() anima um <canvas> com DPR e estados: 'calmo' | 'pensa' | 'fala' | 'alerta'.
const N = 380, PTS = [];
for (let i = 0; i < N; i++) {   // esfera de Fibonacci: pontos bem distribuídos
  const y = 1 - (i / (N - 1)) * 2, r = Math.sqrt(1 - y * y), a = i * 2.399963;
  PTS.push([Math.cos(a) * r, y, Math.sin(a) * r]);
}
let TINTA = '12,12,13', ESC = false; const RED = '255,43,78';   // TINTA segue o modo escuro a cada quadro

export function desenhaOrbe(cx, x, y, R, t, o = {}) {
  const ener = o.ener ?? 0, alerta = o.alerta ?? 0, rot = t * (.16 + ener * .25), inc = .38 + Math.sin(t * .07) * .06;
  const cr = Math.cos(rot), sr = Math.sin(rot), ci = Math.cos(inc), si = Math.sin(inc);
  ESC = typeof document !== 'undefined' && document.documentElement.classList.contains('escuro'); TINTA = ESC ? '236,236,232' : '12,12,13';
  cx.save(); cx.translate(x, y);
  // núcleo: brilho suave que pulsa quando o assistente fala
  const pulso = 1 + ener * .08 * Math.sin(t * 9);
  const g = cx.createRadialGradient(0, 0, 0, 0, 0, R * .9 * pulso);
  g.addColorStop(0, `rgba(${alerta > .5 ? RED : TINTA},${.07 + ener * .05})`); g.addColorStop(1, `rgba(${TINTA},0)`);
  cx.fillStyle = g; cx.beginPath(); cx.arc(0, 0, R * pulso, 0, 7); cx.fill();
  // modo volume (popup flutuante): luz de cima à esquerda e anel orbital que passa atrás e na frente da esfera
  const OX = R * 1.42, OY = R * .36, OT = -.32;
  const orbita = (frente) => {
    cx.save(); cx.rotate(OT);
    cx.strokeStyle = `rgba(${TINTA},${frente ? .62 : .2})`; cx.lineWidth = frente ? 1.3 : 1;
    cx.beginPath(); cx.ellipse(0, 0, OX, OY, 0, frente ? 0 : Math.PI, frente ? Math.PI : Math.PI * 2); cx.stroke();
    for (let k = 0; k < 4; k++) {
      const a = t * .45 + k * Math.PI / 2, z = Math.sin(a);
      if ((z >= 0) !== frente) continue;
      const r = (1.4 + (z + 1) * 1.4) * (R / 60);
      cx.fillStyle = k === 0 ? `rgb(${RED})` : `rgba(${TINTA},${(.35 + (z + 1) * .3).toFixed(2)})`;
      cx.beginPath(); cx.arc(Math.cos(a) * OX, Math.sin(a) * OY, r, 0, 7); cx.fill();
    }
    cx.restore();
  };
  if (o.vol) {
    orbita(false);
    const sg = cx.createRadialGradient(-R * .38, -R * .42, R * .04, 0, 0, R * pulso * 1.02);
    sg.addColorStop(0, ESC ? 'rgba(74,74,80,.92)' : 'rgba(255,255,255,.96)'); sg.addColorStop(.5, ESC ? 'rgba(32,32,36,.72)' : 'rgba(246,246,243,.7)'); sg.addColorStop(.86, `rgba(${TINTA},.07)`); sg.addColorStop(1, `rgba(${TINTA},.2)`);
    cx.fillStyle = sg; cx.beginPath(); cx.arc(0, 0, R * pulso, 0, 7); cx.fill();
  }
  // pontos da esfera, os de trás mais apagados
  for (let i = 0; i < N; i++) {
    const p = PTS[i], X = p[0] * cr + p[2] * sr, Z0 = -p[0] * sr + p[2] * cr, Y = p[1] * ci - Z0 * si, Z = p[1] * si + Z0 * ci;
    const d = (Z + 1) / 2, s = R * pulso, raio = (o.vol ? .5 + d * d * 2.6 : .7 + d * 1.6) * (R / 150);
    const quente = alerta > .08 && (i * 7919) % 17 === 0;
    cx.fillStyle = `rgba(${quente ? RED : TINTA},${(.1 + d * .78).toFixed(3)})`;
    cx.beginPath(); cx.arc(X * s, Y * s, raio, 0, 7); cx.fill();
  }
  if (o.vol) orbita(true);
  // equador inclinado
  cx.strokeStyle = `rgba(${TINTA},.16)`; cx.lineWidth = 1;
  cx.beginPath(); cx.ellipse(0, 0, R * pulso, R * pulso * Math.abs(si), 0, 0, 7); cx.stroke();
  // anel com marcações, girando ao contrário
  const R1 = R * 1.2; cx.save(); cx.rotate(-t * .05);
  cx.strokeStyle = `rgba(${TINTA},${o.vol ? .22 : .55})`; cx.beginPath(); cx.arc(0, 0, R1, 0, 7); cx.stroke();
  for (let k = 0; k < 72; k++) { const a = k / 72 * Math.PI * 2, l = k % 6 === 0 ? R * .06 : R * .025; cx.beginPath(); cx.moveTo(Math.cos(a) * R1, Math.sin(a) * R1); cx.lineTo(Math.cos(a) * (R1 + l), Math.sin(a) * (R1 + l)); cx.stroke(); }
  cx.restore();
  // arcos tracejados externos
  const R2 = R * 1.36; cx.save(); cx.rotate(t * .08); cx.strokeStyle = `rgba(${TINTA},.3)`; cx.lineWidth = 1.5;
  for (let k = 0; k < 3; k++) { cx.beginPath(); cx.arc(0, 0, R2, k * 2.09, k * 2.09 + 1.2); cx.stroke(); }
  cx.restore();
  // arco vermelho de destaque + ponto em órbita
  const R3 = R * 1.28, a3 = t * (.22 + ener * .6);
  cx.strokeStyle = `rgba(${RED},.95)`; cx.lineWidth = 2; cx.beginPath(); cx.arc(0, 0, R3, a3, a3 + .7 + alerta * 1.2); cx.stroke();
  cx.fillStyle = `rgb(${RED})`; cx.beginPath(); cx.arc(Math.cos(-t * .4) * R2, Math.sin(-t * .4) * R2, 2.6 * (R / 150) + 1, 0, 7); cx.fill();
  cx.restore();
}

export function criaOrbe(cv, { tamanho, vol } = {}) {
  const cx = cv.getContext('2d'); let w = 0, h = 0, dpr = 1, raf = 0, vivo = true, estado = 'calmo', ener = 0, alerta = 0;
  const reduz = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const mede = () => { dpr = Math.min(2, devicePixelRatio || 1); const r = cv.getBoundingClientRect(); w = r.width; h = r.height; cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); };
  const ro = new ResizeObserver(mede); ro.observe(cv); mede();
  let antes = performance.now();
  const quadro = (agora) => {
    if (!vivo) return;
    const dt = Math.min(.1, (agora - antes) / 1000); antes = agora;
    const alvoE = estado === 'fala' ? 1 : estado === 'pensa' ? .55 : 0, alvoA = estado === 'alerta' ? 1 : 0;
    ener += (alvoE - ener) * Math.min(1, dt * 3); alerta += (alvoA - alerta) * Math.min(1, dt * 2);
    if (w > 0) {
      cx.setTransform(dpr, 0, 0, dpr, 0, 0); cx.clearRect(0, 0, w, h);
      const R = (tamanho || Math.min(w, h)) / 2 / 1.45;
      desenhaOrbe(cx, w / 2, h / 2, R, reduz ? 4 : agora / 1000, { ener, alerta, vol });   // relógio absoluto: igual ao da tela da máquina no pátio
    }
    raf = requestAnimationFrame(quadro);
  };
  raf = requestAnimationFrame(quadro);
  return {
    estado(s) { estado = s; },
    fim() { vivo = false; cancelAnimationFrame(raf); ro.disconnect(); },
  };
}
