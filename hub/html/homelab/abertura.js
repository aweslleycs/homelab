// Abertura do console (abertura): logo depois do login, o Atlas aparece grande no meio, girando, como um
// "carregando". Bipa (pi-pi-po-po-po), cumprimenta em voz ("Boa tarde, senhor."), confere os sistemas com os dados que
// chegam e solta uma frase feita pela IA com o estado real do homelab. Depois desce até o canto, no lugar do balão
// flutuante, enquanto o monitoramento se monta por baixo. Clique, Enter ou Esc pulam.
import { criaOrbe } from './orbe.js';

const espera = (ms) => new Promise((r) => setTimeout(r, ms));
const CHAVE_SOM = 'hl_som', CHAVE_OLA = 'hl_ola';
const somLigado = () => { try { return localStorage.getItem(CHAVE_SOM) !== '0'; } catch (e) { return true; } };

// ---------- voz de robô: bipes curtos com deslize de frequência (sem arquivo de áudio) ----------
let ac = null;
export function preparaSom() {   // chamar dentro do clique do login: o navegador só libera áudio depois de um gesto
  if (!somLigado()) return;
  try { ac = ac || new (window.AudioContext || window.webkitAudioContext)(); if (ac.state === 'suspended') ac.resume(); } catch (e) { ac = null; }
}
function bipes(padrao = 'pipipopopo') {
  if (!ac || !somLigado()) return 0;
  const notas = padrao === 'pipipopopo'
    ? [[2350, 2600, .07], [2500, 2200, .07], [880, 1180, .1], [1180, 760, .1], [940, 1500, .16]]
    : Array.from({ length: 4 }, () => { const f = 700 + Math.random() * 1900; return [f, f * (.7 + Math.random() * .7), .05 + Math.random() * .08]; });
  let t = ac.currentTime + .02;
  const saida = ac.createGain(); saida.gain.value = .055; saida.connect(ac.destination);
  for (const [f0, f1, d] of notas) {
    const o = ac.createOscillator(), g = ac.createGain();
    o.type = 'square'; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + d);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(1, t + .008); g.gain.exponentialRampToValueAtTime(.001, t + d);
    o.connect(g); g.connect(saida); o.start(t); o.stop(t + d + .02);
    t += d + .035;
  }
  return (t - ac.currentTime) * 1000;
}
function diz(txt) {   // a saudação em voz alta (voz do sistema em português, um pouco grave)
  if (!somLigado() || !('speechSynthesis' in window)) return;
  try {
    const u = new SpeechSynthesisUtterance(txt), vozes = speechSynthesis.getVoices();
    u.voice = vozes.find((v) => /pt-BR/i.test(v.lang) && /Daniel|Antonio|Google|Microsoft/i.test(v.name)) || vozes.find((v) => /^pt/i.test(v.lang)) || null;
    u.lang = 'pt-BR'; u.pitch = .82; u.rate = 1.02; u.volume = .9;
    speechSynthesis.cancel(); speechSynthesis.speak(u);
  } catch (e) { /* sem voz: fica o texto */ }
}

// ---------- frase do momento ----------
function leDados(E) {
  const v = (E && E.v) || {}, alv = v.alvosL || [], al = (v.alertas || []).map((a) => a.m || {});
  return { alvos: alv.filter((a) => a.v === 1).length, total: alv.length, disparados: al.filter((a) => a.alertstate === 'firing').length, pendentes: al.filter((a) => a.alertstate === 'pending').length };
}
function fraseLocal(d, h) {
  if (!d) return 'Sistemas acordando. Já já eu te conto como está tudo.';
  if (d.disparados) return `${d.disparados === 1 ? 'Um alerta' : d.disparados + ' alertas'} piscando lá dentro. Separei por gravidade para o senhor.`;
  const base = d.total && d.alvos === d.total ? `Os ${d.total} alvos estão respondendo` : d.total ? `${d.alvos} de ${d.total} alvos respondendo` : 'O servidor respondeu';
  const fim = h < 12 ? 'Bom momento para o treino antes do café esfriar.' : h < 18 ? 'Nenhum incêndio à vista. Dá para treinar com calma.' : 'Noite tranquila no rack. Quer encarar um incidente?';
  return `${base}. ${fim}`;
}
async function fraseIa(fonte, d, h, nome) {   // uma frase curta pelo Claude (atlas-api), no máximo a cada 20 min; se demorar, fica a local
  if (!fonte || fonte.modo !== 'vivo' || !fonte.atlas) return null;
  try { const c = JSON.parse(sessionStorage.getItem(CHAVE_OLA) || 'null'); if (c && Date.now() - c.t < 1200000) return c.txt; } catch (e) { /* nada */ }
  const pedido = fonte.atlas('ia/pergunta', 'POST', {
    pergunta: `Você é o ${nome}, o assistente de bordo do homelab de estudo, que acabou de entrar no console. Responda com UMA frase curta (no máximo 18 palavras), ` +
      'espirituosa, tom de computador de bordo de nave, chamando-o de "senhor" e citando um dado real do contexto. Sem emoji, sem aspas, sem repetir bom dia ou boa tarde.',
    contexto: { hora: h, alvos_respondendo: d ? d.alvos : null, alvos_total: d ? d.total : null, alertas_disparados: d ? d.disparados : null, alertas_em_observacao: d ? d.pendentes : null },
  }).then((r) => (r && r.texto ? String(r.texto).replace(/^["“]|["”]$/g, '').trim().slice(0, 180) : null)).catch(() => null);
  const txt = await Promise.race([pedido, espera(3800).then(() => null)]);
  if (txt) try { sessionStorage.setItem(CHAVE_OLA, JSON.stringify({ t: Date.now(), txt })); } catch (e) { /* nada */ }
  return txt;
}

