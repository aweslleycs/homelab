// Console do homelab: tela de login e painel ao vivo. Abre por cima de tudo (no pátio, depois que a câmera entra no monitor).
// abreConsole({ aoFechar }) → { fecha }. Também roda sozinho em homelab/index.html.
import { sonda, entra, gravacao, liga, sessaoSalva, sai, um, porChave, alcancavel } from './dados.js';
import { Linha, Calor, mini, RELOGIO } from './graficos.js';
import { MARCA } from './icones.js';
import { MONO, HL_HOST } from './marca.js';
import { criaOrbe } from './orbe.js';
import { criaAtlas, NOME_IA } from './atlas.js';
import { criaAbertura, preparaSom } from './abertura.js';

// modo escuro: classe .escuro no <html>, guardada neste navegador (o CSS e os canvas leem dela)
const TEMA_K = 'hl-tema';
try { if (localStorage.getItem(TEMA_K) === 'escuro') document.documentElement.classList.add('escuro'); } catch (_) { }
function trocaTema(btn) {
  const e = document.documentElement.classList.toggle('escuro');
  try { localStorage.setItem(TEMA_K, e ? 'escuro' : 'claro'); } catch (_) { }
  if (btn) { btn.setAttribute('aria-pressed', String(e)); btn.lastChild.textContent = e ? 'Claro' : 'Escuro'; }
}

const AQUI = '/homelab/';   // caminho fixo: no pátio publicado o JS vira um pacote só (publica.py)
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const dois = (n) => String(n).padStart(2, '0');
const GB = (b) => b / 1073741824;
const curto = (b) => (b >= 1048576 ? (b / 1048576).toFixed(1) + 'M' : (b / 1024).toFixed(0) + 'K');
const ms = (v) => (v >= 1000 ? (v / 1000).toFixed(1) + 's' : v.toFixed(0));
const taxa = (b) => (b >= 1048576 ? (b / 1048576).toFixed(1) + ' MB/s' : (b / 1024).toFixed(0) + ' KB/s');
const IP = HL_HOST.ip, URLS = (p, c = '') => `http://${IP}:${p}${c}`;
const monoSvg = `<svg class="hl__mono" viewBox="0 0 100 100" aria-hidden="true"><path d="${MONO}"/></svg>`;
const ico = (k) => (MARCA[k] ? `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${MARCA[k]}"/></svg>` : `<em>${esc(k)}</em>`);

const SERVICOS = [
  { svc: 'Grafana', ic: 'grafana', d: 'painéis', url: URLS(3000) },
  { svc: 'Prometheus', ic: 'prometheus', d: 'métricas', url: URLS(9090, '/targets') },
  { svc: 'Zabbix', ic: 'Z', d: 'hosts e alertas', url: URLS(8080) },
  { svc: 'Portainer', ic: 'portainer', d: 'contêineres', url: URLS(9000) },
  { svc: 'Balcão', ic: 'kubernetes', d: 'app no cluster', url: URLS(30502, '/scalar/') },
  { svc: 'MinIO K8s', ic: 'minio', d: 'no Kubernetes', url: URLS(30901) },
];
const palavras = (txt) => txt.split(' ').map((p, i) => `<span class="hl__palavra"><span style="transition-delay:${(.05 + i * .07).toFixed(2)}s">${esc(p)}</span></span>`).join(' ');

let cssPronto = null;
function carregaCss() {
  if (!cssPronto) cssPronto = new Promise((res) => { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = AQUI + 'console.css'; l.onload = res; l.onerror = res; document.head.appendChild(l); });
  return cssPronto;
}

