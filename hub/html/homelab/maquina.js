// A máquina do homelab na bancada do laboratório: monitor branco, gabinete com LEDs e teclado.
// A tela é um canvas vivo (relógio, nome do servidor, "clique para entrar"). Clicar nela leva a câmera para dentro (patio3.js).
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { MONO, HL_HOST, NOME_IA } from './marca.js';
import { desenhaOrbe } from './orbe.js';
export { MONO, HL_HOST };


const BANCADA_Y = .92;                      // tampo da bancada da parede norte (blender/patio3.py: bancada(16.7, 14.25, 6.2, .7))
const POS = { x: 17.42, z: -14.24 };        // no vão entre os monitores de 16.7 e 18.3
const TELA = { w: .54, h: .3375 };          // 16:10

export function criaMaquina({ THREE, cena, env }) {
  const g = new THREE.Group(); g.name = 'homelab'; cena.add(g);
  const branco = new THREE.MeshStandardMaterial({ color: 0xeeeeea, roughness: .42, metalness: 0, envMap: env, envMapIntensity: .9, emissive: 0x202124, emissiveIntensity: 1 });
  const aluminio = new THREE.MeshStandardMaterial({ color: 0xa9abaf, roughness: .3, metalness: .85, envMap: env, envMapIntensity: 1.1 });
  const preto = new THREE.MeshStandardMaterial({ color: 0x0b0b0c, roughness: .35, metalness: .2, envMap: env, envMapIntensity: .5 });
  const add = (geo, mat, x, y, z) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); g.add(m); return m; };

  // ---- monitor: corpo, tela viva, pescoço e base ----
  const mon = new THREE.Group(); mon.position.set(POS.x, BANCADA_Y + .27, POS.z); mon.rotation.x = -.06; g.add(mon);
  const corpo = new THREE.Mesh(new RoundedBoxGeometry(TELA.w + .036, TELA.h + .05, .02, 4, .007), branco); corpo.position.y = -.008; mon.add(corpo);
  const cv = document.createElement('canvas'); cv.width = 1024; cv.height = 640; const cx = cv.getContext('2d');
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  if (!globalThis.AWCS_PROD) globalThis.__hlTela = cv;   // teste: comparar a tela com o login (fora do pacote publicado)
  const telaMat = new THREE.MeshBasicMaterial({ map: tex, toneMapped: false, fog: false }); telaMat.color.setScalar(1.18);   // um pouco acima de 1: o bloom acende a borda
  const tela = new THREE.Mesh(new THREE.PlaneGeometry(TELA.w, TELA.h), telaMat); tela.position.set(0, .004, .0102); mon.add(tela);
  const queixo = new THREE.Mesh(new THREE.BoxGeometry(.03, .004, .002), preto); queixo.position.set(0, -TELA.h / 2 - .019, .0105); mon.add(queixo); // a "câmera" embaixo da tela
  add(new THREE.BoxGeometry(.05, .2, .014), aluminio, POS.x, BANCADA_Y + .1, POS.z - .03).rotation.x = .1;
  add(new THREE.CylinderGeometry(.085, .09, .008, 48), aluminio, POS.x, BANCADA_Y + .004, POS.z - .02);

  // ---- gabinete: o servidor em si, com a fresta de LEDs ----
  const GX = POS.x + .42, GH = .34;
  add(new RoundedBoxGeometry(.17, GH, .3, 4, .012), branco, GX, BANCADA_Y + GH / 2, POS.z + .02);
  add(new THREE.BoxGeometry(.022, GH - .07, .004), preto, GX - .045, BANCADA_Y + GH / 2, POS.z + .171);
  const leds = [];
  for (let i = 0; i < 7; i++) {
    const m = new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false, fog: false });
    const l = add(new THREE.BoxGeometry(.008, .016, .002), m, GX - .045, BANCADA_Y + .07 + i * .03, POS.z + .174); leds.push({ m, fase: Math.random() * 9, vel: 2 + Math.random() * 7 });
  }
  const pw = new THREE.MeshBasicMaterial({ color: 0xff2b4e, toneMapped: false, fog: false }); pw.color.multiplyScalar(2.2);   // o único ponto de cor: ligado
  add(new THREE.CylinderGeometry(.006, .006, .003, 20), pw, GX + .045, BANCADA_Y + GH - .035, POS.z + .172).rotation.x = Math.PI / 2;
  for (let i = 0; i < 9; i++) add(new THREE.BoxGeometry(.07, .002, .002), preto, GX + .03, BANCADA_Y + .05 + i * .012, POS.z + .171);   // grade de ventilação

  // ---- teclado ----
  const kc = document.createElement('canvas'); kc.width = 512; kc.height = 160; const kx = kc.getContext('2d');
  kx.fillStyle = '#e9e9e5'; kx.fillRect(0, 0, 512, 160); kx.fillStyle = '#d4d4cf';
  const linhas = [14, 14, 13, 12, 11];
  linhas.forEach((n, r) => { if (r === 4) return; const off = 12 + r * 10, kw = (500 - off) / n; for (let c = 0; c < n; c++) kx.fillRect(off + c * kw, 10 + r * 28, kw - 5, 22); });
  [[12, 60], [76, 60], [140, 230], [374, 60], [438, 62]].forEach(([x, w]) => kx.fillRect(x, 10 + 4 * 28, w, 22));
  const kt = new THREE.CanvasTexture(kc); kt.colorSpace = THREE.SRGBColorSpace;
  add(new RoundedBoxGeometry(.34, .012, .11, 2, .004), branco, POS.x - .02, BANCADA_Y + .006, POS.z + .27);
  const topo = new THREE.Mesh(new THREE.PlaneGeometry(.33, .1), new THREE.MeshStandardMaterial({ map: kt, roughness: .5, envMap: env, envMapIntensity: .8, emissive: 0x1a1a1c }));
  topo.rotation.x = -Math.PI / 2; topo.position.set(POS.x - .02, BANCADA_Y + .0125, POS.z + .27); g.add(topo);

  // ---- luz da tela no tampo e no teclado (falsa, sem custo de luz real) ----
  const gc = document.createElement('canvas'); gc.width = gc.height = 128; const gx = gc.getContext('2d');
  const rg = gx.createRadialGradient(64, 40, 4, 64, 40, 64); rg.addColorStop(0, 'rgba(225,235,255,.9)'); rg.addColorStop(1, 'rgba(225,235,255,0)'); gx.fillStyle = rg; gx.fillRect(0, 0, 128, 128);
  const brilho = new THREE.Mesh(new THREE.PlaneGeometry(.95, .55), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(gc), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, opacity: .32, fog: false }));
  brilho.rotation.x = -Math.PI / 2; brilho.position.set(POS.x, BANCADA_Y + .002, POS.z + .2); g.add(brilho);

  // ---- tela de bloqueio ----
  const mono = new Path2D(MONO);
  let foco = 0, ultimo = -1, fonteOk = false;
  document.fonts && document.fonts.load('500 150px "Space Grotesk"').then(() => document.fonts.load('400 22px "Geist Mono"')).then(() => { fonteOk = true; ultimo = -1; });
  // a tela de bloqueio é o espelho do login (console.js) na mesma escala: a 1600×900 o login fica em x·1,5625 e (y−32)·1,5625
  // quando a câmera termina de entrar, o HTML aparece por cima sem emenda
  function desenha(agora) {
    const esc = document.documentElement.classList.contains('escuro'), P = esc ? { papel: '#0d0d0f', tinta: '#ececE8', cinza: '#8f8f88', fio: '#2a2a2f', grade: 'rgba(236,236,232,.06)' } : { papel: '#f2f2ef', tinta: '#0c0c0d', cinza: '#74746d', fio: '#dcdcd7', grade: 'rgba(12,12,13,.06)' };   // segue o modo escuro do console
    const W = 1024, H = 640;
    const M = fonteOk ? '"Geist Mono", monospace' : 'monospace', T = fonteOk ? '"Space Grotesk", sans-serif' : 'sans-serif', E = 41, D = 983;
    cx.letterSpacing = '0px'; cx.fillStyle = P.papel; cx.fillRect(0, 0, W, H);
    cx.strokeStyle = P.grade; cx.lineWidth = 1;
    for (let x = 64; x < W; x += 64) { cx.beginPath(); cx.moveTo(x + .5, 0); cx.lineTo(x + .5, H); cx.stroke(); }
    for (let y = 32 + 57.6; y < H; y += 57.6) { cx.beginPath(); cx.moveTo(0, Math.round(y) + .5); cx.lineTo(W, Math.round(y) + .5); cx.stroke(); }
    cx.save(); cx.translate(E, 46); cx.scale(.15, .15); cx.fillStyle = P.tinta; cx.fill(mono, 'evenodd'); cx.restore();
    cx.textBaseline = 'middle'; cx.letterSpacing = '.6px'; cx.font = `500 6.7px ${M}`; cx.fillStyle = P.tinta; cx.fillText('HOMELAB', 64, 53.5);
    cx.textAlign = 'right'; cx.fillStyle = P.tinta; cx.fillText('ONLINE', D, 53.5); cx.fillStyle = '#ff2b4e'; cx.beginPath(); cx.arc(D - cx.measureText('ONLINE').width - 10, 53.5, 3, 0, 7); cx.fill(); cx.textAlign = 'left';
    cx.fillStyle = P.tinta; cx.fillRect(E, 73, D - E, 1);
    const vx = (agora / 2600 % 1) * (D - E - 60); cx.fillStyle = '#ff2b4e'; cx.fillRect(E + vx, 72, 60, 3);   // varredura na linha
    desenhaOrbe(cx, 147.2, 272, 83.4, agora / 1000);   // o mesmo orbe do login, no mesmo relógio (performance.now)
    cx.textBaseline = 'alphabetic'; cx.font = `400 6.7px ${M}`; cx.fillStyle = P.cinza; cx.fillText(`${NOME_IA.toUpperCase()} · ASSISTENTE DO HOMELAB`, E, 402.6);
    cx.fillStyle = P.tinta; cx.letterSpacing = '-1.3px'; cx.font = `500 37.9px ${T}`; cx.fillText('Bem-vindo ao seu', E, 443.5); cx.fillText('homelab!', E, 480.4);
    cx.letterSpacing = '-.6px'; cx.font = `500 29px ${T}`; cx.fillStyle = P.tinta; cx.fillText('Entrar no homelab', 714, 222); cx.letterSpacing = '0px';
    cx.fillStyle = foco > .5 ? '#ff2b4e' : P.tinta; cx.fillRect(714, 362, D - 714, 35);   // o botão do login já está aqui
    cx.font = `500 11px ${M}`; cx.fillStyle = P.papel; cx.textBaseline = 'middle'; cx.fillText(Math.floor(agora / 530) % 2 ? 'CLIQUE PARA ENTRAR' : 'CLIQUE PARA ENTRAR _', 727, 380); cx.textAlign = 'right'; cx.fillText('→', D - 13, 380); cx.textAlign = 'left';
    cx.fillStyle = P.fio; cx.fillRect(0, 571, W, 1);
    cx.letterSpacing = '.6px'; cx.font = `400 6.7px ${M}`; cx.fillStyle = P.cinza; cx.fillText('ACESSO RESTRITO', E, 587); cx.textAlign = 'right'; cx.fillText('ESC · VOLTAR AO LABORATÓRIO', D, 587); cx.textAlign = 'left';
    tex.needsUpdate = true;
  }
  desenha(performance.now());

  const alvoV = new THREE.Vector3(), normal = new THREE.Vector3(), q = new THREE.Quaternion();
  let hover = 0, alvoHover = 0;
  return {
    grupo: g, tela,
    mira(rc) { return rc.intersectObject(g, true).length > 0; },
    destaque(v) { alvoHover = v ? 1 : 0; },
    // centro da tela e a normal dela, no mundo: para onde a câmera mergulha
    alvo(P, N) { tela.updateWorldMatrix(true, false); tela.getWorldPosition(P); tela.getWorldQuaternion(q); N.set(0, 0, 1).applyQuaternion(q); return { w: TELA.w, h: TELA.h }; },
    quadro(t, dt, visivel) {
      hover += (alvoHover - hover) * Math.min(1, dt * 8); foco = hover;
      branco.emissiveIntensity = 1 + hover * .8;
      for (const l of leds) { const a = Math.sin(t * l.vel + l.fase) > .15 ? 1 : .18; l.m.color.setScalar(a * 1.6); }
      if (!visivel) return;
      const agora = performance.now(), s = Math.floor(agora / 100); if (s !== ultimo) { ultimo = s; desenha(agora); }   // 10 por segundo: o orbe gira devagar
    },
  };
}