export function criaAbertura(raiz, { fonte, nome = 'Atlas' }) {
  const reduz = matchMedia('(prefers-reduced-motion: reduce)').matches, h = new Date().getHours();
  const ola = `${h < 5 ? 'Boa noite' : h < 12 ? 'Bom dia' : h < 18 ? 'Boa tarde' : 'Boa noite'}, senhor.`;
  const el = document.createElement('div'); el.className = 'hl__ab'; el.setAttribute('role', 'status'); el.setAttribute('aria-live', 'polite');
  el.innerHTML = `
    <div class="hl__abOrbe"><canvas aria-hidden="true"></canvas></div>
    <div class="hl__abTx">
      <p class="hl__abNome mono">${nome} · assistente do homelab</p>
      <h1 class="hl__abOla"></h1>
      <ul class="hl__abSis mono"><li data-k="srv"><i></i><span>servidor</span><b>conectando</b></li><li data-k="alv"><i></i><span>alvos do Prometheus</span><b>…</b></li><li data-k="ale"><i></i><span>alertas</span><b>…</b></li></ul>
      <p class="hl__abFrase"></p>
    </div>
    <button type="button" class="hl__abSom mono" aria-pressed="${somLigado()}">${somLigado() ? 'som ligado' : 'som desligado'}</button>
    <p class="hl__abPula mono">clique para pular</p>`;
  raiz.appendChild(el);
  const $ = (s) => el.querySelector(s), orbe = criaOrbe($('canvas'), { vol: true });
  let dados = null, avisaDados = null, pular = false, avisaPulo = null, acabou = false;
  const chegou = new Promise((r) => { avisaDados = r; }), pulou = new Promise((r) => { avisaPulo = r; });
  const pula = () => { if (!pular) { pular = true; avisaPulo(); } };
  el.addEventListener('click', (e) => { if (!e.target.closest('.hl__abSom')) pula(); });
  const tecla = (e) => { if (e.key === 'Enter' || e.key === ' ' || e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); pula(); } };
  addEventListener('keydown', tecla, true);
  $('.hl__abSom').addEventListener('click', () => {
    const lig = !somLigado(); try { localStorage.setItem(CHAVE_SOM, lig ? '1' : '0'); } catch (e) { /* nada */ }
    $('.hl__abSom').setAttribute('aria-pressed', String(lig)); $('.hl__abSom').textContent = lig ? 'som ligado' : 'som desligado';
    if (!lig && 'speechSynthesis' in window) speechSynthesis.cancel(); else preparaSom();
  });

  async function digita(alvo, txt, ms = 22) {
    for (let i = 1; i <= txt.length && !pular; i += 1) { alvo.textContent = txt.slice(0, i); await espera(ms); }
    alvo.textContent = txt;
  }
  const marca = (k, txt, estado = 'ok') => { const li = $(`[data-k="${k}"]`); li.className = estado; li.querySelector('b').textContent = txt; };

  requestAnimationFrame(() => el.classList.add('on'));
  // o roteiro: bipes, saudação, checagem dos sistemas, frase da IA
  const roteiro = (async () => {
    orbe.estado('pensa');
    await espera(reduz ? 0 : 380);
    const dur = bipes('pipipopopo'); await espera(Math.min(900, dur * .7));
    orbe.estado('fala'); diz(ola);
    await digita($('.hl__abOla'), ola, 46);
    const d = await Promise.race([chegou, espera(5000).then(() => null)]);
    if (d) {
      marca('srv', 'no ar');
      await espera(pular ? 0 : 260); bipes('curto');
      marca('alv', d.total ? `${d.alvos}/${d.total}` : 'sem dados', d.total && d.alvos < d.total ? 'atencao' : 'ok');
      await espera(pular ? 0 : 260);
      marca('ale', d.disparados ? `${d.disparados} disparado${d.disparados > 1 ? 's' : ''}` : d.pendentes ? `${d.pendentes} em observação` : 'nenhum', d.disparados ? 'erro' : d.pendentes ? 'atencao' : 'ok');
      if (d.disparados) orbe.estado('alerta');
    } else { marca('srv', 'sem resposta', 'erro'); marca('alv', '—', 'atencao'); marca('ale', '—', 'atencao'); }
    orbe.estado('pensa');
    const frase = (await fraseIa(fonte, d, h, nome)) || fraseLocal(d, h);
    orbe.estado(d && d.disparados ? 'alerta' : 'fala');
    await digita($('.hl__abFrase'), frase, 18);
    orbe.estado(d && d.disparados ? 'alerta' : 'calmo');
    await espera(pular ? 0 : 900);
  })();

  return {
    dados(E) { dados = leDados(E); avisaDados(dados); },
    pronta: () => Promise.race([roteiro, pulou]),
    // desce até o balão do canto (FLIP): o orbe grande encolhe no lugar do orbe do balão; o fundo some por baixo
    async voa(alvo) {
      if (acabou) return; acabou = true; removeEventListener('keydown', tecla, true);
      const caixa = $('.hl__abOrbe'), de = caixa.getBoundingClientRect();
      const para = alvo && alvo.getBoundingClientRect(), ok = para && para.width > 4;
      el.classList.add('sai');
      if (ok && !reduz) {
        const s = para.width / de.width, dx = para.left + para.width / 2 - (de.left + de.width / 2), dy = para.top + para.height / 2 - (de.top + de.height / 2);
        caixa.style.transform = `translate(${dx}px, ${dy}px) scale(${s})`;
        await espera(1150);
      } else await espera(reduz ? 120 : 600);
      orbe.fim(); el.remove();
    },
    fim() { acabou = true; removeEventListener('keydown', tecla, true); orbe.fim(); el.remove(); },
  };
}