export async function abreConsole({ aoFechar, voltar } = {}) {
  await carregaCss();
  const raiz = document.createElement('div'); raiz.className = 'hl'; raiz.setAttribute('role', 'dialog'); raiz.setAttribute('aria-modal', 'true'); raiz.setAttribute('aria-label', 'Console do homelab');
  const salvo = sessaoSalva();
  raiz.innerHTML = `
  <div class="hl__grid"></div>
  <section class="hl__login">
    <div class="hl__barra mono">${monoSvg}<b>Homelab</b>
      <div class="hl__dir"><span class="hl__sonda"><span class="hl__ponto cinza"></span> procurando o servidor</span></div></div>
    <div class="hl__corpo">
      <div>
        <div class="hl__lgOrbe"><canvas aria-hidden="true"></canvas></div>
        <p class="hl__k mono hl__lgK">${NOME_IA} · assistente do homelab</p>
        <h1 class="hl__boas">${palavras('Bem-vindo ao seu homelab!')}</h1>
      </div>
      <form class="hl__form" autocomplete="on" novalidate>
        <h2>${palavras('Entrar no homelab')}</h2>
        <label class="hl__campo"><span class="mono">Usuário</span><input name="u" autocomplete="username" value="aluno" spellcheck="false" autocapitalize="off"></label>
        <label class="hl__campo hl__campo--s"><span class="mono">Senha</span><input name="s" type="password" autocomplete="current-password"></label>
        <button class="hl__btn" type="submit"><span class="hl__btnT">${salvo ? 'Continuar sessão' : 'Entrar'}</span><i>→</i></button>
        <p class="hl__msg mono" aria-live="polite"></p>
        <button class="hl__link mono hl__vergrav" type="button">Ver a gravação de 60 min →</button>
      </form>
    </div>
    <div class="hl__rodape mono"><span>acesso restrito</span><span>${esc(voltar || 'Esc · voltar ao laboratório')}</span></div>
  </section>
  <section class="hl__painel" aria-live="off"></section>`;
  document.body.appendChild(raiz);
  const $ = (s, el = raiz) => el.querySelector(s);
  const login = $('.hl__login'), form = $('.hl__form'), msg = $('.hl__msg'), btn = $('.hl__btn'), btnT = $('.hl__btnT');
  let fechado = false, pararDados = null, raf = 0, fonte = null, temSonda = false;

  // orbe do assistente no lugar do relógio
  const orbeLg = criaOrbe($('.hl__lgOrbe canvas'));
  requestAnimationFrame(() => { raiz.classList.add('on'); setTimeout(() => { login.classList.add('on'); if (!salvo) $('input[name=s]').focus({ preventScroll: true }); else btn.focus({ preventScroll: true }); }, 220); });

  // o servidor responde? (sem login)
  sonda().then((r) => {
    if (fechado) return; temSonda = r.ok; const s = $('.hl__sonda');
    if (r.ok) s.innerHTML = `<span class="hl__ponto viva"></span> servidor respondendo · <b>${r.ms} ms</b>`;
    else { s.innerHTML = `<span class="hl__ponto cinza"></span> servidor fora de alcance`; msg.textContent = 'Daqui não dá para alcançar o servidor. A gravação mostra 60 min reais.'; }
  });

  form.addEventListener('submit', async (e) => {
    e.preventDefault(); if (btn.classList.contains('carrega')) return;
    preparaSom();   // o clique libera o áudio para os bipes da abertura
    msg.classList.remove('erro'); $('.hl__campo--s').classList.remove('erro'); btn.classList.add('carrega'); btnT.textContent = 'Verificando'; orbeLg.estado('pensa');
    try {
      fonte = salvo && !$('input[name=s]').value ? salvo : await entra($('input[name=u]').value.trim(), $('input[name=s]').value);
      btn.classList.add('ok'); btnT.textContent = 'Acesso liberado'; orbeLg.estado('fala'); abrePainel();
    } catch (err) {
      btn.classList.remove('carrega'); btnT.textContent = 'Entrar'; orbeLg.estado('alerta'); setTimeout(() => orbeLg.estado('calmo'), 1600);
      msg.classList.add('erro'); form.classList.remove('treme'); void form.offsetWidth; form.classList.add('treme');
      if (err.tipo === 'senha') { msg.textContent = 'Usuário ou senha não conferem.'; $('.hl__campo--s').classList.add('erro'); $('input[name=s]').select(); sai(); }
      else msg.textContent = alcancavel() ? 'O servidor não respondeu. Tente de novo ou veja a gravação.' : 'Daqui não dá para alcançar o servidor. Veja a gravação.';
    }
  });
  $('.hl__vergrav').addEventListener('click', async () => { preparaSom(); $('.hl__vergrav').textContent = 'Carregando a gravação…'; fonte = await gravacao(); abrePainel(); });

  // ---------------- painel ----------------
  const graf = [], marcas = [];   // incidentes acionados nesta sessão: aparecem nos gráficos de CPU e de latência
  let ultimo = null;
  function montaPainel() {
    const grav = fonte.modo === 'gravacao', dg = grav ? new Date(fonte.gravado * 1000) : null;
    $('.hl__painel').innerHTML = `
    <header class="hl__topo">
      ${monoSvg}<span class="hl__nome">Homelab</span><span class="hl__onde mono">${HL_HOST.nome} · ${IP}</span>
      <nav class="hl__abas mono" aria-label="Seções"><button type="button" data-aba="mon" class="on">Monitoramento</button><button type="button" data-aba="as">${NOME_IA}</button></nav>
      ${grav ? `<span class="hl__chip grav mono"><span class="hl__ponto cinza"></span>Gravação · ${dois(dg.getDate())}/${dois(dg.getMonth() + 1)}, 60 min reais</span>` : '<span class="hl__chip mono"><span class="hl__ponto viva"></span>Ao vivo · a cada 5 s</span>'}
      <div class="hl__dir mono"><span>alvos <b class="hl__alvosT">–</b></span><span class="hl__relo">--:--:--</span><span>${grav ? 'visitante' : 'aluno'}</span><button class="hl__tema mono" type="button" aria-pressed="${document.documentElement.classList.contains('escuro')}" title="Alternar modo escuro"><i></i>${document.documentElement.classList.contains('escuro') ? 'Claro' : 'Escuro'}</button><button class="hl__sair mono" type="button">Sair ⎋</button></div>
    </header>
    <main class="hl__as"></main>
    <div class="hl__mon">
    <main class="hl__grade">
      <section class="hl__p hl__p--maq" style="transition-delay:.05s">
        <div class="hl__cab mono"><b>01</b> Máquina · ${HL_HOST.nome}<div class="hl__dir"><span class="hl__leg">CPU</span><span class="hl__leg red">limite 85%</span><span>15 min</span></div></div>
        <div class="hl__big">
          <div class="hl__n" data-k="cpu">–<small>% CPU</small></div>
          <div class="hl__kv"><strong data-k="mem">–</strong><span class="mono">Memória</span></div>
          <div class="hl__kv"><strong data-k="disco">–</strong><span class="mono">Disco C:</span></div>
          <div class="hl__kv"><strong data-k="dk">–</strong><span class="mono">Docker · CPU</span></div>
          <div class="hl__kv"><strong data-k="ligado">–</strong><span class="mono">Ligado há</span></div>
        </div>
        <div class="hl__graf"><canvas data-g="cpu"></canvas></div>
        <div class="hl__calor"><canvas data-g="cores"></canvas></div>
      </section>
      <section class="hl__p hl__p--rec" style="transition-delay:.12s">
        <div class="hl__cab mono"><b>02</b> Recursos<div class="hl__dir"><span>uso agora</span></div></div>
        <div class="hl__aneis">
          <svg viewBox="0 0 200 200" aria-hidden="true">${[90, 74, 58, 42].map((r, i) => `<circle class="tr" cx="100" cy="100" r="${r}"/><circle class="vl" data-a="${i}" cx="100" cy="100" r="${r}" stroke-dasharray="${(2 * Math.PI * r).toFixed(1)}" stroke-dashoffset="${(2 * Math.PI * r).toFixed(1)}"/>`).join('')}</svg>
          <div class="hl__lista">${['CPU', 'Memória', 'Disco C:', 'Docker · memória'].map((n, i) => `<div class="hl__lin"><i></i><span class="mono">${n}</span><b data-a="${i}">–</b></div>`).join('')}</div>
        </div>
        <div class="hl__dois">
          <div><div class="hl__cab mono" style="margin:0"><b>Rede</b><div class="hl__dir"><span class="hl__leg">recebe</span><span class="hl__leg tr">envia</span></div></div><div class="hl__graf"><canvas data-g="rede"></canvas></div></div>
          <div><div class="hl__cab mono" style="margin:0"><b>Disco</b><div class="hl__dir"><span class="hl__leg">lê</span><span class="hl__leg tr">grava</span></div></div><div class="hl__graf"><canvas data-g="io"></canvas></div></div>
        </div>
      </section>
      <section class="hl__p hl__p--svc" style="transition-delay:.2s">
        ${SERVICOS.map((s) => `<a class="hl__svc" href="${s.url}" target="_blank" rel="noopener" data-svc="${esc(s.svc)}" title="Abrir ${esc(s.svc)}">
          <span class="hl__ico">${ico(s.ic)}</span><span class="nm">${esc(s.svc)}</span>
          <span class="st mono"><span class="hl__ponto cinza"></span><span class="ms">–</span><canvas></canvas></span></a>`).join('')}
      </section>
      <section class="hl__p hl__p--erp" style="transition-delay:.28s">
        <div class="hl__cab mono"><b>03</b> Balcão · Python + MongoDB no Kubernetes<div class="hl__dir"><span class="hl__leg">latência p95</span><span class="hl__leg tr">erros %</span><span class="hl__leg red">800 ms</span></div></div>
        <div class="hl__num4">
          <div><strong data-k="rps">–</strong><span class="mono">Requisições/s</span></div>
          <div><strong data-k="p95">–</strong><span class="mono">Latência p95</span></div>
          <div><strong data-k="erros">–</strong><span class="mono">Erros 5xx</span></div>
          <div><strong data-k="pedidos">–</strong><span class="mono">Réplicas prontas</span></div>
        </div>
        <div class="hl__graf"><canvas data-g="p95"></canvas></div>
        <button type="button" class="hl__link mono hl__praAtlas">${grav ? 'incidentes de treino só ao vivo' : `treinar incidentes com o ${NOME_IA} →`}</button>
      </section>
      <section class="hl__p hl__p--k8s" style="transition-delay:.34s">
        <div class="hl__cab mono"><b>04</b> Kubernetes<div class="hl__dir"><span>docker-desktop</span></div></div>
        <div class="hl__pods" data-k="pods">–</div>
        <div class="hl__miud mono"><span>reinícios <b data-k="reinicios">–</b></span><span>volumes <b data-k="pvc">–</b></span></div>
        <div class="hl__barras"></div>
      </section>
      <section class="hl__p hl__p--alr" style="transition-delay:.4s">
        <div class="hl__cab mono"><b>05</b> Alertas<div class="hl__dir"><span>Prometheus · 16 regras</span></div></div>
        <div class="hl__alr"></div>
        <div class="hl__alvos mono"><span>alvos coletando</span><b data-k="alvos">–</b></div>
        <div class="hl__matriz" aria-label="Alvos do Prometheus"></div>
      </section>
    </main>
    <aside class="hl__p hl__trilho" style="transition-delay:.46s" aria-label="Notícias">
      <div class="hl__cab mono"><b>Radar</b> notícias<div class="hl__dir"><span class="hl__radarT">carregando</span></div></div>
      <div class="hl__seg mono" data-ling role="group" aria-label="Língua">${[['tudo', 'Tudo'], ['pt', 'Português'], ['en', 'Inglês']].map(([v, n]) => `<button type="button" data-v="${v}">${n}</button>`).join('')}</div>
      <ul class="hl__news"></ul>
    </aside>
    <div class="hl__pop"></div>
    </div>`;
    const G = (k) => $(`canvas[data-g="${k}"]`);
    const pct = (v) => v.toFixed(0) + '%';
    graf.push(['cpu', new Linha(G('cpu'), { max: 100, limiar: 85, fmt: pct, un: '', marcas })]);
    graf.push(['cores', new Calor(G('cores'), { rotulos: ['N1', 'N2', 'N3', 'N4'] })]);
    graf.push(['rede', new Linha(G('rede'), { fmt: taxa, eixoFmt: curto, tempo: false, series: [{ cor: 'tinta', area: true }, { cor: 'tinta', traco: true, larg: 1.2 }] })]);
    graf.push(['io', new Linha(G('io'), { fmt: taxa, eixoFmt: curto, tempo: false, series: [{ cor: 'tinta', area: true }, { cor: 'tinta', traco: true, larg: 1.2 }] })]);
    graf.push(['p95', new Linha(G('p95'), { limiar: 800, fmt: (v) => v.toFixed(0), eixoFmt: ms, un: 'ms', marcas, series: [{ cor: 'tinta', area: true }, { cor: 'tinta', traco: true, larg: 1.2 }] })]);
    $('.hl__sair').addEventListener('click', () => { sai(); fecha(); });
    $('.hl__tema').addEventListener('click', (e) => trocaTema(e.currentTarget));
    $('.hl__painel').dataset.aba = 'mon';
    $('.hl__praAtlas').addEventListener('click', () => { if (!grav) { aba('as'); if (atlas && atlas.vista) atlas.vista('incidentes'); } });
    $('.hl__abas').addEventListener('click', (e) => { const b = e.target.closest('[data-aba]'); if (b) aba(b.dataset.aba); });
    criaAtlas($('.hl__as'), { fonte, AQUI, esc, ico, url: (p, c) => URLS(p, c), marca: (txt) => marcas.push({ t: Date.now() / 1000, txt }), aoAba: aba, radar: $('.hl__trilho'), pop: $('.hl__pop') })
      .then((a) => { if (fechado) return a.fim(); atlas = a; if (ultimo) mostra(ultimo); })
      .catch((err) => { $('.hl__as').innerHTML = `<p class="hl__k mono" style="padding:24px">${NOME_IA} não carregou: ${esc(err.message)}</p>`; });   // Sair encerra a sessão; Esc só volta ao laboratório
  }

  // números que contam até o valor novo
  const tw = new Map();
  function conta(el, v, fmt) {
    if (!el) return; if (!isFinite(v)) { if (tw.has(el)) el.classList.add('velho'); else el.innerHTML = '–'; return; }   // consulta falhou agora: fica o último valor, apagado
    el.classList.remove('velho');
    const de = tw.has(el) ? tw.get(el).v : 0, t0 = performance.now(), dur = tw.has(el) ? 700 : 1300; tw.set(el, { v });
    const passo = (t) => { const u = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - u, 3); el.innerHTML = fmt(de + (v - de) * e); if (u < 1 && tw.get(el).v === v) requestAnimationFrame(passo); };
    requestAnimationFrame(passo);
  }
  const K = (k) => $(`[data-k="${k}"]`);
  function anel(i, frac, txt, quente) {
    const c = $(`circle.vl[data-a="${i}"]`), L = +c.getAttribute('stroke-dasharray'); c.style.strokeDashoffset = (L * (1 - Math.max(0, Math.min(1, frac)))).toFixed(1); c.classList.toggle('red', quente);
    const b = $(`.hl__lin b[data-a="${i}"]`); b.textContent = txt; b.style.color = quente ? 'var(--red)' : '';
  }
  function duracao(s) { const d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60); return d ? `${d}<small>d</small> ${h}<small>h</small>` : `${h}<small>h</small> ${m}<small>min</small>`; }

  let atlas = null;
  function aba(qual) {
    const p = $('.hl__painel'); if (p.dataset.aba === qual) return; p.dataset.aba = qual;
    raiz.querySelectorAll('.hl__abas [data-aba]').forEach((b) => b.classList.toggle('on', b.dataset.aba === qual));
    if (qual === 'mon') graf.forEach(([, g]) => { g.t0 = performance.now() + 80; });
    if (atlas) atlas.aba(qual);   // os gráficos se desenham de novo ao entrar
  }
  const bom = {};   // último valor bom de cada consulta: com o servidor no limite, uma consulta às vezes falha
  function mostra(E) {
    ultimo = E; const v = E.v, h = E.h;
    const U = (k, d = NaN) => { const x = um(v[k]); if (isFinite(x)) bom[k] = x; return k in bom ? bom[k] : d; };
    RELOGIO.t = E.t; RELOGIO.chegou = performance.now();
    const cpu = U('cpu'), mem = U('mem'), memT = U('memT'), dsk = U('disco'), dskT = U('discoT'), dkm = U('dkMem'), dkmT = U('dkMemT');
    conta(K('cpu'), cpu, (x) => `${x.toFixed(0)}<small>% CPU</small>`); K('cpu').classList.toggle('red', cpu >= 85);
    conta(K('mem'), GB(mem), (x) => `${x.toFixed(1)}<small>/ ${GB(memT).toFixed(0)} GB</small>`);
    conta(K('disco'), GB(dsk), (x) => `${x.toFixed(0)}<small>/ ${GB(dskT).toFixed(0)} GB</small>`);
    conta(K('dk'), U('dkCpu'), (x) => `${x.toFixed(0)}<small>%</small>`);
    K('ligado').innerHTML = duracao(U('ligado', 0));
    anel(0, cpu / 100, `${cpu.toFixed(0)}%`, cpu >= 85);
    anel(1, mem / memT, `${GB(mem).toFixed(1)} GB`, mem / memT >= .9);
    anel(2, dsk / dskT, `${(100 * dsk / dskT).toFixed(0)}%`, dsk / dskT >= .9);
    anel(3, dkm / dkmT, `${GB(dkm).toFixed(1)} / ${GB(dkmT).toFixed(0)} GB`, dkm / dkmT >= .9);
    const S = (k, ch = '_') => (h[k] && h[k][ch]) || [];
    const gs = Object.fromEntries(graf);
    gs.cpu.dados([S('cpu')]); gs.rede.dados([S('rx'), S('tx')]); gs.io.dados([S('ioR'), S('ioW')]); gs.p95.dados([S('p95'), S('erros')]);
    gs.cores.dados(Object.keys(h.cores || {}).sort().map((k) => h.cores[k]));
    // serviços
    const ok = porChave(v.svc, 'svc'), ms = porChave(v.svcMs, 'svc');
    raiz.querySelectorAll('.hl__svc').forEach((a) => {
      const s = a.dataset.svc, tem = s in ok, up = ok[s] === 1;
      a.classList.toggle('fora', tem && !up); a.querySelector('.hl__ponto').className = 'hl__ponto ' + (!tem ? 'cinza' : up ? '' : 'viva');
      a.querySelector('.ms').textContent = !tem ? 'sem sonda' : up ? `${(ms[s] || 0).toFixed(0)} ms` : 'fora do ar';
      mini(a.querySelector('canvas'), (h.svcMs || {})[s], up ? 'tinta' : '#ff2b4e');
    });
    // Balcão (laboratório no Kubernetes)
    conta(K('rps'), U('rps'), (x) => `${x.toFixed(1)}<small>/s</small>`);
    const p95 = U('p95'), err = U('erros', 0);
    conta(K('p95'), p95, (x) => `${x.toFixed(0)}<small>ms</small>`); K('p95').classList.toggle('red', p95 >= 800);
    conta(K('erros'), err, (x) => `${x.toFixed(1)}<small>%</small>`); K('erros').classList.toggle('red', err >= 2);
    conta(K('pedidos'), U('pedidos'), (x) => `${x.toFixed(0)}<small>/ ${isFinite(U('replT')) ? U('replT').toFixed(0) : '–'}</small>`); K('pedidos').classList.toggle('red', U('pedidos') < U('replT'));
    // Kubernetes
    const pok = U('podsOk'), pt = U('pods');
    K('pods').innerHTML = `${isFinite(pok) ? pok.toFixed(0) : '–'}<small>/ ${isFinite(pt) ? pt.toFixed(0) : '–'} pods prontos</small>`;
    K('reinicios').textContent = isFinite(U('reinicios')) ? U('reinicios').toFixed(0) : '–'; K('pvc').textContent = isFinite(U('pvc')) ? U('pvc').toFixed(0) : '–';
    const pm = (v.podMem || []).slice().sort((a, b) => b.v - a.v).slice(0, 6), mx = pm.length ? pm[0].v : 1, bx = $('.hl__barras');
    const nomes = pm.map((p) => p.m.pod || '?');
    if (bx.dataset.n !== nomes.join()) { bx.dataset.n = nomes.join(); bx.innerHTML = pm.map((p) => `<div class="hl__barra2"><span>${esc(p.m.pod || '?')}</span><b></b><i></i></div>`).join(''); }
    [...bx.children].forEach((el, i) => { const p = pm[i]; el.querySelector('b').textContent = `${(p.v / 1048576).toFixed(0)} MB`; requestAnimationFrame(() => el.querySelector('i').style.setProperty('--w', `${(100 * p.v / mx).toFixed(1)}%`)); });
    // alertas
    const al = (v.alertas || []).map((a) => a.m), ar = $('.hl__alr');
    ar.innerHTML = al.length ? al.map((m) => `<div class="hl__alerta${m.alertstate === 'pending' ? ' pend' : ''}"><i></i><b>${esc(m.alertname)}</b><span class="mono" style="color:var(--cinza)">${esc(m.alertstate === 'pending' ? 'pendente' : m.severity || 'disparando')}</span></div>`).join('')
      : '<div class="hl__calmo"><strong>Tudo em ordem</strong><span class="mono">nenhum alerta disparando</span></div>';
    const mz = $('.hl__matriz'), alv = (v.alvosL || []).slice().sort((a, b) => (a.m.job + a.m.instance).localeCompare(b.m.job + b.m.instance));
    if (mz.childElementCount !== alv.length) mz.innerHTML = alv.map(() => '<i></i>').join('');
    alv.forEach((a, i) => { const el = mz.children[i]; el.className = a.v === 1 ? '' : 'fora'; el.title = `${a.m.job} · ${a.m.instance} · ${a.v === 1 ? 'coletando' : 'fora do ar'}`; });
    const av = U('alvos'), at = U('alvosT');
    K('alvos').textContent = `${isFinite(av) ? av : '–'} / ${isFinite(at) ? at : '–'}`; $('.hl__alvosT').textContent = `${isFinite(av) ? av : '–'}/${isFinite(at) ? at : '–'}`;
    if (atlas) atlas.atualiza(E, U);
  }

  function laco() {
    if (fechado) return;
    for (const [, g] of graf) g.desenha();
    const rl = $('.hl__relo'); if (rl) { const d = new Date((fonte && fonte.modo === 'gravacao' ? fonte.relogio() : Date.now() / 1000) * 1000); rl.textContent = `${dois(d.getHours())}:${dois(d.getMinutes())}:${dois(d.getSeconds())}`; }
    raf = requestAnimationFrame(laco);
  }

  // depois do login: a abertura do Atlas (girando, bipando, cumprimentando) cobre a tela enquanto os dados chegam;
  // quando ela termina, o monitoramento se monta e o Atlas desce até o balão do canto
  let abertura = null;
  async function abrePainel() {
    montaPainel();
    abertura = criaAbertura(raiz, { fonte, nome: NOME_IA });
    setTimeout(() => { login.classList.add('sai'); }, 200); setTimeout(() => orbeLg.fim(), 1200);
    revela(abertura);
    let primeiro = true;
    const erroDados = (e) => { if (e.tipo === 'senha') { sai(); fecha(); } };
    pararDados = await liga(fonte, (E) => {
      mostra(E);
      if (primeiro) { primeiro = false; abertura.dados(E); }
    }, erroDados);
  }
  async function revela(ab) {
    await ab.pronta();
    if (fechado) { ab.fim(); return; }
    const pop = $('.hl__pop');
    for (let i = 0; i < 20 && pop && !pop.querySelector('.hl__popOrbe'); i++) await new Promise((r) => setTimeout(r, 100));   // o balão nasce junto com o Atlas
    if (pop) pop.classList.add('chega');
    raiz.classList.add('vivo'); graf.forEach(([, g]) => { g.t0 = performance.now() + 350; }); laco();
    await ab.voa(pop && pop.querySelector('.hl__popOrbe'));
    if (pop) pop.classList.remove('chega');
    abertura = null;
  }

  const tecla = (e) => { if (e.key === 'Escape') { e.preventDefault(); fecha(); } };
  addEventListener('keydown', tecla);

  function fecha() {
    if (fechado) return; fechado = true;
    orbeLg.fim(); if (abertura) abertura.fim(); if (atlas) atlas.fim(); cancelAnimationFrame(raf); if (pararDados) pararDados(); removeEventListener('keydown', tecla);
    graf.forEach(([, g]) => g.fim());
    raiz.classList.remove('on');
    setTimeout(() => { raiz.remove(); if (aoFechar) aoFechar(); }, 360);
  }
  return { fecha, raiz };
}
