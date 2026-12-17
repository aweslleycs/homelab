// Atlas: o assistente do homelab. Lê os indicadores, monta o treino do dia (trilhas e certificações),
// simula incidentes em 3 níveis (só com aprovação, sempre com prazo), ensina a resolver passo a passo,
// dá XP e conquistas, e usa o Claude (pela atlas-api, esforço baixo/médio) para leitura, quiz, retorno e perguntas.
import { criaOrbe } from './orbe.js';
import { um, porChave } from './dados.js';
import { NOME_IA } from './marca.js';
import { criaJogo, XP } from './jogo.js';
import { criaTerminal } from './terminal.js';
import { explica, ehTerminal } from './explica.js';

export { NOME_IA };
const CHAVE = 'hl_atlas';
const SINAIS = {
  p95: '1000*histogram_quantile(0.95,sum by (le)(rate(balcao_http_request_duration_seconds_bucket[2m])))',
  erros: '100*(sum(rate(balcao_http_requests_total{status=~"5.."}[2m])) or vector(0))/clamp_min(sum(rate(balcao_http_requests_total[2m])),0.001)',
  e500: 'sum(rate(balcao_http_requests_total{status="500"}[2m])) or vector(0)',
  e503: 'sum(rate(balcao_http_requests_total{status="503"}[2m])) or vector(0)',
  rps: 'sum(rate(balcao_http_requests_total[2m]))',
  repApi: 'sum(kube_deployment_status_replicas_available{namespace="balcao",deployment="balcao-api"}) or vector(0)',
  repProxy: 'sum(kube_deployment_status_replicas_available{namespace="balcao",deployment="mongo-proxy"}) or vector(0)',
  waitApi: 'sum(kube_pod_container_status_waiting_reason{namespace="balcao",pod=~"balcao-api.*"}) or vector(0)',
  naoProntoApi: 'sum(kube_pod_status_ready{namespace="balcao",pod=~"balcao-api.*",condition="false"}) or vector(0)',
  reinApi: 'sum(kube_pod_container_status_restarts_total{namespace="balcao",pod=~"balcao-api.*"}) or vector(0)',
  mongoUp: 'max(mongodb_up{job="k8s-balcao-mongodb"}) or vector(0)',
  cpu: '100*(1-avg(rate(windows_cpu_time_seconds_total{mode="idle"}[2m])))',
  alvosFora: 'count(up == 0) or vector(0)',
  repMongo: 'sum(kube_deployment_status_replicas_available{namespace="balcao",deployment="mongo-exporter"}) or vector(0)',
  pods: 'sum(kube_pod_status_ready{condition="true"})',
  espera: 'sum(kube_pod_container_status_waiting_reason{namespace="balcao"}) or vector(0)',
  reinBalcao: 'sum(kube_pod_container_status_restarts_total{namespace="balcao"})',
  repTf: 'sum(kube_deployment_status_replicas_available{namespace="tf-lab",deployment="tf-web"}) or vector(0)',
  siteTf: 'max(probe_success{job="tf-lab",alvo="kubernetes"}) or vector(0)',
};
const RUIM = { p95: 800, erros: 5, cpu: 85, alvosFora: 1, espera: 1, waitApi: 1, naoProntoApi: 1, e500: .5, e503: .5 };
const BAIXO = { repMongo: 1, repTf: 1, siteTf: 1, repApi: 2, repProxy: 1, mongoUp: 1 };
const NIVEIS_INC = ['', 'Iniciante', 'Intermediário', 'Avançado'];
let NIVEIS_EX = ['', 'Fundamentos', 'Operação', 'Diagnóstico', 'Avançado', 'Especialista'];
const SERVIDOR = 'localhost', TREINO = 'C:\\homelab-sre\\lab\\treino.ps1';
const cmdTreino = (caso) => `powershell -NoProfile -ExecutionPolicy Bypass -File ${TREINO} ${caso ? '-Caso ' + caso : '-Desfazer'}`;

const dois = (n) => String(n).padStart(2, '0');
const diaDe = (d) => `${d.getFullYear()}-${dois(d.getMonth() + 1)}-${dois(d.getDate())}`;
const num = (v, un = '') => {
  if (!isFinite(v)) return '–';
  if (un === 'ms') return v >= 1000 ? (v / 1000).toFixed(1).replace('.', ',') + ' s' : Math.round(v) + ' ms';
  const b = Math.abs(v) >= 100 || Number.isInteger(v) ? Math.round(v).toLocaleString('pt-BR') : (Math.abs(v) < 1 ? v.toFixed(2) : v.toFixed(1)).replace('.', ',');
  return b + (un === '%' ? '%' : un ? ' ' + un : '');
};
const hash = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return h >>> 0; };
const rng = (a) => () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const espera = (ms) => new Promise((r) => setTimeout(r, ms));
const ehCmd = (s) => /^(kubectl|docker|ssh|terraform|cd |select|explain |create |drop |curl|time\(|histogram|100 \*|count\(|sum\(|sum by|topk|\{|quantile_over_time|stage\.)/.test(s);
const ERRO_IA = {
  sem_chave: 'Para eu usar o Claude, falta a chave da API no servidor.', limite_do_dia: 'Já usei o limite de hoje do Claude. Amanhã eu volto.',
  chave_invalida: 'A chave do Claude no servidor não foi aceita.', limite_api: 'O Claude pediu uma pausa. Tente daqui a um minuto.',
  sem_rede: 'O servidor não alcançou o Claude agora.', recusa: 'Essa eu prefiro não responder.', offline: 'O Claude só funciona ao vivo.',
};
const msgIa = (e) => ERRO_IA[e] || 'Não consegui falar com o Claude agora.';

function estado() {
  const base = { tempo: 30, trilha: 'zero', feitos: {}, hist: [], giro: {}, giroInc: {}, ativo: null, nivelInc: 1, cert: 'pca', quiz: {}, vistos: {}, quizFeito: {}, quizAtual: null, quizProv: {}, xpEx: {}, missao: {}, sug: null, popMin: false, lingua: 'tudo', atualizado: 0 };
  try { return Object.assign(base, JSON.parse(localStorage.getItem(CHAVE) || '{}')); } catch (e) { return base; }
}

// "Primeira vez aqui?": o mapa do laboratório, como treinar e as palavras básicas. Abre sozinho até o primeiro treino feito.
const GLOSSARIO = [
  ['Servidor', 'Computador que fica ligado o tempo todo servindo programas para outros. Aqui, um notebook na rede de casa.'],
  ['Contêiner', 'Um programa embalado com tudo o que precisa para rodar. Roda igual em qualquer máquina.'],
  ['Kubernetes', 'O “gerente” dos contêineres: liga, desliga, reinicia quem cai e troca de versão sem parar o serviço.'],
  ['Pod', 'A menor peça do Kubernetes: um contêiner (às vezes mais de um) rodando. Pods nascem e morrem; o Deployment repõe.'],
  ['Deployment', 'A ordem “quero 2 cópias deste programa, nesta versão”. O Kubernetes trabalha para a realidade bater com ela.'],
  ['Réplica', 'Uma cópia do pod. Com 2 réplicas, se uma cai a outra segue atendendo.'],
  ['Namespace', 'Uma pasta dentro do Kubernetes. Todo o laboratório do Balcão fica na pasta balcao (por isso o -n balcao nos comandos).'],
  ['kubectl', 'O comando para conversar com o Kubernetes. Ex.: kubectl -n balcao get pods lista os pods do laboratório.'],
  ['Métrica', 'Um número medido de tempos em tempos: pedidos por segundo, memória, tempo de resposta. Fica no Prometheus.'],
  ['Log', 'As linhas de texto que o programa escreve contando o que fez e o que deu errado. Ficam no Loki (Grafana › Explore).'],
  ['p95', 'Tempo de resposta: 95% dos pedidos foram mais rápidos que esse valor. Mostra o que os clientes mais lentos sentem.'],
  ['4xx e 5xx', 'Códigos de resposta. 4xx: o pedido estava errado (sem login, sem permissão). 5xx: o servidor errou. Incidente é 5xx.'],
  ['Alerta', 'Regra que avisa quando um número passa do limite por algum tempo. Ex.: mais de 5% de erros por 2 minutos.'],
  ['Rollout e undo', 'Rollout é a troca de versão de um Deployment. Undo volta para a versão anterior: o Ctrl+Z do Kubernetes.'],
];
function comeceAqui(aberto) {
  const ponto = (n, d) => `<li><b>${n}</b><span>${d}</span></li>`;
  return `<details class="hl__det hl__novo"${aberto ? ' open' : ''}><summary class="mono">primeira vez aqui? comece por este mapa</summary>
    <p>Isto é um servidor de verdade: um notebook rodando o <b>Balcão</b> (um app de atendimento ao cliente) dentro do <b>Kubernetes</b>. Duas operadoras e 16 clientes de mentira usam o app o tempo todo. Tudo o que aparece no Monitoramento é real.</p>
    <p class="hl__novoT mono">o caminho de cada pedido</p>
    <ol class="hl__caminho">${ponto('cliente', 'quem usa o app')}${ponto('borda', 'a porta de entrada · balcao-borda')}${ponto('API', 'o programa, 2 cópias · balcao-api')}${ponto('proxy', 'o cano até o banco · mongo-proxy')}${ponto('banco', 'onde ficam os dados · MongoDB')}</ol>
    <p>Quando algo quebra, quebra em um desses pontos. Investigar é andar por esse caminho, da esquerda para a direita, até achar onde.</p>
    <p class="hl__novoT mono">como treinar</p>
    <ol class="hl__novoL">
      <li><b>Cursos:</b> 9 cursos em ordem. Nunca mexeu com servidor? Comece pelo <b>Comece do zero</b>; depois vêm <b>Docker</b> e <b>Kubernetes</b>. Cada aula tem 6 atividades: a explicação, a prática guiada (“Faça como eu fiz”), um <b>desafio sem cola</b> que eu confiro no servidor, leitura extra, um exercício comentado e o resumo. As aulas feitas voltam na <b>revisão do dia</b>, aqui no Início. Concluiu o curso, ganha o certificado.</li>
      <li><b>Incidentes:</b> uma falha de verdade, com prazo. Comece pelo nível Iniciante. Se travar, “Não consegui, me guie” mostra um passo por vez e eu confiro cada um no servidor.</li>
      <li><b>Terminal ›_</b> (no fim do menu): abre um terminal no servidor. Os comandos do laboratório começam com <code>kubectl -n balcao</code>. Errar ali não quebra nada que não volte.</li>
    </ol>
    <p class="hl__novoT mono">as ferramentas</p>
    <ul class="hl__novoL"><li><b>Prometheus:</b> os números (aba Query: cole a consulta e aperte Execute).</li><li><b>Grafana:</b> os gráficos (dashboard “Balcão Lab — do cliente ao banco”) e, em Explore › Loki, os logs.</li><li><b>Terminal:</b> comandos no servidor.</li><li><b>${NOME_IA}:</b> eu leio os números o tempo todo e explico o que estou vendo.</li></ul>
    <details class="hl__det hl__glos"><summary class="mono">palavras que vão aparecer (${GLOSSARIO.length})</summary><dl>${GLOSSARIO.map(([t, d]) => `<dt>${t}</dt><dd>${d}</dd>`).join('')}</dl></details>
  </details>`;
}

export async function criaAtlas(el, { fonte, AQUI, esc, ico, url, marca, aoAba, radar, pop }) {
  const C = await fetch(AQUI + 'trilhas.json', { cache: 'no-cache' }).then((r) => r.json());
  if (C.niveisEx) NIVEIS_EX = C.niveisEx;
  const vivo = fonte.modo === 'vivo', hoje = diaDe(new Date());
  let st = estado(), fim = false, tSync = 0;
  const salva = () => {
    st.atualizado = Date.now();
    try { localStorage.setItem(CHAVE, JSON.stringify(st)); } catch (e) { /* nada */ }
    if (vivo) { clearTimeout(tSync); tSync = setTimeout(() => fonte.atlas('perfil', 'PUT', st).catch(() => {}), 1500); }
  };

  el.innerHTML = `
  <section class="hl__p hl__ia" style="transition-delay:.05s">
    <div class="hl__cab mono"><b>${NOME_IA}</b> assistente do homelab<div class="hl__dir"><span class="hl__iaEst">lendo os indicadores</span></div></div>
    <div class="hl__iaOrbe"><canvas aria-hidden="true"></canvas></div>
    <h2 class="hl__ola"></h2>
    <p class="hl__fala" aria-live="polite"></p>
    <ul class="hl__leitura"></ul>
    <form class="hl__perg"><label class="mono" for="hlPerg">Busque no ${NOME_IA}</label><span><input id="hlPerg" autocomplete="off" maxlength="120" placeholder="ex.: p95, rollout, OOMKilled, índice"><button type="submit" class="hl__mini">Buscar</button></span><div class="hl__resp"></div></form>
  </section>
  <div class="hl__p hl__secoes" data-vista="inicio" style="transition-delay:.14s">
  <nav class="hl__menu mono" role="tablist" aria-label="Seções do ${NOME_IA}">${[['inicio', 'Início'], ['treinos', 'Cursos'], ['incidentes', 'Incidentes'], ['progresso', 'Progresso']].map(([v, n], i) => `<button type="button" role="tab" data-vista="${v}" aria-selected="${i ? 'false' : 'true'}"${i ? '' : ' class="on"'}><span>${n}</span><em class="hl__menuN"></em></button>`).join('')}<button type="button" class="hl__menuTerm" data-term aria-pressed="false" title="PowerShell e cmd no servidor"><span>Terminal</span><em>›_</em></button></nav>
  <div class="hl__vistas">
  <section class="hl__vista hl__inicio" data-v="inicio">
    <div class="hl__cab mono"><b>Para agora</b><div class="hl__dir"><span>${new Date().toLocaleDateString('pt-BR', { weekday: 'long', day: 'numeric', month: 'short' })}</span></div></div>
    ${comeceAqui(!Object.values(st.feitos).some((l) => l.length) && !st.hist.length)}
    <div class="hl__revisao"></div>
    <p class="hl__sug"></p>
    <div class="hl__rap"></div>
  </section>
  <section class="hl__vista hl__treino" data-v="treinos">
    <div class="hl__curso"></div>
    <div class="hl__cert" hidden></div>
    <div class="hl__quiz" hidden></div>
    <div class="hl__prog mono" hidden><span class="hl__progT"></span><i><b></b></i></div>
    <div class="hl__exInc" hidden></div>
  </section>
  <section class="hl__vista hl__incs" data-v="incidentes">
    <div class="hl__cab mono"><b>Incidentes</b> falha real, com prazo e sua aprovação</div>
    <div class="hl__inc"></div>
    <div class="hl__cab mono" style="margin:18px 0 6px"><b>Histórico</b><div class="hl__dir"><span class="hl__histT"></span></div></div>
    <ul class="hl__hist"></ul>
  </section>
  <section class="hl__vista hl__perfil" data-v="progresso">
    <div class="hl__cab mono"><b>Progresso</b><div class="hl__dir"><span class="hl__seqT"></span></div></div>
    <div class="hl__nv"><span class="mono">nível</span><strong class="hl__nvN"></strong><span class="hl__nvXp mono"></span></div>
    <div class="hl__xpBar"><i></i></div>
    <p class="hl__nvProx mono"></p>
    <div class="hl__stats"></div>
    <div class="hl__missao"></div>
    <div class="hl__cab mono" style="margin:14px 0 8px"><b>Conquistas</b><div class="hl__dir"><span class="hl__conqT"></span></div></div>
    <ul class="hl__conq"></ul>
  </section>
  </div>
  </div>
  <aside class="hl__folha" aria-label="Incidente em curso"></aside>
`;
  const $ = (s) => el.querySelector(s);
  const pil = document.createElement('button'); pil.type = 'button'; pil.className = 'hl__pilula mono'; pil.hidden = true;
  pil.innerHTML = '<span class="hl__ponto viva"></span><span class="t"></span>'; el.parentElement.appendChild(pil);
  const orbe = criaOrbe($('.hl__iaOrbe canvas'));
  const TERM = criaTerminal({ casa: el, fonte, vivo, esc });
  let abaAtual = 'mon';

  // ---------- perfil no servidor (vale no PC e no celular) ----------
  if (vivo) {
    try {
      const r = await fonte.atlas('perfil');
      if (r && r.atualizado > st.atualizado) { const ativo = st.ativo; const at = r.ativo || ativo; st = Object.assign(estado(), r, { ativo: at && at.fim > Date.now() ? at : null }); try { localStorage.setItem(CHAVE, JSON.stringify(st)); } catch (e) { /* nada */ } }
    } catch (e) { /* sem atlas-api: fica o local */ }
  }
  const G = criaJogo({ C, st, salva, raiz: el.parentElement, esc, hoje });

  // ---------- Claude ----------
  let claudeOk = false;
  if (vivo) fonte.atlas('saude').then((r) => { claudeOk = !!(r && r.claude); pintaSug(); pintaQuiz(); }).catch(() => {});
  async function ia(tipo, d) {
    if (!vivo) return { erro: 'offline' };
    try { return await fonte.atlas('ia/' + tipo, 'POST', d); } catch (e) { return { erro: 'rede' }; }
  }

  // ---------- fala do assistente (digitada) ----------
  let falaAtual = '', falaVez = 0, falaClaude = 0;
  async function fala(txt, estadoOrbe, alvo) {
    const p = alvo || $('.hl__fala');
    if (!alvo) { if (txt === falaAtual) return; falaAtual = txt; }
    const vez = alvo ? 0 : ++falaVez;
    orbe.estado('fala');
    for (let i = 1; i <= txt.length; i += 2) { if ((!alvo && vez !== falaVez) || fim) return; p.textContent = txt.slice(0, i); await espera(14); }
    p.textContent = txt; orbe.estado(estadoOrbe || (sevMax === 2 ? 'alerta' : 'calmo'));
  }
  const h = new Date().getHours();
  $('.hl__ola').textContent = `${h < 5 ? 'Boa noite' : h < 12 ? 'Bom dia' : h < 18 ? 'Boa tarde' : 'Boa noite'}.`;

  // ---------- leitura dos indicadores ----------
  let sevMax = 0, resumo = {}, topo = '';
  function atualiza(E, U) {
    const v = E.v, itens = [];
    const cpu = U('cpu'), memP = 100 * U('mem') / U('memT'), dP = 100 * U('disco') / U('discoT'), p95 = U('p95'), er = U('erros');
    const al = (v.alertas || []).map((a) => a.m), fir = al.filter((a) => a.alertstate === 'firing'), pen = al.filter((a) => a.alertstate === 'pending');
    const svc = porChave(v.svc, 'svc'), fora = Object.keys(svc).filter((k) => svc[k] === 0);
    if (fir.length) itens.push([2, `${fir.length} alerta${fir.length > 1 ? 's' : ''} disparado${fir.length > 1 ? 's' : ''}: ${[...new Set(fir.map((a) => a.alertname))].slice(0, 2).join(', ')}.`, 'alertas']);
    if (fora.length) itens.push([2, `Fora do ar: ${fora.slice(0, 3).join(', ')}.`, 'serviços']);
    if (isFinite(p95)) itens.push(p95 >= 800 ? [2, `O Balcão está lento: p95 de ${num(p95, 'ms')}. O limite é 800 ms.`, num(p95, 'ms')] : [0, `Balcão respondendo bem, p95 de ${num(p95, 'ms')}.`, num(p95, 'ms')]);
    if (isFinite(er) && er >= 1) itens.push([er >= 5 ? 2 : 1, `${num(er, '%')} das requisições do Balcão voltam erro 5xx.`, num(er, '%')]);
    if (isFinite(cpu)) itens.push(cpu >= 85 ? [2, `CPU em ${num(cpu, '%')}, acima do limite de 85%. Veja em Kubernetes quem está consumindo (kubectl top pods -A).`, num(cpu, '%')] : cpu >= 65 ? [1, `CPU em ${num(cpu, '%')}: carga moderada.`, num(cpu, '%')] : [0, `CPU tranquila, ${num(cpu, '%')}.`, num(cpu, '%')]);
    if (isFinite(memP)) itens.push([memP >= 90 ? 2 : memP >= 80 ? 1 : 0, memP >= 80 ? `Memória em ${num(memP, '%')}. Pouca folga para o Kubernetes.` : `Memória com folga, ${num(memP, '%')} em uso.`, num(memP, '%')]);
    if (pen.length) itens.push([1, `${pen.length} alerta${pen.length > 1 ? 's' : ''} em observação (pending): ${pen[0].alertname}.`, 'pending']);
    if (isFinite(dP) && dP >= 85) itens.push([dP >= 90 ? 2 : 1, `Disco C: com ${num(dP, '%')} ocupado.`, num(dP, '%')]);
    const pods = U('pods'); if (isFinite(pods)) itens.push([0, `${pods} pods prontos no Kubernetes.`, String(pods)]);
    itens.sort((a, b) => b[0] - a[0]);
    $('.hl__leitura').innerHTML = itens.slice(0, 4).map(([s, t, n]) => `<li class="s${s}"><i></i><span>${esc(t)}</span><b class="mono">${esc(n)}</b></li>`).join('');
    const n2 = itens.filter((i) => i[0] === 2).length, n1 = itens.filter((i) => i[0] === 1).length; sevMax = n2 ? 2 : n1 ? 1 : 0;
    $('.hl__iaEst').textContent = n2 ? `${n2} ponto${n2 > 1 ? 's' : ''} de atenção` : 'tudo no ar';
    topo = itens.length ? itens[0][1] : '';
    const r0 = (x) => (isFinite(x) ? Math.round(x) : null);
    resumo = { cpu_pct: r0(cpu), memoria_pct: r0(memP), disco_pct: r0(dP), balcao_p95_ms: r0(p95), balcao_erros_pct: isFinite(er) ? +er.toFixed(1) : null, balcao_req_s: isFinite(U('rps')) ? +U('rps').toFixed(1) : null, pods_prontos: isFinite(pods) ? pods : null, alertas_disparando: [...new Set(fir.map((a) => a.alertname))], alertas_pendentes: [...new Set(pen.map((a) => a.alertname))], servicos_fora: fora };
    pintaPop();
    if (incAtivo || Date.now() < falaClaude) return;
    fala(n2 ? `Tem ${n2 === 1 ? 'uma coisa' : n2 + ' coisas'} pedindo atenção. Comecei a lista pelo mais grave.` : n1 ? 'Tudo no ar, com um ou outro ponto para acompanhar. Dá para treinar tranquilo.' : 'Tudo estável. Bom momento para o treino de hoje.', n2 ? 'alerta' : 'calmo');
    leituraClaude();
  }
  // leitura do Claude: no máximo uma a cada 10 min, e só com a página do Atlas aberta
  async function leituraClaude() {
    if (!claudeOk || abaAtual !== 'as' || incAtivo) return;
    let ult = 0; try { ult = +sessionStorage.getItem('hl_leit') || 0; } catch (e) { /* nada */ }
    if (Date.now() - ult < 600000) return;
    try { sessionStorage.setItem('hl_leit', String(Date.now())); } catch (e) { /* nada */ }
    orbe.estado('pensa');
    const r = await ia('leitura', resumo);
    if (r.texto && !incAtivo) { falaAtual = ''; await fala(r.texto); falaClaude = Date.now() + 120000; }
    else orbe.estado(sevMax === 2 ? 'alerta' : 'calmo');
  }

  // ---------- busca no Atlas (sem IA: glossário, aulas e incidentes) ----------
  const semAc = (s) => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');
  function busca(q) {
    const termos = semAc(q).split(/[^a-z0-9_.:-]+/).filter((t) => t.length > 1);
    if (!termos.length) return [];
    const pontos = (txt, peso) => { const t = semAc(txt); return termos.reduce((a, x) => a + (t.includes(x) ? peso : 0), 0); };
    const r = [];
    GLOSSARIO.forEach(([t, d]) => { const p = pontos(t, 6) + pontos(d, 1); if (p) r.push({ p: p + 2, tipo: 'palavra', t, d }); });
    C.exercicios.forEach((e) => { const p = pontos(e.titulo, 5) + pontos(e.conceito, 2) + pontos(e.objetivo, 2) + pontos((e.apr || []).join(' '), 1); if (p) r.push({ p, tipo: 'aula', t: e.titulo, d: e.objetivo, id: e.id, c: e.trilha }); });
    C.incidentes.forEach((i) => { const p = pontos(i.titulo, 4) + pontos(i.relato, 1) + pontos((i.aprende || []).join(' '), 1); if (p) r.push({ p, tipo: 'incidente', t: i.titulo, d: i.relato, id: i.id }); });
    return r.sort((a, b) => b.p - a.p).slice(0, 6);
  }
  $('.hl__perg').addEventListener('submit', (e) => {
    e.preventDefault(); const q = $('#hlPerg').value.trim(), out = $('.hl__resp'); if (!q) return;
    const r = busca(q); out.className = 'hl__resp on';
    out.innerHTML = r.length ? `<ul class="hl__busca">${r.map((x) => x.tipo === 'palavra'
      ? `<li><span class="mono">palavra</span><b>${esc(x.t)}</b><p>${esc(x.d)}</p></li>`
      : `<li><span class="mono">${x.tipo === 'aula' ? `aula · ${esc((C.trilhas.find((t) => t.id === x.c) || {}).curto || '')}` : 'incidente'}</span><button type="button" class="hl__link" ${x.tipo === 'aula' ? `data-abreaula="${x.id}"` : `data-projinc="${x.id}"`}>${esc(x.t)} →</button><p>${esc(x.d)}</p></li>`).join('')}</ul>`
      : `<p>Nada encontrado para “${esc(q)}”. Tente uma palavra só, como <i>p95</i>, <i>pod</i> ou <i>alerta</i>.</p>`;
  });

  // ---------- certificações ----------
  const cert = () => C.certificacoes.find((c) => c.id === st.cert) || C.certificacoes[0];
  const nivelQuiz = () => { const i = G.nivel().i; return i < 2 ? 'iniciante' : i < 4 ? 'intermediário' : 'avançado'; };
  function escolheDom(c, r) {
    if (st.quizAtual && st.quizAtual.d === hoje && st.quizAtual.cert === c.id) return st.quizAtual.dom;
    const s = st.quiz[c.id] || {};
    const w = c.dominios.map(([, p], i) => { const [a, t] = s[i] || [0, 0]; return p * (1.6 - (a + 1) / (t + 2)); });
    let x = r() * w.reduce((a, b) => a + b, 0); for (let i = 0; i < w.length; i++) { x -= w[i]; if (x <= 0) return i; } return 0;
  }
  function pintaCert() {
    const box = $('.hl__cert'); if (st.trilha !== 'certificacao' || nav().v !== 'curso') { box.innerHTML = ''; box.hidden = true; return; }
    box.hidden = false; const c = cert(), s = st.quiz[c.id] || {};
    const prov = [...new Set(C.certificacoes.map((x) => x.provedor))];
    box.innerHTML = `<label class="mono hl__certL"><span>Prova</span><select class="hl__sel mono" data-cfg="cert">${prov.map((p) => `<optgroup label="${esc(p)}">${C.certificacoes.filter((x) => x.provedor === p).map((x) => `<option value="${x.id}"${x.id === c.id ? ' selected' : ''}>${esc(x.nome)} · ${esc(x.prova)}</option>`).join('')}</optgroup>`).join('')}</select></label>
      <ul class="hl__dom">${c.dominios.map(([n, p], i) => { const [a, t] = s[i] || [0, 0]; return `<li class="${plano && plano.dom === i ? 'hoje' : ''}"><span>${esc(n)}</span><i style="--p:${p}"><b style="--a:${t ? a / t : 0}"></b></i><em class="mono">${p}%${t ? ` · ${Math.round(100 * a / t)}% certo` : ''}</em></li>`; }).join('')}</ul>
      <p class="hl__certP mono">pesos aproximados · <a href="${esc(c.link)}" target="_blank" rel="noopener">guia oficial ↗</a> · <a href="${esc(c.estudo.u)}" target="_blank" rel="noopener">${esc(c.estudo.r)} ↗</a></p>`;
  }

  // ---------- plano do dia ----------
  let plano = null;
  function escolheInc(r) {
    if (st.incPick && st.incPick.d === hoje) { const x = C.incidentes.find((i) => i.id === st.incPick.id); if (x) return x; }
    const fez = (id) => Object.values(st.feitos).some((l) => l.includes(id));
    const doNivel = C.incidentes.filter((i) => i.nivel === (st.nivelInc || 1) && (!i.requer || fez(i.requer))), pref = doNivel.filter((i) => i.trilhas.includes(st.trilha)), pool = pref.length ? pref : doNivel;
    return pool[(Math.floor(r() * pool.length) + (st.giroInc[hoje] || 0)) % pool.length];
  }
  // um comando na tela: Copiar sempre; se for de terminal, "Colar no terminal" (sem Enter: quem roda é você) e "entender o comando".
  // ssh STI@… <comando>: no terminal do Atlas você já está no servidor, então cola só o <comando>.
  function cmdHtml(c) {
    const ssh = /^ssh\s+\S+@\S+\s*(.*)$/.exec(c), dentro = ssh ? ssh[1].trim() : c, t = !!dentro && (ssh || ehTerminal(c));
    const nota = ssh && !dentro ? `<p class="hl__k mono hl__termNota">no terminal do ${NOME_IA} você já está no servidor: este pode pular</p>` : '';
    return `<div class="hl__cmd${t ? ' term' : ''}"><code>${esc(c)}</code>${t && vivo ? `<button type="button" class="hl__mini hl__cola" data-cola="${esc(dentro)}" title="Escreve no terminal do servidor; você confere e aperta Enter">Colar no terminal ›_</button>` : ''}<button type="button" class="hl__mini" data-copia="${esc(c)}">Copiar</button></div>${nota}${t ? `<button type="button" class="hl__link mono hl__entB" data-ent="${esc(dentro)}" aria-expanded="false">entender o comando</button>` : ''}`;
  }
  // um passo de exercício: o que fazer, o comando (com Copiar) e, escondido atrás de "por quê?", como funciona
  function passoEx(p, i) {
    if (typeof p === 'string') return `<li>${ehCmd(p) ? `<code>${esc(p)}</code>` : esc(p)}</li>`;
    return `<li><span>${esc(p.f)}</span>${p.c ? cmdHtml(p.c) : ''}
      <span class="hl__pAc">${p.p ? '<button type="button" class="hl__link mono" data-pq aria-expanded="false">por quê?</button>' : ''}<button type="button" class="hl__link mono" data-duv="${i}" aria-expanded="false">travei aqui</button></span>
      ${p.p ? `<p class="hl__pq" hidden>${esc(p.p)}</p>` : ''}<div class="hl__trav" hidden></div></li>`;
  }
  // "travei aqui" sem IA: o que costuma dar errado neste passo, na ordem de quem já travou
  function travei(e, i) {
    const p = e.passos[i] || {}, c = p.c || '', d = [];
    if (/^ssh /.test(c) || /ssh STI@/.test(p.f || '')) d.push('Se o terminal do Atlas (›_) estiver aberto, você já está no servidor: pule o ssh e rode só o comando.');
    if (/^kubectl/.test(c)) d.push('Rode no terminal do servidor (›_). Se der "not found", confira o -n balcao (a pasta do laboratório) e o nome exato, com Tab para completar.');
    if (/^(sum|rate|count|topk|histogram|100|1000|max|\(|up|time|ALERTS|kube_|container_|windows_|balcao_|probe_|mongodb_|prometheus_)/.test(c)) d.push('Isso é uma consulta PromQL: cole no Prometheus (aba Query) e aperte Execute. Vazio quer dizer filtro errado: tire um rótulo de cada vez até aparecer.');
    if (/^\{/.test(c)) d.push('Isso é LogQL: Grafana › Explore, escolha a fonte Loki e o modo Code. Sem linhas? Aumente o período no topo (Last 1 hour).');
    if (/^terraform/.test(c)) d.push('Rode na pasta certa (cd …\\lab\\terraform\\…). "No configuration files" quer dizer pasta errada; "init required" quer dizer que falta terraform init.');
    if (/^(Get-|Set-|Select-|New-|Invoke-|\$|\(Get)/.test(c)) d.push('Comando de PowerShell: no terminal do Atlas, confira se o botão do topo está em PowerShell e não em cmd.');
    if (!c) d.push('Este passo é de tela ou de escrita: siga o caminho de menus do texto, com calma, uma tela por vez.');
    (e.erros || []).forEach((x) => d.push(x));
    return `<b class="mono">o que costuma travar aqui</b><ul>${d.map((x) => `<li>${esc(x)}</li>`).join('')}</ul>${p.p ? `<p><b>Por que este passo:</b> ${esc(p.p)}</p>` : ''}<p class="mono hl__k">ainda travado? compare com “você deve ver” e “ver a resposta”, no fim da atividade</p>`;
  }
  // ---------- cursos (padrão de curso: formação → curso → módulos → aula com 5 atividades) ----------
  const ATIV = ['Explicação', 'Faça como eu fiz', 'Desafio', 'Para saber mais', 'Exercício', 'O que aprendemos'];
  const A_DES = 2, A_MC = 4, A_FIM = 5;
  const dzFeito = (e) => ['ok', 'auto'].includes(((st.dz = st.dz || {})[e.id] || {}).s);
  function dzMarca(id, s) { const z = (st.dz = st.dz || {})[id] = Object.assign((st.dz || {})[id] || {}, { s }); if (s === 'ok' || s === 'auto') marcaAtiv(id, A_DES); salva(); return z; }
  const maisDias = (d, n) => { const x = new Date(d + 'T12:00:00'); x.setDate(x.getDate() + n); return diaDe(x); };
  const feitosTodos = () => new Set(Object.values(st.feitos).flat());
  const cursos = () => (C.formacao ? C.formacao.ordem : C.trilhas.map((t) => t.id).filter((x) => x !== 'certificacao')).map((id) => C.trilhas.find((t) => t.id === id)).filter(Boolean);
  const aulasDe = (c) => C.exercicios.filter((e) => e.trilha === c).sort((a, b) => a.nivel - b.nivel);
  const horas = (min) => (min >= 60 ? `${(min / 60).toFixed(1).replace('.0', '').replace('.', ',')} h` : `${min} min`);
  const projetosDe = (c) => C.incidentes.filter((i) => c === 'incidentes' || (i.trilhas || []).includes(c));
  const proxAula = (c) => { const f = feitosTodos(); return aulasDe(c).find((e) => !f.has(e.id)); };
  const nav = () => (st.nav = st.nav || { v: 'catalogo' });
  function irPara(n) { st.nav = n; if (n.c && n.c !== st.trilha && n.c !== 'certificacao') st.trilha = n.c; if (n.c === 'certificacao') st.trilha = 'certificacao'; salva(); monta(); const v = $('.hl__vistas'); if (v) v.scrollTop = 0; }
  function abreAula(id) { const e = C.exercicios.find((x) => x.id === id); if (!e) return; vista('treinos'); irPara({ v: 'aula', c: e.trilha, id, a: 0 }); }
  // embaralha as alternativas de um jeito fixo por aula (todo mundo vê a mesma ordem)
  const ordemMc = (e) => e.mc.alts.map((x, i) => [rng(hash(e.id + i))(), i]).sort((p, q) => p[0] - q[0]).map((p) => p[1]);
  const ativFeitas = (id) => (st.ativ = st.ativ || {})[id] || [];
  function marcaAtiv(id, i) { const l = (st.ativ = st.ativ || {})[id] = ativFeitas(id); if (!l.includes(i)) { l.push(i); salva(); } }
  const mcOk = (e) => { const r = (st.mc || {})[e.id] || []; return r.some((i) => e.mc.alts[i][1]); };

  function pintaCurso() {
    const box = $('.hl__curso'), n = nav(), f = feitosTodos();
    const certOn = n.c === 'certificacao' && n.v === 'curso';
    $('.hl__cert').hidden = !certOn; $('.hl__quiz').hidden = !certOn;
    if (n.v === 'aula') { const e = C.exercicios.find((x) => x.id === n.id); if (e) { box.innerHTML = htmlAula(e, n.a || 0); return; } n.v = 'curso'; }
    if (n.v === 'curso' && n.c) { box.innerHTML = htmlCurso(n.c); return; }
    const cs = cursos(), todas = cs.flatMap((c) => aulasDe(c.id)), ok = todas.filter((e) => f.has(e.id)).length;
    const atual = cs.find((c) => proxAula(c.id)) , px = atual && proxAula(atual.id);
    box.innerHTML = `<div class="hl__cab mono"><b>Cursos</b> ${esc(C.formacao ? C.formacao.nome : 'Formação')}</div>
      <div class="hl__formC">
        <p class="hl__formD">${esc(C.formacao ? C.formacao.desc : '')}</p>
        <div class="hl__barraC"><i style="--p:${todas.length ? ok / todas.length : 0}"></i></div>
        <p class="mono hl__k">${ok} de ${todas.length} aulas · ${Math.round(100 * ok / Math.max(1, todas.length))}% · carga total ≈ ${horas(todas.reduce((a, e) => a + e.min, 0))}</p>
        ${px ? `<button type="button" class="hl__btn2" data-abreaula="${px.id}">${ok ? 'Continuar' : 'Começar'}: ${esc(atual.curto)} · ${esc(px.titulo)} →</button>` : '<p><b>Formação concluída.</b> Os certificados estão em cada curso.</p>'}
      </div>
      <ol class="hl__cursos">${cs.map((c, i) => { const l = aulasDe(c.id), k = l.filter((e) => f.has(e.id)).length, fim = k === l.length;
        return `<li><button type="button" data-curso="${c.id}" class="${fim ? 'fim' : k ? 'meio' : ''}"><span class="mono hl__cN">${dois(i + 1)}</span><span class="hl__cT"><b>${esc(c.nome)}</b><span>${esc(c.desc)}</span></span><span class="hl__cP"><i style="--p:${k / l.length}"></i><em class="mono">${fim ? 'concluído ✓' : `${k}/${l.length} aulas · ${horas(l.reduce((a, e) => a + e.min, 0))}`}</em></span></button></li>`; }).join('')}
        <li><button type="button" data-curso="certificacao" class="hl__cExtra"><span class="mono hl__cN">+</span><span class="hl__cT"><b>Preparatório para certificações</b><span>AWS, Azure, Google Cloud, Kubernetes e Terraform: o que cai em cada prova e onde estudar</span></span><span class="hl__cP"><em class="mono">extra</em></span></button></li></ol>`;
  }
  function htmlCurso(id) {
    const voltar = '<button type="button" class="hl__link mono" data-nav="catalogo">← todos os cursos</button>';
    if (id === 'certificacao') return `${voltar}<h3 class="hl__cH">Preparatório para certificações</h3><p class="hl__formD">Escolha a prova: os domínios mostram quanto cada assunto pesa. Estude pelo guia oficial e pelas questões de exemplo de cada provedor; as aulas dos cursos daqui cobrem a parte prática.</p>`;
    const t = C.trilhas.find((x) => x.id === id), cs = cursos(), l = aulasDe(id), f = feitosTodos(), k = l.filter((e) => f.has(e.id)).length, px = proxAula(id);
    const mods = [1, 2, 3, 4, 5].map((nv) => { const a = l.filter((e) => e.nivel === nv); if (!a.length) return '';
      return `<li class="hl__mod"><p class="mono hl__modT">Módulo ${nv} · ${esc(NIVEIS_EX[nv])}<em>${a.filter((e) => f.has(e.id)).length}/${a.length}</em></p><ol>${a.map((e, j) => `<li><button type="button" data-abreaula="${e.id}" class="${f.has(e.id) ? 'feito' : px && px.id === e.id ? 'agora' : ''}"><span class="hl__chk" aria-hidden="true"></span><span class="mono">${nv}.${j + 1}</span><b>${esc(e.titulo)}</b><em class="mono">${e.min} min</em></button></li>`).join('')}</ol></li>`; }).join('');
    const pj = projetosDe(id);
    return `${voltar}
      <p class="mono hl__k">curso ${cs.findIndex((c) => c.id === id) + 1} de ${cs.length}</p>
      <h3 class="hl__cH">${esc(t.nome)}</h3>
      ${t.meta ? `<p class="hl__formD"><b>Ao final do curso:</b> ${esc(t.meta)}</p>` : ''}
      <div class="hl__barraC"><i style="--p:${k / l.length}"></i></div>
      <p class="mono hl__k">${k} de ${l.length} aulas · ${Math.round(100 * k / l.length)}% · ≈ ${horas(l.reduce((a, e) => a + e.min, 0))}</p>
      <div class="hl__cAc">${px ? `<button type="button" class="hl__btn2" data-abreaula="${px.id}">${k ? 'Continuar' : 'Começar'} · ${esc(px.titulo)} →</button>` : `<button type="button" class="hl__btn2" data-certif="${id}">Ver certificado</button>`}</div>
      <ol class="hl__mods">${mods}</ol>
      ${pj.length ? `<div class="hl__proj"><p class="mono hl__modT">Projeto final · incidente de verdade no laboratório</p><p class="hl__k">Uma falha real no Balcão, com prazo. Você investiga com o que aprendeu e corrige. Se travar, o modo guiado mostra um passo por vez.</p><ul>${pj.map((i) => `<li><button type="button" data-projinc="${i.id}"><b>${esc(i.titulo)}</b><span class="mono">${esc(NIVEIS_INC[i.nivel])} · até ${i.min} min${st.hist.some((x) => x.id === i.id && x.res === 'sozinho') ? ' · resolvido ✓' : ''}</span></button></li>`).join('')}</ul></div>` : ''}`;
  }
  function htmlAula(e, a) {
    const t = C.trilhas.find((x) => x.id === e.trilha), l = aulasDe(e.trilha), idx = l.indexOf(e), feita = feitosTodos().has(e.id), af = ativFeitas(e.id);
    const tab = ATIV.map((nm, i) => `<button type="button" data-ativ="${i}" class="${i === a ? 'on' : ''}${af.includes(i) || (i === A_MC && mcOk(e)) || (i === A_DES && dzFeito(e)) ? ' ok' : ''}"><span class="mono">${i + 1}</span>${nm}</button>`).join('');
    let corpo = '';
    if (a === 0) {
      const glos = GLOSSARIO.filter(([g]) => semAc(e.conceito + ' ' + e.objetivo).includes(semAc(g.split(' ')[0])));
      corpo = `<p class="hl__aLead">${esc(e.objetivo)}</p><div class="hl__conc"><b class="mono">o conceito</b><p>${esc(e.conceito)}</p></div>
        ${glos.length ? `<div class="hl__aGlos"><b class="mono">palavras desta aula</b><dl>${glos.map(([g, d]) => `<dt>${g}</dt><dd>${d}</dd>`).join('')}</dl></div>` : ''}
        <p class="hl__k mono">na próxima atividade você faz isso no laboratório, passo a passo</p>`;
    } else if (a === 1) {
      corpo = `<p class="hl__aLead">Faça no laboratório, na ordem. Copie o comando, rode e compare com o que deve aparecer. Travou num passo? Clique em “travei aqui”.</p>
        <ol class="hl__exPassos">${e.passos.map(passoEx).join('')}</ol>
        ${e.veja ? `<p class="hl__veja"><b class="mono">você deve ver</b>${esc(e.veja)}</p>` : ''}
        ${e.erros ? `<details class="hl__det"><summary class="mono">erros comuns</summary><ul>${e.erros.map((x) => `<li>${esc(x)}</li>`).join('')}</ul></details>` : ''}
        ${e.resposta ? `<details class="hl__det"><summary class="mono">ver a resposta</summary><p>${esc(e.resposta)}</p></details>` : ''}
        <div class="hl__exAc">
          ${e.check ? `<form class="hl__check"><label class="mono">desafio no laboratório · ${esc(e.check.pergunta)}</label><span><input inputmode="decimal" autocomplete="off" ${vivo ? '' : 'disabled placeholder="só ao vivo"'}><button type="submit" class="hl__mini" ${vivo ? '' : 'disabled'}>Conferir</button></span><em class="res mono"></em></form>` : ''}
          <span class="hl__exBt">${e.abrir ? `<a class="hl__mini" href="${url(e.abrir.p, e.abrir.c)}" target="_blank" rel="noopener">Abrir ${esc(e.abrir.r)} ↗</a>` : ''}</span>
        </div>`;
    } else if (a === A_DES) {
      corpo = htmlDesafio(e);
    } else if (a === 3) {
      const docs = [...((C.docs || {})[e.ferramenta] || []), ...(e.trilha === 'incidentes' ? (C.docs || {}).sre || [] : [])];
      corpo = `${e.alem ? `<div class="hl__conc"><b class="mono">indo além</b><p>${esc(e.alem)}</p></div>` : ''}
        <p class="hl__aLead">${e.alem ? 'E para aprofundar' : 'Para aprofundar'}, a documentação oficial (é lá que os profissionais tiram dúvida):</p>
        <ul class="hl__docs">${docs.map(([r, u]) => `<li><a href="${esc(u)}" target="_blank" rel="noopener">${esc(r)} ↗</a></li>`).join('')}</ul>
        ${(e.links || []).length ? `<ul class="hl__docs">${e.links.map((x) => `<li><a href="${esc(x.u)}" target="_blank" rel="noopener">${esc(x.r)} ↗</a></li>`).join('')}</ul>` : ''}`;
    } else if (a === A_MC) {
      const r = (st.mc || {})[e.id] || [], ok = mcOk(e), ult = r[r.length - 1];
      corpo = `<p class="hl__qP">${esc(e.mc.p)}</p><div class="hl__qOp">${ordemMc(e).map((i, j) => { const x = e.mc.alts[i], tent = r.includes(i);
          return `<button type="button" data-mc="${i}" class="${tent ? (x[1] ? 'certa' : 'errada') : ok ? 'apaga' : ''}"${ok || tent ? ' disabled' : ''}><b class="mono">${'ABCD'[j]}</b><span>${esc(x[0])}</span></button>`; }).join('')}</div>
        ${ult !== undefined ? `<p class="hl__qEx ${e.mc.alts[ult][1] ? 'ok' : 'nao'}"><b class="mono">${e.mc.alts[ult][1] ? 'certo' : 'ainda não'}</b>${esc(e.mc.alts[ult][2])}${e.mc.alts[ult][1] ? '' : ' Tente outra alternativa.'}</p>` : '<p class="hl__k mono">escolha uma alternativa: cada uma tem um comentário explicando</p>'}`;
    } else {
      corpo = `<p class="hl__aLead">Nesta aula, você aprendeu:</p><ul class="hl__apr">${(e.apr || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul>
        ${feita ? '<p class="mono hl__k">aula concluída ✓</p>' : mcOk(e) && dzFeito(e) ? '' : `<p class="hl__k">Para concluir falta: ${[dzFeito(e) ? '' : 'o desafio (atividade 3)', mcOk(e) ? '' : 'acertar o exercício (atividade 5)'].filter(Boolean).join(' e ')}.</p>`}`;
    }
    const prev = a > 0 ? `<button type="button" class="hl__link mono" data-ativ="${a - 1}">← ${ATIV[a - 1]}</button>` : idx > 0 ? `<button type="button" class="hl__link mono" data-abreaula="${l[idx - 1].id}">← aula anterior</button>` : '<span></span>';
    const prox = a < A_FIM ? `<button type="button" class="hl__btn2" data-ativ="${a + 1}">${ATIV[a + 1]} →</button>`
      : feita ? (l[idx + 1] ? `<button type="button" class="hl__btn2" data-abreaula="${l[idx + 1].id}">Próxima aula →</button>` : `<button type="button" class="hl__btn2" data-certif="${e.trilha}">Curso concluído · ver certificado</button>`)
      : `<button type="button" class="hl__btn2" data-concluir="${e.id}"${mcOk(e) && dzFeito(e) ? '' : ' disabled'}>Concluir aula${l[idx + 1] ? ' e seguir' : ''} →</button>`;
    return `<p class="hl__trilha mono"><button type="button" class="hl__link mono" data-nav="catalogo">cursos</button> › <button type="button" class="hl__link mono" data-curso="${e.trilha}">${esc(t.nome)}</button></p>
      <p class="mono hl__k">módulo ${e.nivel} · ${esc(NIVEIS_EX[e.nivel])} · aula ${idx + 1} de ${l.length} · ${e.min} min · ${XP.ex[e.nivel]} xp</p>
      <h3 class="hl__cH"><span class="hl__ico">${ico(e.ferramenta)}</span>${esc(e.titulo)}${feita ? ' <em class="mono hl__ok">✓</em>' : ''}</h3>
      <nav class="hl__ativ mono" aria-label="Atividades da aula">${tab}</nav>
      <div class="hl__aCorpo hl__exi" data-id="${e.id}">${corpo}</div>
      <div class="hl__aNav">${prev}${prox}</div>`;
  }
  // desafio sem cola: o mesmo problema com outro alvo, sem o comando escrito
  function htmlDesafio(e) {
    const z = e.desafio, est = ((st.dz || {})[e.id]) || {}, feito = dzFeito(e), viu = !!est.viu;
    const sol = `<div class="hl__dzSol"><b class="mono">solução</b><code>${esc(z.sol)}</code><p>${esc(z.por)}</p></div>`;
    let como = '';
    if (z.tipo === 'rx') como = feito ? '<p class="hl__dzOk mono">conferido no terminal ✓</p>'
      : `<p class="hl__k">Escreva e rode o comando no terminal do ${NOME_IA}. Eu confiro sozinho quando ele tiver as partes certas.</p><div class="hl__incAc"><button type="button" class="hl__mini" data-term>Abrir o terminal ›_</button><span class="mono hl__k hl__espera"><span class="hl__ponto viva"></span>esperando o seu comando</span></div>`;
    else if (z.tipo === 'num') como = feito ? '<p class="hl__dzOk mono">conferido com o servidor ✓</p>'
      : `<form class="hl__check" data-alvo="desafio"><label class="mono">sua resposta (o número que a sua consulta deu)</label><span><input inputmode="decimal" autocomplete="off" ${vivo ? '' : 'disabled placeholder="só ao vivo"'}><button type="submit" class="hl__mini" ${vivo ? '' : 'disabled'}>Conferir</button></span><em class="res mono"></em></form>`;
    else como = feito ? `<p class="hl__dzOk mono">feito ✓</p>${est.txt ? `<p class="hl__dzTxt">${esc(est.txt)}</p>` : ''}${sol}`
      : viu ? `<p class="hl__dzTxt">${esc(est.txt || '')}</p>${sol}<p class="hl__k">Compare com o que você fez. Bateu no essencial?</p><div class="hl__incAc"><button type="button" class="hl__btn2" data-dz="auto">Fiz, bateu no essencial</button><button type="button" class="hl__link mono" data-dz="refaz">vou refazer</button></div>`
      : `<label class="mono hl__k" for="dz-${e.id}">escreva o que você fez (a consulta, os passos ou o texto)</label><textarea id="dz-${e.id}" class="hl__dzIn" rows="4" maxlength="2000">${esc(est.txt || '')}</textarea><div class="hl__incAc"><button type="button" class="hl__btn2" data-dz="compara">Comparar com a solução</button><span class="mono hl__k">a solução só abre depois que você escrever</span></div>`;
    return `<p class="hl__aLead">Agora sem cola: o mesmo problema da aula, com outro alvo. Volte à atividade 2 se precisar lembrar, mas escreva você.</p>
      <div class="hl__dz"><b class="mono">desafio</b><p>${esc(z.t)}</p></div>${como}
      ${z.tipo !== 'eu' && !feito ? (viu ? sol + '<p class="hl__k">Agora rode você mesmo, para eu conferir.</p>' : '<details class="hl__det" data-dzver><summary class="mono">travei de vez: ver a solução</summary><p class="hl__k">Tudo bem olhar. O desafio só conta quando você rodar e eu conferir.</p></details>') : ''}`;
  }
  // revisão espaçada: as aulas feitas voltam em 1, 3, 7, 14, 30 e 60 dias; errou, volta amanhã
  const INTERV = [1, 3, 7, 14, 30, 60];
  function agendaRev(id, ok) { const r = (st.rev = st.rev || {}), x = r[id] || { b: -1 }; x.b = ok ? Math.min(INTERV.length - 1, x.b + 1) : 0; x.p = maisDias(hoje, INTERV[x.b]); r[id] = x; }
  function pintaRevisao() {
    const box = $('.hl__revisao'); if (!box) return;
    const f = [...feitosTodos()].filter((id) => C.exercicios.some((e) => e.id === id && e.mc)), r = (st.rev = st.rev || {});
    f.forEach((id) => { if (!r[id]) r[id] = { b: -1, p: hoje }; });
    if (!st.revHoje || st.revHoje.d !== hoje) {
      const vence = f.filter((id) => r[id].p <= hoje && !(st.feitos[hoje] || []).includes(id)).sort((a, b) => (r[a].p < r[b].p ? -1 : 1)).slice(0, 3);
      st.revHoje = { d: hoje, ids: vence, i: 0, r: [] };
    }
    const q = st.revHoje; if (!q.ids.length) { box.innerHTML = ''; return; }
    const cab = `<div class="hl__cab mono" style="margin:0 0 6px"><b>Revisão do dia</b><div class="hl__dir"><span>${Math.min(q.i + 1, q.ids.length)} de ${q.ids.length} · aulas que você já fez</span></div></div>`;
    if (q.i >= q.ids.length) { const a = q.r.filter((x) => x.ok).length; box.innerHTML = cab + `<p class="hl__revFim">Revisão de hoje feita: ${a} de ${q.ids.length} de primeira. ${a === q.ids.length ? 'Isso está firme.' : 'As que errou voltam amanhã.'}</p>`; return; }
    const e = C.exercicios.find((x) => x.id === q.ids[q.i]), resp = q.r[q.i], ord = e.mc.alts.map((x, i) => [rng(hash(e.id + hoje + i))(), i]).sort((p1, p2) => p1[0] - p2[0]).map((p1) => p1[1]);
    box.innerHTML = cab + `<p class="mono hl__k">de: ${esc(e.titulo)}</p><p class="hl__qP">${esc(e.mc.p)}</p><div class="hl__qOp">${ord.map((i, j) => { const x = e.mc.alts[i];
        return `<button type="button" data-rv="${i}" class="${resp ? (x[1] ? 'certa' : i === resp.i ? 'errada' : 'apaga') : ''}"${resp ? ' disabled' : ''}><b class="mono">${'ABCD'[j]}</b><span>${esc(x[0])}</span></button>`; }).join('')}</div>
      ${resp ? `<p class="hl__qEx ${resp.ok ? 'ok' : 'nao'}"><b class="mono">${resp.ok ? 'certo' : 'não foi dessa vez'}</b>${esc(e.mc.alts[resp.i][2])}${resp.ok ? '' : ` A certa: ${esc(e.mc.alts.find((x) => x[1])[0])}`}</p><div class="hl__incAc"><button type="button" class="hl__btn2" data-rv="prox">${q.i + 1 < q.ids.length ? 'Próxima →' : 'Terminar'}</button>${resp.ok ? '' : `<button type="button" class="hl__link mono" data-abreaula="${e.id}">rever a aula</button>`}</div>` : ''}`;
  }
  function certificado(id) {
    const t = C.trilhas.find((x) => x.id === id), l = aulasDe(id), f = feitosTodos();
    if (!t || l.some((e) => !f.has(e.id))) return;
    const quando = Object.entries(st.feitos).filter(([, v]) => v.some((x) => l.some((e) => e.id === x))).map(([d]) => d).sort().pop() || hoje;
    const w = window.open('', '_blank'); if (!w) return;
    w.document.write(`<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Certificado · ${esc(t.nome)}</title>
      <style>@page{size:A4 landscape;margin:0}body{margin:0;font:16px/1.5 system-ui,sans-serif;color:#111;background:#fff}main{box-sizing:border-box;width:297mm;height:210mm;padding:22mm 26mm;display:flex;flex-direction:column;justify-content:space-between;border:10mm solid #111}
      small{letter-spacing:.2em;text-transform:uppercase;font-size:11px}h1{font-size:44px;margin:8mm 0 2mm;letter-spacing:-.02em}h2{font-size:26px;margin:0}p{max-width:190mm;font-size:15px}[contenteditable]{outline:none;border-bottom:1px dashed #999}footer{display:flex;justify-content:space-between;font-size:12px}@media print{[contenteditable]{border:0}.dica{display:none}}</style>
      <main><div><small>Homelab · ${esc(C.formacao ? C.formacao.nome : 'Formação')}</small><h1>Certificado de conclusão</h1><p>Certificamos que</p><h2 contenteditable="true">${esc(st.nome || 'Seu nome')}</h2>
      <p>concluiu o curso <b>${esc(t.nome)}</b>, com ${l.length} aulas práticas feitas num laboratório real (Kubernetes, Prometheus, Grafana e Loki operando o Balcão), carga horária de ${horas(l.reduce((a, e) => a + e.min, 0))}.</p></div>
      <footer><span>Concluído em ${quando.split('-').reverse().join('/')}</span><span>${esc(t.meta || '')}</span></footer><p class="dica">Clique no nome para corrigir · Ctrl+P salva em PDF</p></main></html>`);
    w.document.close();
  }
  function copia(txt, bt) {
    const ok = () => { const t0 = bt.textContent; bt.textContent = 'Copiado ✓'; setTimeout(() => { bt.textContent = t0; }, 1400); };
    if (navigator.clipboard && window.isSecureContext) { navigator.clipboard.writeText(txt).then(ok, () => {}); return; }
    const t = document.createElement('textarea'); t.value = txt; t.setAttribute('readonly', ''); t.style.cssText = 'position:fixed;left:-9999px;top:0';
    document.body.appendChild(t); t.select(); try { if (document.execCommand('copy')) ok(); } catch (e) { /* nada */ } t.remove();
  }
  function monta() {
    const r = rng(hash(`${hoje}|${st.trilha}|${st.tempo}|${st.cert}|${st.giro[hoje] || 0}`));
    const mist = (a) => a.map((x) => [r(), x]).sort((p, q) => p[0] - q[0]).map((p) => p[1]);
    const ativoDef = st.ativo && C.incidentes.find((x) => x.id === st.ativo.id);
    const inc = ativoDef || escolheInc(rng(hash(`${hoje}|inc|${st.trilha}`)));
    let ex = [], comInc = st.tempo >= 30, quiz = null, dom = null, resta = st.tempo;
    if (st.trilha === 'certificacao') {
      const c = cert(); dom = escolheDom(c, r); quiz = { c, dom }; resta -= 10;
      const pr = c.pratica.map((id) => C.exercicios.find((e) => e.id === id)).filter(Boolean);
      comInc = st.tempo >= 45 && pr.length > 0; if (!claudeOk) { quiz = null; resta += 10; } if (comInc) resta -= inc.min;
      const [dn, dp] = c.dominios[dom];
      ex.push({ id: `est-${c.id}-${dom}`, titulo: `Estudo: ${dn}`, min: Math.min(20, Math.max(5, resta)), nivel: 1, ferramenta: c.ico, objetivo: `“${dn}” vale cerca de ${dp}% da prova ${c.prova}. Hoje o foco é ele.`, passos: ['Abra o guia oficial da prova e leia os tópicos desse domínio.', `Faça um módulo desse domínio (${c.estudo.r}), sem pular os exemplos.`, 'Anote 3 termos que você não saberia explicar e procure no campo “Busque no Atlas” ou na documentação oficial.'], links: [{ r: 'Guia oficial', u: c.link }, { r: c.estudo.r, u: c.estudo.u }] });
      resta -= ex[0].min;
      for (const e of mist(pr)) { if (e.min <= resta) { ex.push(e); resta -= e.min; } }
    } else {
      // a trilha é uma sequência: do nível 1 ao 5, na ordem do arquivo. O plano pega os próximos que faltam
      // (o que foi feito hoje continua na lista) e, se sobrar tempo, traz de volta um já feito em outro dia, para fixar.
      if (comInc) resta -= inc.min;
      const antes = new Set(Object.entries(st.feitos).filter(([d]) => d !== hoje).flatMap(([, l]) => l));
      const daTrilha = C.exercicios.filter((e) => e.trilha === st.trilha), pend = daTrilha.filter((e) => !antes.has(e.id)), g = (st.giro[hoje] || 0) % Math.max(1, pend.length);
      const foco = st.foco && st.foco.d === hoje && st.foco.t === st.trilha ? daTrilha.find((e) => e.id === st.foco.id) : null;
      const fila = pend.length ? [...pend.slice(g), ...pend.slice(0, g)] : mist(daTrilha);
      if (foco) { ex.push(foco); resta -= foco.min; }
      for (const e of fila) { if (ex.includes(e)) continue; if (e.min > resta && ex.length) break; ex.push(e); resta -= e.min; }
      const rev = pend.length ? daTrilha.filter((e) => antes.has(e.id) && !ex.includes(e) && e.min <= resta) : [];
      if (rev.length) ex.push({ ...rev[Math.floor(r() * rev.length)], revisao: true });
    }
    plano = { ex, inc, comInc, quiz, dom };
    el.querySelectorAll('.hl__seg[data-cfg] button').forEach((b) => b.classList.toggle('on', String(st[b.parentElement.dataset.cfg]) === b.dataset.v));
    pintaCurso(); pintaCert(); pintaQuiz(); pintaRevisao(); progresso(); cartaoInc();
  }
  function itensPlano() {
    const feitos = st.feitos[hoje] || [], l = plano.ex.map((e) => feitos.includes(e.id));
    if (plano.quiz) l.push(!!st.quizFeito[hoje]);
    if (plano.comInc) l.push(st.hist.some((x) => x.d === hoje));
    return l;
  }
  function progresso() {
    const l = itensPlano(), ok = l.filter(Boolean).length, tot = plano.ex.reduce((a, e) => a + e.min, 0) + (plano.quiz ? 10 : 0) + (plano.comInc ? plano.inc.min : 0);
    $('.hl__progT').innerHTML = `<b>${ok}</b> de ${l.length} · ≈ ${tot} min`;
    $('.hl__prog i b').style.transform = `scaleX(${l.length ? ok / l.length : 0})`;
    if (l.length && ok === l.length && !st.missao[hoje]) {
      st.missao[hoje] = 1; const seq = G.sequencia();
      G.ganha(XP.missao + Math.min(XP.seqMax, XP.seqDia * seq), `missão do dia${seq > 1 ? ` · ${seq} dias seguidos` : ''}`); G.conquista('missao');
      fala('Plano de hoje completo. Isso é o que faz diferença: um pouco todo dia.');
    }
    G.confereSequencia(); pintaPerfil();
  }
  function marcaFeito(id, sim) {
    const l = st.feitos[hoje] = st.feitos[hoje] || [], i = l.indexOf(id);
    if (sim && i < 0) l.push(id); if (!sim && i >= 0) l.splice(i, 1); salva();
    const xe = st.xpEx[hoje] = st.xpEx[hoje] || [];
    if (sim && !(st.rev || {})[id]) agendaRev(id, true);
    if (sim && !xe.includes(id)) { const e = C.exercicios.find((x) => x.id === id); xe.push(id); G.ganha(XP.ex[(e && e.nivel) || 1], e ? `aula: ${e.titulo}` : 'aula'); G.conquista('primeiro'); }
    progresso();
    if (sim) { const e = C.exercicios.find((x) => x.id === id), l2 = e ? aulasDe(e.trilha) : [], fimC = l2.length && l2.every((x) => feitosTodos().has(x.id));
      fala(fimC ? 'Curso concluído. O certificado está pronto na página do curso.' : 'Aula concluída. A próxima já está aberta.'); }
  }
  el.addEventListener('click', (e) => {
    const sg = e.target.closest('.hl__seg[data-cfg] button');
    if (sg) {
      const k = sg.parentElement.dataset.cfg; if (k === 'nivelInc' && incAtivo) return;
      if (k === 'nivelInc') st.incPick = null; st[k] = k === 'tempo' || k === 'nivelInc' ? +sg.dataset.v : sg.dataset.v; confirma = false; salva(); monta(); return;
    }
    const nv = e.target.closest('[data-nav]'); if (nv) { irPara({ v: nv.dataset.nav }); return; }
    const cu = e.target.closest('[data-curso]'); if (cu) { vista('treinos'); irPara({ v: 'curso', c: cu.dataset.curso }); return; }
    const au = e.target.closest('[data-abreaula]'); if (au) { abreAula(au.dataset.abreaula); return; }
    const at = e.target.closest('[data-ativ]');
    if (at) { const n = nav(); if (n.v === 'aula') { if (n.a !== A_MC && n.a !== A_DES && +at.dataset.ativ > n.a) marcaAtiv(n.id, n.a); n.a = +at.dataset.ativ; if (n.a === A_FIM) marcaAtiv(n.id, A_FIM); salva(); pintaCurso(); $('.hl__vistas').scrollTop = 0; } return; }
    const mc = e.target.closest('[data-mc]');
    if (mc) { const n = nav(), ex = C.exercicios.find((x) => x.id === n.id); if (!ex) return; const r = (st.mc = st.mc || {})[ex.id] = (st.mc[ex.id] || []); const i = +mc.dataset.mc;
      if (!r.includes(i)) { r.push(i); if (ex.mc.alts[i][1]) { marcaAtiv(ex.id, A_MC); if (r.length === 1) { G.ganha(XP.mira, 'certo de primeira'); G.conquista('mira'); } } salva(); pintaCurso(); } return; }
    const co = e.target.closest('[data-concluir]');
    if (co) { const id = co.dataset.concluir, ex = C.exercicios.find((x) => x.id === id); if (!ex || !mcOk(ex) || !dzFeito(ex)) return; marcaFeito(id, true); const l = aulasDe(ex.trilha), px = l[l.indexOf(ex) + 1];
      if (px) abreAula(px.id); else irPara({ v: 'curso', c: ex.trilha }); return; }
    const dzb = e.target.closest('[data-dz]');
    if (dzb) { const id = nav().id, ex = C.exercicios.find((x) => x.id === id); if (!ex) return; const z = (st.dz = st.dz || {})[id] = st.dz[id] || {};
      if (dzb.dataset.dz === 'compara') { const t = (el.querySelector('.hl__dzIn') || {}).value || ''; if (t.trim().length < 15) { dzb.textContent = 'Escreva um pouco mais antes'; setTimeout(() => { dzb.textContent = 'Comparar com a solução'; }, 1600); return; } z.txt = t.trim(); z.viu = true; }
      else if (dzb.dataset.dz === 'auto') { dzMarca(id, 'auto'); G.ganha(XP.mira, 'desafio feito'); }
      else if (dzb.dataset.dz === 'refaz') { z.viu = false; }
      salva(); pintaCurso(); return; }
    const rv = e.target.closest('[data-rv]');
    if (rv) { const q = st.revHoje; if (!q) return; if (rv.dataset.rv === 'prox') { q.i++; salva(); pintaRevisao(); return; }
      if (q.r[q.i]) return; const ex = C.exercicios.find((x) => x.id === q.ids[q.i]), i = +rv.dataset.rv, ok = !!ex.mc.alts[i][1];
      q.r[q.i] = { i, ok }; agendaRev(ex.id, ok); if (ok) G.ganha(XP.quizCerta || 5, 'revisão certa'); salva(); pintaRevisao(); return; }
    const ce = e.target.closest('[data-certif]'); if (ce) { certificado(ce.dataset.certif); return; }
    const pj = e.target.closest('[data-projinc]');
    if (pj) { if (!incAtivo) { st.incPick = { d: hoje, id: pj.dataset.projinc }; const i = C.incidentes.find((x) => x.id === pj.dataset.projinc); if (i) st.nivelInc = i.nivel; salva(); monta(); } vista('incidentes'); return; }
    const pq = e.target.closest('[data-pq]');
    if (pq) { const p = pq.closest('li').querySelector('.hl__pq'), abre = p.hidden; p.hidden = !abre; pq.setAttribute('aria-expanded', String(abre)); pq.textContent = abre ? 'fechar' : 'por quê?'; return; }
    const du = e.target.closest('[data-duv]');
    if (du) { const li = du.closest('li'), box = li.querySelector('.hl__trav'), ex = C.exercicios.find((x) => x.id === nav().id); if (!box || !ex) return; const abre = box.hidden; if (abre) box.innerHTML = travei(ex, +du.dataset.duv); box.hidden = !abre; du.setAttribute('aria-expanded', String(abre)); du.textContent = abre ? 'fechar ajuda' : 'travei aqui'; return; }
    const qz = e.target.closest('[data-q]'); if (qz) { acaoQuiz(qz.dataset.q, qz); return; }
    const a = e.target.closest('[data-a]'); if (a) acaoInc(a.dataset.a, a);
  });
  el.addEventListener('toggle', (e) => { const d = e.target.closest && e.target.closest('[data-dzver]'); if (d && d.open) { const id = nav().id; const z = (st.dz = st.dz || {})[id] = st.dz[id] || {}; z.viu = true; salva(); pintaCurso(); } }, true);
  el.addEventListener('change', (e) => {
    const s = e.target.closest('select[data-cfg]'); if (s) { st[s.dataset.cfg] = s.value; salva(); monta(); return; }
    if (e.target.name === 'causa' && incAtivo && !incAtivo.fimRes) { incAtivo.causa = +e.target.value; if (st.ativo) { st.ativo.causa = incAtivo.causa; salva(); } }
  });
  // conferir a resposta contra o valor real, agora
  const tent = {};
  el.addEventListener('submit', async (e) => {
    const f = e.target.closest('.hl__check'); if (!f) return; e.preventDefault();
    const li = f.closest('.hl__exi'), ex0 = C.exercicios.find((x) => x.id === li.dataset.id), des = f.dataset.alvo === 'desafio', res = f.querySelector('.res'), resp = parseFloat(f.querySelector('input').value.replace(',', '.'));
    const ex = des ? { id: 'dz-' + ex0.id, check: ex0.desafio.check } : ex0;
    if (!isFinite(resp)) { res.textContent = 'Digite um número.'; return; }
    res.className = 'res mono'; res.textContent = `${NOME_IA} conferindo…`; orbe.estado('pensa');
    try {
      const r = await fonte.agora({ x: { e: ex.check.q, loki: ex.check.fonte === 'loki' } }), real = um(r.v.x), tol = ex.check.rel ? ex.check.tol * Math.abs(real) : ex.check.tol;
      if (!isFinite(real)) throw new Error('sem dado');
      const ok = Math.abs(resp - real) <= tol + 1e-9; tent[ex.id] = (tent[ex.id] || 0) + 1;
      res.classList.add(ok ? 'ok' : 'nao');
      if (des) { res.textContent = ok ? `Certo, sem cola. Eu li ${num(real)} agora.` : tent[ex.id] >= 3 ? 'Ainda não. Releia o enunciado: o filtro, a janela e a unidade. Se travou de vez, veja a solução abaixo.' : 'Ainda não. Confira o filtro, a janela e a unidade, e tente de novo.'; if (ok) { dzMarca(ex0.id, 'ok'); G.ganha(XP.mira, 'desafio sem cola'); setTimeout(pintaCurso, 900); } orbe.estado('calmo'); return; }
      res.textContent = ok ? `Certo. Eu li ${num(real)} agora.` : tent[ex.id] >= 2 ? `Ainda não. O valor agora é ${num(real)}. Veja onde a conta mudou.` : 'Ainda não. Confira o filtro e tente de novo.';
      if (ok && tent[ex.id] === 1) { G.ganha(XP.mira, 'certo de primeira'); G.conquista('mira'); }
      if (ok) marcaAtiv(ex0.id, 1);
    } catch (err) { res.textContent = `Não consegui ler o ${ex.check.fonte === 'loki' ? 'Loki' : 'Prometheus'} agora. Tente de novo.`; }
    orbe.estado(sevMax === 2 ? 'alerta' : 'calmo');
  });

  // ---------- quiz da certificação (Claude, esforço médio, guardado para não gastar de novo) ----------
  let quizCarregando = false;
  function pintaQuiz() {
    const box = $('.hl__quiz'); if (!plano || !plano.quiz) { box.innerHTML = ''; box.hidden = true; return; }
    box.hidden = false; const { c, dom } = plano.quiz, [dn] = c.dominios[dom], q = st.quizAtual && st.quizAtual.d === hoje && st.quizAtual.cert === c.id ? st.quizAtual : null, feito = st.quizFeito[hoje];
    const cab = `<div class="hl__incCab mono"><b>Quiz do dia</b><span>${esc(c.prova)} · 5 questões · 10 min</span></div><h3>${esc(dn)}</h3>`;
    if (quizCarregando) { box.innerHTML = cab + `<p class="hl__relato">${NOME_IA} está escrevendo as questões no estilo da prova…</p>`; return; }
    if (feito && (!q || q.i >= q.q.length)) { box.innerHTML = cab + `<p class="hl__relato">Feito hoje: <b>${feito.a} de ${feito.n}</b> certas.${feito.a === feito.n ? ' Gabarito.' : ' As erradas pesam no sorteio do domínio de amanhã.'}</p>`; return; }
    if (!q) {
      box.innerHTML = cab + `<p class="hl__relato">Questões novas, com cenário e explicação, no nível ${nivelQuiz()}.</p><div class="hl__incAc">${!vivo ? '<span class="mono hl__k">quiz só ao vivo</span>' : claudeOk ? `<button type="button" class="hl__btn2" data-q="gera">Gerar quiz</button><span class="mono hl__k">usa o Claude · ≈ 1 chamada</span>` : `<a class="hl__mini" href="${esc(c.link)}" target="_blank" rel="noopener">Questões de exemplo no guia oficial ↗</a><a class="hl__mini" href="${esc(c.estudo.u)}" target="_blank" rel="noopener">${esc(c.estudo.r)} ↗</a>`}</div>`;
      return;
    }
    const x = q.q[q.i], r = q.r[q.i];
    box.innerHTML = cab + `<p class="hl__qN mono">questão ${q.i + 1} de ${q.q.length}</p><p class="hl__qP">${esc(x.pergunta)}</p>
      <div class="hl__qOp">${x.opcoes.map((o, i) => `<button type="button" data-q="r${i}" class="${r === undefined ? '' : i === x.certa ? 'certa' : i === r ? 'errada' : 'apaga'}"${r === undefined ? '' : ' disabled'}><b class="mono">${'ABCD'[i] || i + 1}</b><span>${esc(o)}</span></button>`).join('')}</div>
      ${r === undefined ? '' : `<p class="hl__qEx"><b class="mono">${r === x.certa ? 'certo' : 'não foi dessa vez'}</b>${esc(x.explicacao)}</p><div class="hl__incAc"><button type="button" class="hl__btn2" data-q="prox">${q.i + 1 < q.q.length ? 'Próxima →' : 'Ver resultado'}</button></div>`}`;
  }
  async function acaoQuiz(a) {
    const { c, dom } = plano.quiz;
    if (a === 'gera') {
      quizCarregando = true; pintaQuiz(); orbe.estado('pensa');
      const r = await ia('quiz', { cert: c.nome, prova: c.prova, dominio: c.dominios[dom][0], nivel: nivelQuiz(), n: 5, vistos: st.vistos[c.id] || [] });
      quizCarregando = false; orbe.estado('calmo');
      const qs = (r.questoes || []).filter((x) => x && Array.isArray(x.opcoes) && x.opcoes.length >= 2 && x.certa >= 0 && x.certa < x.opcoes.length);
      if (!qs.length) { $('.hl__quiz').innerHTML += `<p class="hl__relato">${esc(msgIa(r.erro))}</p>`; return; }
      st.quizAtual = { d: hoje, cert: c.id, dom, q: qs, i: 0, r: [] };
      st.vistos[c.id] = [...(st.vistos[c.id] || []), ...qs.map((x) => x.pergunta.slice(0, 70))].slice(-30); salva(); pintaQuiz(); return;
    }
    const q = st.quizAtual; if (!q) return;
    if (a[0] === 'r' && q.r[q.i] === undefined) {
      const i = +a.slice(1), ok = i === q.q[q.i].certa; q.r[q.i] = i;
      const s = st.quiz[c.id] = st.quiz[c.id] || {}, d = s[q.dom] = s[q.dom] || [0, 0]; d[1]++; if (ok) { d[0]++; G.ganha(XP.quizCerta, 'questão certa'); }
      salva(); pintaQuiz(); pintaCert(); return;
    }
    if (a === 'prox') {
      q.i++;
      if (q.i >= q.q.length) {
        const acertos = q.q.filter((x, i) => q.r[i] === x.certa).length; st.quizFeito[hoje] = { a: acertos, n: q.q.length, cert: c.id };
        st.quizProv[c.provedor] = 1; if (['AWS', 'Azure', 'Google Cloud'].every((p) => st.quizProv[p])) G.conquista('nuvens');
        if (acertos === q.q.length) { G.ganha(XP.quizPerfeito, 'quiz sem erro'); G.conquista('gabarito'); }
        fala(acertos === q.q.length ? 'Gabarito. Esse domínio está firme.' : `${acertos} de ${q.q.length}. Leia as explicações das erradas com calma; elas voltam.`);
        salva(); progresso();
      } else salva();
      pintaQuiz();
    }
  }

  // ---------- seções (mini menu) ----------
  function vista(v) {
    const c = $('.hl__secoes'); if (!c || !c.querySelector(`.hl__vista[data-v="${v}"]`)) return;
    c.dataset.vista = v;
    c.querySelectorAll('.hl__menu button').forEach((b) => { const on = b.dataset.vista === v; b.classList.toggle('on', on); b.setAttribute('aria-selected', String(on)); });
    c.querySelector('.hl__vistas').scrollTop = 0;
  }
  const RES = { sozinho: 'sozinho', guiado: 'com guia', ajuda: 'encerrado', tempo: 'prazo acabou' };
  function pintaRapido() {
    if (!plano) return;
    const feitos = st.feitos[hoje] || [], l = itensPlano(), ok = l.filter(Boolean).length, emCurso = incAtivo && !incAtivo.fimRes;
    const rap = plano.ex.filter((e) => !feitos.includes(e.id)).sort((a, b) => a.min - b.min).slice(0, 3);
    const i = incAtivo ? incAtivo.def : plano.inc, incHoje = st.hist.some((x) => x.d === hoje);
    $('.hl__rap').innerHTML = `
      <button type="button" class="hl__rapMis" data-ir="treinos"><span class="mono">missão de hoje</span><b>${st.missao[hoje] ? 'Cumprida ✓' : `${ok} de ${l.length} feitos`}</b><i><em style="transform:scaleX(${l.length ? ok / l.length : 0})"></em></i><span class="mono hl__rapVer">ver plano →</span></button>
      <div class="hl__cab mono" style="margin:16px 0 4px"><b>Suas próximas aulas</b><div class="hl__dir"><span>${rap.length ? 'um clique e você continua' : 'tudo feito hoje'}</span></div></div>
      <ul class="hl__rapL">${rap.map((e) => `<li><button type="button" data-abreaula="${e.id}"><span class="hl__ico">${ico(e.ferramenta)}</span><span class="nm">${esc(e.titulo)}</span><span class="mono mn">${e.min} min · ${XP.ex[e.nivel || 1]} xp</span><span class="hl__rapSeta" aria-hidden="true">→</span></button></li>`).join('') || `<li class="vazio">Aulas de hoje feitas. Se quiser mais, abra Cursos e escolha outro curso.</li>`}</ul>
      <div class="hl__cab mono" style="margin:16px 0 4px"><b>Incidente do dia</b><div class="hl__dir"><span>${nivelPt(i.nivel)} ${esc(NIVEIS_INC[i.nivel].toLowerCase())}</span></div></div>
      <button type="button" class="hl__rapInc${emCurso ? ' red' : ''}" data-ir="${emCurso ? 'folha' : 'incidentes'}"><b>${esc(i.titulo)}</b><span class="mono">${emCurso ? 'em curso · voltar a ele →' : incHoje ? 'feito hoje · ver de novo →' : `até ${i.min} min · você aprova antes →`}</span></button>`;
    $('.hl__exInc').innerHTML = plano.comInc ? `<button type="button" class="hl__link mono" data-ir="incidentes">+ incidente do dia no plano: ${esc(plano.inc.titulo.toLowerCase())} →</button>` : '';
    const h = st.hist.slice(-8).reverse();
    $('.hl__histT').textContent = `${st.hist.filter((x) => x.res === 'sozinho').length} sozinho · ${st.hist.length} no total`;
    $('.hl__hist').innerHTML = h.map((x) => { const d = C.incidentes.find((y) => y.id === x.id); return `<li><b>${esc(d ? d.titulo : x.id)}</b><span class="mono${x.res === 'sozinho' ? ' ok' : ''}">${RES[x.res] || x.res}</span><span class="mono">${x.d.split('-').reverse().slice(0, 2).join('/')}</span></li>`; }).join('') || '<li class="vazio">Nenhum incidente ainda. O primeiro está logo acima.</li>';
    const N = el.querySelectorAll('.hl__menuN');
    N[1].textContent = `${ok}/${l.length}`; N[2].textContent = emCurso ? '●' : ''; N[2].classList.toggle('red', !!emCurso);
  }
  el.addEventListener('click', (e) => {
    const tm = e.target.closest('[data-term]'); if (tm) { if (TERM.aberto) TERM.fecha(); else TERM.abre(); tm.setAttribute('aria-pressed', String(TERM.aberto)); return; }
    const m = e.target.closest('.hl__menu button'); if (m) { vista(m.dataset.vista); return; }
    const ir = e.target.closest('[data-ir]'); if (ir) { if (ir.dataset.ir === 'folha') folha(true); else vista(ir.dataset.ir); return; }
  });

  const normCmd = (x) => String(x).replace(/\s+/g, ' ').trim().toLowerCase();
  el.addEventListener('hl:linha', (e) => {
    const n = nav(), ex = n.v === 'aula' && C.exercicios.find((x) => x.id === n.id);
    if (ex && ex.desafio && ex.desafio.tipo === 'rx' && !dzFeito(ex)) {
      let bate = false; try { bate = new RegExp(ex.desafio.rx, 'i').test(String(e.detail)); } catch (err) { /* nada */ }
      if (bate) { dzMarca(ex.id, 'ok'); G.ganha(XP.mira, 'desafio sem cola'); fala('Conferi o seu comando: tem as partes certas. Desafio feito.'); if (n.a === A_DES) pintaCurso(); }
    }
    const L = normCmd(e.detail);
    el.querySelectorAll('[data-cola]').forEach((b) => {
      if (normCmd(b.dataset.cola) !== L) return;
      const li = b.closest('li, .hl__gPasso'); if (!li || li.classList.contains('rodou')) return;
      li.classList.add('rodou');
      const pq = li.querySelector('.hl__pq'); if (pq && pq.hidden) { pq.hidden = false; const bt = li.querySelector('[data-pq]'); if (bt) bt.setAttribute('aria-expanded', 'true'); }
    });
  });
  // o botão do menu acompanha o painel (o ✕ do próprio painel também fecha)
  new MutationObserver(() => { const b = el.querySelector('[data-term]'); if (b) b.setAttribute('aria-pressed', String(TERM.aberto)); }).observe(TERM.el, { attributes: true, attributeFilter: ['hidden'] });

  // ---------- progresso e conquistas ----------
  function pintaPerfil() {
    const nv = G.nivel(), seq = G.sequencia(), so = st.hist.filter((x) => x.res === 'sozinho').length;
    $('.hl__nvN').textContent = nv.nome; $('.hl__nvXp').textContent = `${st.xp.toLocaleString('pt-BR')} xp`;
    $('.hl__xpBar i').style.transform = `scaleX(${nv.frac})`;
    $('.hl__nvProx').textContent = nv.prox ? `faltam ${(nv.prox - st.xp).toLocaleString('pt-BR')} xp para ${nv.proxNome}` : 'nível máximo';
    $('.hl__seqT').textContent = seq ? `${seq} ${seq === 1 ? 'dia' : 'dias'} seguidos` : 'comece hoje';
    const qz = Object.values(st.quiz).reduce((acc, s) => { Object.values(s).forEach(([a, t]) => { acc[0] += a; acc[1] += t; }); return acc; }, [0, 0]);
    $('.hl__stats').innerHTML = [['xp hoje', G.xpHoje()], ['sequência', seq], ['incidentes sozinho', `${so}/${st.hist.length}`], ['quiz', qz[1] ? `${Math.round(100 * qz[0] / qz[1])}%` : '–']].map(([k, v]) => `<div><b>${v}</b><span class="mono">${k}</span></div>`).join('');
    const ok = !!st.missao[hoje];
    $('.hl__missao').innerHTML = `<span class="hl__chk${ok ? ' ok' : ''}" aria-hidden="true"></span><div><b>Missão de hoje</b><span class="mono">${ok ? 'cumprida ✓' : `completar o plano · +${XP.missao + Math.min(XP.seqMax, XP.seqDia * (seq + 1))} xp`}</span></div>`;
    const n = Object.keys(st.conq).length; $('.hl__conqT').textContent = `${n}/${C.conquistas.length}`;
    $('.hl__conq').innerHTML = C.conquistas.map(([id, nm, ds]) => `<li class="${st.conq[id] ? 'on' : ''}" title="${esc(ds)}"><i>${st.conq[id] ? '✓' : ''}</i><b>${esc(nm)}</b><span>${esc(ds)}</span></li>`).join('');
    pintaPop(); pintaRapido();
  }
  async function pintaSug() {
    const p = $('.hl__sug');
    if (st.sug && st.sug.d === hoje) { p.innerHTML = `<b class="mono">${NOME_IA} sugere</b>${esc(st.sug.t)}`; return; }
    if (!claudeOk) { const c = (proxAula(st.trilha) && cursos().find((x) => x.id === st.trilha)) || cursos().find((x) => proxAula(x.id)), px = c && proxAula(c.id); p.innerHTML = px ? `<b class="mono">${NOME_IA} sugere</b>Continue o curso ${esc(c.nome)}: <button type="button" class="hl__link" data-abreaula="${px.id}">${esc(px.titulo)} →</button>` : ''; return; }
    const fraco = (() => { const c = cert(), s = st.quiz[c.id] || {}; let m = null; c.dominios.forEach(([n], i) => { const [a, t] = s[i] || [0, 0]; if (t && (!m || a / t < m[1])) m = [n, a / t]; }); return m ? m[0] : null; })();
    const r = await ia('sugestao', { trilha: st.trilha, minutos_por_dia: st.tempo, certificacao: st.trilha === 'certificacao' ? cert().nome : null, dominio_mais_fraco: fraco, nivel: G.nivel().nome, xp: st.xp, dias_seguidos: G.sequencia(), ultimos_incidentes: st.hist.slice(-5).map((x) => ({ id: x.id, resultado: x.res, causa_certa: x.causa })) });
    if (r.texto) { st.sug = { d: hoje, t: r.texto }; salva(); p.innerHTML = `<b class="mono">${NOME_IA} sugere</b>${esc(r.texto)}`; }
  }

  // ---------- incidente ----------
  let incAtivo = null, tInc = 0, evid = {}, confirma = false, zeros = 0;
  const nivelPt = (n) => '●'.repeat(n) + '○'.repeat(3 - n);
  function cartaoInc() {
    setTimeout(pintaRapido, 0);
    const i = incAtivo ? incAtivo.def : plano.inc, feito = st.hist.filter((x) => x.d === hoje && x.id === i.id).pop(), man = !!(incAtivo && incAtivo.manual);
    const alvo = i.falhas[0].startsWith('balcao') ? 'o Balcão do laboratório' : i.falhas[0] === 'k8s:tf-drift' ? 'o site do Terraform' : 'o exportador do Mongo no Kubernetes';
    const segN = `<div class="hl__seg mono hl__segN" data-cfg="nivelInc" role="group" aria-label="Nível do incidente">${[1, 2, 3].map((n) => `<button type="button" data-v="${n}"${incAtivo ? ' disabled' : ''}>${NIVEIS_INC[n]}</button>`).join('')}</div>`;
    let ac;
    if (incAtivo && incAtivo.fase === 'espera') ac = `<p class="hl__aviso">Rode este comando no terminal (o do seu PC, ou o do ${NOME_IA} em ›_, que já está no servidor). Ele quebra algo de propósito e não diz o quê.</p>
      ${cmdHtml(cmdTreino(i.codigo))}
      <span class="mono hl__k hl__espera"><span class="hl__ponto viva"></span>esperando o incidente aparecer no Prometheus</span><button type="button" class="hl__link mono" data-a="desiste">Desistir</button>`;
    else if (incAtivo) ac = `<button type="button" class="hl__btn2" data-a="abrir">${incAtivo.fimRes ? 'Ver o passo a passo →' : 'Voltar ao incidente →'}</button><span class="mono hl__k">${incAtivo.fimRes ? 'encerrado' : 'em curso'}</span>`;
    else if (confirma) ac = `<p class="hl__aviso">Isso quebra de verdade ${alvo} por até ${i.min} min. Quem corrige é você; se o prazo acabar, eu desfaço o que sobrar. Aprova?</p><button type="button" class="hl__btn2 red" data-a="aprovar">Aprovar e iniciar</button><button type="button" class="hl__link mono" data-a="cancelar">Agora não</button>`;
    else if (!vivo) ac = '<span class="mono hl__k">incidentes só ao vivo</span>';
    else ac = `<button type="button" class="hl__btn2" data-a="pedir">${feito ? 'Simular de novo' : 'Simular agora'}</button><button type="button" class="hl__link mono" data-a="troca" title="Outro incidente do mesmo nível">trocar ↻</button><span class="mono hl__k">${feito ? (feito.res === 'sozinho' ? 'resolvido por você hoje ✓' : feito.res === 'guiado' ? 'resolvido hoje com guia' : 'feito hoje com ajuda') : `+${XP.inc[i.nivel]} xp · você aprova antes`}</span>`;
    $('.hl__inc').innerHTML = `
      <div class="hl__incCab mono"><b>Incidente do dia</b><span>${nivelPt(i.nivel)} · até ${i.min} min · ${man ? 'você liga' : `${NOME_IA} liga, você corrige`}${plano.comInc ? '' : ' · extra'}</span></div>
      ${segN}
      <h3>${esc(i.titulo)}</h3>
      <p class="hl__relato">${esc(i.relato)}</p>
      <div class="hl__aprende"><b class="mono">você vai treinar</b><ul>${(i.aprende || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div>
      <div class="hl__incAc">${ac}</div>`;
    el.querySelectorAll('.hl__segN button').forEach((b) => b.classList.toggle('on', +b.dataset.v === (incAtivo ? i.nivel : st.nivelInc)));
  }
  // falhas: tudo pela atlas-api (que vigia o prazo). Se ela não responder, o incidente cai no modo manual (treino.ps1) quando tem código
  const erroCluster = () => Object.assign(new Error('cluster'), { cluster: true });
  async function ligaFalhas(d) {
    for (const f of d.falhas) { try { await fonte.atlas(`falhas/${f}?secs=${d.min * 60}`, 'POST'); } catch (e) { throw erroCluster(); } }
  }
  async function desligaFalhas(d) {
    for (const f of d.falhas) { try { await fonte.atlas(`falhas/${f}`, 'DELETE'); } catch (e) { throw erroCluster(); } }
  }
  async function falhasLigadas(d) {
    const reg = (await fonte.atlas('falhas')).falhas || {}, out = [];
    for (const f of d.falhas) if (reg[f] && reg[f].ativa) out.push(f);
    return out;
  }
  async function valorAtivo(d) { const r = await fonte.agora({ a: { e: d.ativo_q } }); return um(r.v.a, 0); }

  async function acaoInc(a) {
    if (a === 'pedir') { confirma = true; cartaoInc(); fala('Antes de começar, preciso do seu OK. A falha é real, mas tem prazo.'); return; }
    if (a === 'cancelar') { confirma = false; cartaoInc(); return; }
    if (a === 'troca') { st.incPick = null; st.giroInc[hoje] = (st.giroInc[hoje] || 0) + 1; salva(); monta(); return; }
    if (a === 'aprovar') { confirma = false; return inicia(plano.inc); }
    if (a === 'desiste') { st.ativo = null; salva(); clearInterval(tInc); incAtivo = null; cartaoInc(); fala('Tudo bem. Se chegou a rodar o comando, rode o mesmo com -Desfazer.'); return; }
    if (a === 'abrir') { folha(true); return; }
    if (a === 'minimiza') { folha(false); return; }
    if (a === 'dica') { incAtivo.dicas = Math.min(incAtivo.def.dicas.length, (incAtivo.dicas || 0) + 1); if (st.ativo) { st.ativo.dicas = incAtivo.dicas; salva(); } desenhaFolha(); return; }
    if (a === 'verifica') return verifica(true);
    if (a === 'finaliza') return finaliza();
    if (a === 'guia') { incAtivo.guia = { i: 0 }; if (st.ativo) { st.ativo.guia = incAtivo.guia; salva(); } desenhaFolha(); fala('Vamos juntos, um passo de cada vez. Você faz no terminal, eu confiro.', 'calmo'); return; }
    if (a === 'gVolta' && incAtivo.guia) { incAtivo.guia.i = Math.max(0, incAtivo.guia.i - 1); salva(); desenhaFolha(); return; }
    if (a === 'gProx' && incAtivo.guia) {
      if (incAtivo.guia.i >= incAtivo.def.passos.length - 1) { if (incAtivo.resolvido) encerra('guiado'); return; }
      incAtivo.guia.i++; salva(); desenhaFolha(); return;
    }
    if (a === 'fechar') { incAtivo = null; folha(false); pil.hidden = true; cartaoInc(); progresso(); return; }
  }
  async function inicia(def, retoma) {
    try {
      if (!retoma) {
        let manual = false;
        try { await ligaFalhas(def); } catch (e) { if (e.cluster && def.codigo) manual = true; else throw e; }
        st.ativo = manual ? { id: def.id, fase: 'espera', manual: true, ini: Date.now(), fim: Date.now() + 15 * 60000 } : { id: def.id, fase: 'curso', ini: Date.now(), fim: Date.now() + def.min * 60000 };
        if (!manual) marca && marca(def.titulo.toUpperCase());
        salva();
      }
      incAtivo = { def, fase: st.ativo.fase || 'curso', ini: st.ativo.ini, fim: st.ativo.fim, dicas: st.ativo.dicas || 0, causa: st.ativo.causa ?? null, sinais: {}, parcial: false, manual: !!st.ativo.manual, guia: st.ativo.guia || null, resolvido: false };
      evid = {}; zeros = 0; cartaoInc();
      if (incAtivo.fase === 'curso') { folha(true); desenhaFolha(); fala(`Incidente no ar: ${def.titulo.toLowerCase()}. Investigue nas ferramentas; estou de olho nos sinais.`, 'alerta'); }
      else fala('Não consegui ligar daqui. Rode o comando no seu terminal; eu aviso quando o problema aparecer.', 'pensa');
      tickInc(); clearInterval(tInc); tInc = setInterval(tickInc, 5000);
    } catch (err) { st.ativo = null; salva(); fala('Não consegui ligar a falha. O servidor está respondendo?'); incAtivo = null; cartaoInc(); }
  }
  let nTick = 0;
  async function tickInc() {
    if (!incAtivo || fim || incAtivo.fimRes) return; const d = incAtivo.def; nTick++;
    if (incAtivo.fase === 'espera') {
      try {
        if (await valorAtivo(d) > 0) {
          incAtivo.fase = 'curso'; incAtivo.ini = Date.now(); incAtivo.fim = Date.now() + d.min * 60000;
          Object.assign(st.ativo, { fase: 'curso', ini: incAtivo.ini, fim: incAtivo.fim }); salva(); marca && marca(d.titulo.toUpperCase());
          cartaoInc(); folha(true); desenhaFolha(); fala(`Apareceu: ${d.titulo.toLowerCase()}. Agora é com você; estou de olho nos sinais.`, 'alerta');
        } else if (Date.now() > incAtivo.fim) { acaoInc('desiste'); }
      } catch (e) { /* tenta no próximo */ }
      return;
    }
    const q = {}; d.sinais.forEach(([k]) => { q[k] = { e: SINAIS[k] }; });
    if (nTick % 3 === 1) d.passos.forEach((p, i) => { if (p.q) q['p' + i] = { e: p.q, loki: p.fonte === 'loki' }; });
    try {
      const r = await fonte.agora(q); if (!incAtivo) return;
      d.sinais.forEach(([k]) => { const x = um(r.v[k]); if (isFinite(x)) incAtivo.sinais[k] = x; });
      d.passos.forEach((p, i) => { const x = um(r.v['p' + i]); if (isFinite(x) && (evid[i] === undefined || Math.abs(x) >= Math.abs(evid[i]) * .6)) evid[i] = x; });
    } catch (e) { /* tenta no próximo */ }
    pintaSinais(); if (incAtivo.guia && d.cluster && nTick % 2 === 0) pintaFatos(); await verifica(false);
  }
  async function verifica(manual) {
    if (!incAtivo || incAtivo.fase !== 'curso' || incAtivo.fimRes) return; const d = incAtivo.def, res = $('.hl__folha .hl__incRes');
    if (manual && res) { orbe.estado('pensa'); res.textContent = `${NOME_IA} conferindo…`; }
    let resolvido = false;
    try {
      if (incAtivo.manual) {
        const v = await valorAtivo(d); if (!incAtivo) return;
        zeros = v > 0 ? 0 : zeros + 1; resolvido = zeros >= (manual ? 1 : 2);
        if (!resolvido && Date.now() >= incAtivo.fim) return encerra('tempo');
      } else {
        const lig = await falhasLigadas(d); if (!incAtivo) return;
        if (!lig.length && Date.now() >= incAtivo.fim - 3000) return encerra('tempo');
        resolvido = !lig.length;
        if (lig.length && lig.length < d.falhas.length && !incAtivo.parcial) { incAtivo.parcial = true; fala('Uma das causas sumiu. Ainda tem outra ativa.', 'alerta'); }
      }
    } catch (e) { if (manual && res) res.textContent = 'Não consegui conferir agora. Tente de novo.'; return; }
    if (resolvido) {
      if (!incAtivo.guia) return encerra('sozinho');
      if (!incAtivo.resolvido) { incAtivo.resolvido = true; desenhaFolha(); fala(`Isso. Confirmei no cluster: o problema sumiu. Agora feche com os últimos passos.`, 'calmo'); }
      return;
    }
    if (manual && res) { res.textContent = 'Ainda em curso: a causa continua ativa. Siga investigando ou peça uma dica.'; orbe.estado('alerta'); }
  }
  async function finaliza() {
    if (!incAtivo) return; const d = incAtivo.def; orbe.estado('pensa');
    const rr = $('.hl__folha .hl__incRes'); if (rr) rr.textContent = `${NOME_IA} coletando as evidências antes de encerrar…`;
    try { const q = {}; d.passos.forEach((p, i) => { if (p.q) q['p' + i] = { e: p.q, loki: p.fonte === 'loki' }; }); const r = await fonte.agora(q); d.passos.forEach((p, i) => { const x = um(r.v['p' + i]); if (isFinite(x) && evid[i] === undefined) evid[i] = x; }); } catch (e) { /* segue com o que tem */ }
    if (!incAtivo.manual) { try { await desligaFalhas(d); } catch (e) { if (rr) rr.textContent = 'Não consegui desfazer agora. No fim do prazo eu desfaço sozinho.'; return; } }
    encerra('ajuda');
  }
  function encerra(res) {
    const a = incAtivo, d = a.def; clearInterval(tInc); st.ativo = null;
    const seg = Math.round((Date.now() - a.ini) / 1000), causaOk = a.causa === d.certa;
    // XP: base do nível; com ajuda ou fora do prazo, 30%. Bônus por causa certa, sem dica e rapidez
    const base = XP.inc[d.nivel], xp = [];
    if (res === 'sozinho') {
      xp.push(['resolvido sozinho', base]);
      if (a.dicas === 0) { xp.push(['sem dica', XP.semDica]); G.conquista('semcola'); }
      if (seg < d.min * 30) { xp.push(['rápido', XP.rapido]); G.conquista('relampago'); }
      G.conquista('bombeiro'); if (d.id === 'lento') G.conquista('cacador'); if (d.id === 'drift') G.conquista('fonte'); if (d.nivel === 3) G.conquista('sanguefrio');
      if (st.hist.filter((x) => x.res === 'sozinho' && ['zero', 'imagem', 'crash', 'fora', 'banco'].includes(x.id)).length + (['zero', 'imagem', 'crash', 'fora', 'banco'].includes(d.id) ? 1 : 0) >= 3) G.conquista('kubectl');
    } else if (res === 'guiado') xp.push(['resolvido com guia', Math.round(base * XP.guiado)]);
    else xp.push([res === 'ajuda' ? 'encerrado sem resolver' : 'fim do prazo', Math.round(base * XP.ajuda)]);
    if (causaOk) xp.push(['causa certa', XP.causa]);
    const tot = xp.reduce((s, x) => s + x[1], 0);
    st.hist.push({ d: hoje, id: d.id, res, seg, causa: causaOk, dicas: a.dicas, xp: tot }); salva();
    G.ganha(tot, `incidente: ${d.titulo.toLowerCase()}`);
    a.fimRes = { res, seg, causaOk, xp, tot }; desenhaFolha(); progresso(); cartaoInc();
    fala(res === 'sozinho' ? `Resolvido em ${Math.floor(seg / 60)} min e ${seg % 60} s. ${causaOk ? 'E a causa que você marcou está certa.' : 'Confira a causa no passo a passo.'}` : res === 'guiado' ? 'Feito por você, com guia. Amanhã tente antes de pedir ajuda; o caminho agora é seu.' : res === 'ajuda' ? 'Pronto, desfiz. Veja como resolver na prática, passo a passo.' : 'O prazo acabou e eu desfiz. Veja como teria resolvido.');
    if (claudeOk) ia('debrief', { incidente: d.titulo, nivel: NIVEIS_INC[d.nivel], resultado: res, modo_guiado: !!a.guia, tempo_seg: seg, prazo_min: d.min, dicas_usadas: a.dicas, causa_marcada: a.causa === null ? null : d.causas[a.causa], causa_certa: d.causas[d.certa], o_que_treina: d.aprende })
      .then((r) => { if (incAtivo !== a) return; a.debrief = r.texto || null; const b = $('.hl__folha .hl__deb'); if (b && r.texto) { b.hidden = false; fala(r.texto, 'calmo', b.querySelector('p')); } });
  }
  function folha(abre) { const f = $('.hl__folha'); f.classList.toggle('on', abre); pil.hidden = abre || !incAtivo || !!incAtivo.fimRes || incAtivo.fase !== 'curso'; if (abre) aoAba && aoAba('as'); }
  pil.addEventListener('click', () => folha(true));
  function pintaSinais() {
    if (!incAtivo) return; const s = incAtivo.sinais;
    incAtivo.def.sinais.forEach(([k, , un]) => { const b = el.querySelector(`.hl__sin[data-s="${k}"]`); if (b) { b.querySelector('b').textContent = num(s[k], un); b.classList.toggle('red', k in BAIXO ? s[k] < BAIXO[k] : s[k] >= RUIM[k]); } });
  }
  // termos do incidente, sem entregar a causa: para entender o que está vendo enquanto atua
  const glossario = (d) => (d.conceitos ? `<details class="hl__det hl__glos"><summary class="mono">termos deste incidente (${d.conceitos.length})</summary><dl>${d.conceitos.map(([t, x]) => `<dt>${esc(t)}</dt><dd>${esc(x)}</dd>`).join('')}</dl></details>` : '');
  function desenhaFolha() {
    const a = incAtivo; if (!a) return; const d = a.def, f = $('.hl__folha'), r = a.fimRes, man = !!a.manual;
    if (r) {
      const tit = r.res === 'sozinho' ? 'Resolvido por você' : r.res === 'guiado' ? 'Resolvido por você, com guia' : r.res === 'ajuda' ? 'Vamos ver como resolver' : 'O prazo acabou';
      f.innerHTML = `<div class="hl__fCab mono"><span class="hl__chip"><span class="hl__ponto"></span>encerrado</span><span>${Math.floor(r.seg / 60)}:${dois(r.seg % 60)}</span><button type="button" class="hl__sair mono" data-a="fechar">Fechar ✕</button></div>
        <h3>${tit}</h3><p class="hl__relato">${esc(d.titulo)} · causa: <b>${esc(d.causas[d.certa])}</b> ${a.causa === null ? '' : r.causaOk ? '<span class="ok">✓ você acertou</span>' : '<span class="nao">✗ você marcou outra</span>'}</p>
        <div class="hl__xpRes mono">${r.xp.map(([m, n]) => `<span>${esc(m)} <b>+${n}</b></span>`).join('')}<span class="t">total <b>+${r.tot} xp</b></span></div>
        <div class="hl__deb"${a.debrief ? '' : ' hidden'}><b class="mono">retorno do ${NOME_IA}</b><p>${esc(a.debrief || '')}</p></div>
        ${man && !['sozinho', 'guiado'].includes(r.res) ? `<div class="hl__desf"><p>Para deixar tudo como estava, rode:</p>${cmdHtml(cmdTreino())}</div>` : ''}
        ${d.porque ? `<div class="hl__conc"><b class="mono">o que aconteceu por baixo</b><p>${esc(d.porque)}</p></div>` : ''}
        <div class="hl__cab mono" style="margin:6px 0 0"><b>Como resolver na prática</b><div class="hl__dir"><span>${d.passos.length} passos</span></div></div>
        <ol class="hl__passos">${d.passos.map((p, i) => `<li style="--i:${i}"><div class="n mono">${dois(i + 1)}</div><div><h4>${esc(p.t)}</h4><p>${esc(p.d)}</p>${p.e ? `<p class="hl__porque"><b class="mono">por quê</b>${esc(p.e)}</p>` : ''}
          ${p.q ? `<div class="hl__ev mono"><span>${NOME_IA} mediu durante o incidente</span><b>${esc(num(evid[i], p.un || ''))}</b></div><code class="hl__q">${esc(p.q)}</code>` : ''}
          ${p.cmd ? cmdHtml(p.cmd) : ''}</div></li>`).join('')}</ol>
        ${man ? `<p class="hl__k mono" style="margin-top:14px">sobrou algo? <code>${esc(cmdTreino())}</code></p>` : ''}`;
      f.querySelectorAll('.hl__passos > li').forEach((li, i) => setTimeout(() => li.classList.add('on'), 120 + i * 380));
      pil.hidden = true;
      return;
    }
    if (a.guia) return desenhaGuia();
    f.innerHTML = `<div class="hl__fCab mono"><span class="hl__chip red"><span class="hl__ponto viva"></span>incidente em curso</span><span class="hl__tempo">--:--</span><button type="button" class="hl__sair mono" data-a="mon">Painel</button><button type="button" class="hl__sair mono" data-a="minimiza">Minimizar ↘</button></div>
      <h3>${esc(d.titulo)}</h3><p class="hl__relato">${esc(d.relato)}</p>
      <div class="hl__sinais">${d.sinais.map(([k, n, un]) => `<div class="hl__sin" data-s="${k}"><b>–</b><span class="mono">${esc(n)}</span></div>`).join('')}</div>
      <div class="hl__ferr mono">${[['Grafana', 'grafana', 3000, ''], ['Prometheus', 'prometheus', 9090, '/query'], ['Portainer', 'portainer', 9000, ''], ['Zabbix', 'Z', 8080, '']].map(([n, i, p, c]) => `<a href="${url(p, c)}" target="_blank" rel="noopener"><span class="hl__ico">${ico(i)}</span>${n} ↗</a>`).join('')}</div>
      ${man || d.cluster ? `<p class="hl__k mono hl__termLinha">terminal: o botão <code>›_</code> no fim do menu abre um terminal na sua máquina (ou use um PowerShell) · kubectl, docker e terraform funcionam lá</p>` : ''}
      ${glossario(d)}
      <div class="hl__dicas">${d.dicas.slice(0, a.dicas).map((x, i) => `<p><b class="mono">dica ${i + 1}</b>${esc(x)}</p>`).join('')}${a.dicas < d.dicas.length ? `<button type="button" class="hl__link mono" data-a="dica">Pedir dica (${a.dicas + 1}/${d.dicas.length})${a.dicas === 0 ? ` · perde o bônus sem dica` : ''} →</button>` : ''}</div>
      <fieldset class="hl__causa"><legend class="mono">Qual é a causa? · +${XP.causa} xp se acertar</legend>${d.causas.map((c, i) => [i, c]).sort((x, y) => hash(d.id + x[1]) - hash(d.id + y[1])).map(([i, c]) => `<label><input type="radio" name="causa" value="${i}"${a.causa === i ? ' checked' : ''}><span>${esc(c)}</span></label>`).join('')}</fieldset>
      <div class="hl__incAc"><button type="button" class="hl__btn2" data-a="verifica">Verificar se resolvi</button><button type="button" class="hl__link mono" data-a="guia">Não consegui, me guie →</button></div>
      <p class="hl__incRes mono" aria-live="polite"></p>`;
    pintaSinais(); relogioInc();
  }
  // modo guiado: um passo por vez; você faz no terminal, o Atlas mostra o estado real e confere a correção
  function desenhaGuia() {
    const a = incAtivo, d = a.def, g = a.guia, P = d.passos, p = P[g.i], f = $('.hl__folha'), ult = g.i === P.length - 1;
    const naFix = !!p.fix, podeIr = ult ? a.resolvido : !naFix || a.resolvido, noServ = p.cmd && /^(docker|kubectl|terraform|cd )/.test(p.cmd);
    f.innerHTML = `<div class="hl__fCab mono"><span class="hl__chip red"><span class="hl__ponto viva"></span>modo guiado</span><span class="hl__tempo">--:--</span><button type="button" class="hl__sair mono" data-a="mon">Painel</button><button type="button" class="hl__sair mono" data-a="minimiza">Minimizar ↘</button></div>
      <h3>${esc(d.titulo)}</h3>
      <div class="hl__gProg mono"><span>passo ${g.i + 1} de ${P.length}</span><i><b style="transform:scaleX(${(g.i + 1) / P.length})"></b></i></div>
      <div class="hl__sinais">${d.sinais.map(([k, n]) => `<div class="hl__sin" data-s="${k}"><b>–</b><span class="mono">${esc(n)}</span></div>`).join('')}</div>
      <div class="hl__gPasso"><div class="n mono">${dois(g.i + 1)}</div><div>
        <h4>${esc(p.t)}</h4><p>${esc(p.d)}</p>
        ${p.e ? `<p class="hl__porque"><b class="mono">por que esse passo</b>${esc(p.e)}</p>` : ''}
        ${p.cmd ? `<p class="hl__k mono hl__gOnde">${noServ ? (vivo ? `no terminal do ${NOME_IA} (›_) ou num PowerShell` : `num PowerShell:`) : 'no seu terminal:'}</p>${cmdHtml(p.cmd)}` : ''}
        ${p.q ? `<p class="hl__k mono hl__gOnde">${p.fonte === 'loki' ? 'no Grafana, Explore › Loki (modo Code):' : 'no Prometheus, aba Query:'}</p><code class="hl__q">${esc(p.q)}</code><div class="hl__ev mono"><span>valor agora</span><b class="hl__gVal">–</b></div>` : ''}
        ${d.cluster && (p.cmd || naFix) ? `<div class="hl__fatos"><b class="mono">o que você deve ver agora</b><div class="c mono">lendo o cluster…</div></div>` : ''}
        ${naFix ? (a.resolvido ? `<p class="hl__gOk mono">✓ corrigido · confirmei no cluster</p>` : '<p class="hl__gEsp mono"><span class="hl__ponto viva"></span>esperando você corrigir · eu confiro a cada 5 s</p>') : ''}
      </div></div>
      ${glossario(d)}
      <div class="hl__incAc">${g.i ? '<button type="button" class="hl__link mono" data-a="gVolta">← voltar</button>' : ''}<button type="button" class="hl__btn2" data-a="gProx"${podeIr ? '' : ' disabled'}>${ult ? 'Concluir' : naFix ? 'Próximo →' : 'Fiz, próximo →'}</button><button type="button" class="hl__link mono" data-a="finaliza">encerrar e desfazer</button></div>
      <p class="hl__incRes mono" aria-live="polite"></p>`;
    pintaSinais(); relogioInc();
    if (p.q) fonte.agora({ x: { e: p.q, loki: p.fonte === 'loki' } }).then((r) => { const b = f.querySelector('.hl__gVal'); if (b) b.textContent = num(um(r.v.x), p.un || ''); }).catch(() => {});
    if (d.cluster && (p.cmd || naFix)) pintaFatos();
  }
  async function pintaFatos() {
    const a = incAtivo; if (!a || !a.guia) return; const box = $('.hl__folha .hl__fatos .c'); if (!box) return;
    let x; try { x = await fonte.atlas('cluster/' + a.def.falhas[0]); } catch (e) { box.textContent = 'não consegui ler agora'; return; }
    if (x.container) { box.innerHTML = `<span>${esc(x.container)}</span> · estado <b>${esc(x.estado || '?')}</b>${x.estado !== 'running' ? ` · código de saída ${esc(String(x.codigo_saida))}` : ''}`; return; }
    if (!x.deployment) { box.textContent = 'sem dados agora'; return; }
    const dp = x.deployment, arg = (dp.args || []).filter((s) => s.includes('treino'));
    box.innerHTML = `<div>deployment ${esc(dp.nome || 'mongo-exporter')} · réplicas <b>${dp.replicas}</b> · prontas <b>${dp.prontas || 0}</b> · revisão <b>${esc(String(dp.revisao))}</b></div>
      <div>imagem <b>${esc(dp.imagem)}</b>${arg.length ? ` · arg extra <b>${esc(arg.join(' '))}</b>` : ''}${dp.gerenciado_por ? ` · gerenciado por <b>${esc(dp.gerenciado_por)}</b>` : ''}</div>
      ${dp.mudanca ? `<div>última mudança <b>${esc(dp.mudanca)}</b></div>` : ''}
      ${dp.env && Object.keys(dp.env).some((k) => /CACHE|VERSAO|URLS/.test(k)) ? `<div>${Object.entries(dp.env).filter(([k]) => /CACHE|VERSAO|URLS/.test(k)).map(([k, v]) => `${esc(k)}=<b>${esc(v)}</b>`).join(' · ')}</div>` : ''}
      ${x.toxicos ? `<div>proxy do banco: ${x.toxicos.length ? x.toxicos.map((t) => `<b class="red">${esc(t.nome)}</b> (${esc(t.tipo)} ${esc(String((t.atributos || {}).latency || ''))} ms)`).join(', ') : '<b>sem atraso</b>'}</div>` : ''}
      <table>${x.pods.map((p) => `<tr><td>${esc(p.pod)}</td><td class="${p.pronto ? '' : 'red'}">${esc(p.estado || '?')}</td><td>${p.pronto ? 'pronto' : 'não pronto'}</td><td>${p.reinicios != null ? `${p.reinicios} reinícios` : ''}</td></tr>`).join('') || '<tr><td>nenhum pod</td></tr>'}</table>
      ${x.eventos.length ? `<ul>${x.eventos.map((e) => `<li><b>${esc(e.motivo || '')}</b> ${esc(e.msg)}</li>`).join('')}</ul>` : ''}`;
  }
  el.addEventListener('click', (e) => {
    const c = e.target.closest('[data-copia]'); if (c) copia(c.dataset.copia, c);
    const co = e.target.closest('[data-cola]');
    if (co) { TERM.cola(co.dataset.cola).then((ok) => { if (!ok) return; const t0 = co.textContent; co.textContent = 'No terminal: confira e aperte Enter'; co.classList.add('on'); setTimeout(() => { co.textContent = t0; co.classList.remove('on'); }, 3200); }); return; }
    const en = e.target.closest('[data-ent]');
    if (en) {
      let box = en.nextElementSibling;
      if (!box || !box.classList.contains('hl__ent')) {
        box = document.createElement('dl'); box.className = 'hl__ent'; box.hidden = true;
        box.innerHTML = explica(en.dataset.ent).map((x) => `<div class="${x.k}"><dt><code>${esc(x.t)}</code></dt><dd>${esc(x.d)}</dd></div>`).join('');
        en.after(box);
      }
      box.hidden = !box.hidden; en.setAttribute('aria-expanded', String(!box.hidden)); en.textContent = box.hidden ? 'entender o comando' : 'esconder a explicação';
      return;
    }
    if (e.target.closest('[data-a="mon"]')) { folha(false); aoAba && aoAba('mon'); }
  });
  let tRel = 0;
  function relogioInc() {
    clearTimeout(tRel); if (!incAtivo || incAtivo.fimRes || fim) return;
    const s = Math.max(0, Math.round((incAtivo.fim - Date.now()) / 1000)), t = `${dois(Math.floor(s / 60))}:${dois(s % 60)}`;
    const tt = $('.hl__folha .hl__tempo'); if (tt) tt.textContent = `${t} restantes`;
    pil.querySelector('.t').textContent = `incidente em curso · ${t}`;
    tRel = setTimeout(relogioInc, 1000);
  }

  // ---------- Atlas flutuando na tela de monitoramento: orbe em volume + balão que alterna leituras e sugestões ----------
  let orbePop = null, tagPop = '', falasPop = [], iPop = 0, tPop = 0, pausaPop = false, txtPop = '', vezPop = 0, ultNoticia = '';
  if (pop) {
    pop.innerHTML = `<div class="hl__popBalao" role="button" tabindex="0" aria-label="Abrir o ${NOME_IA}"><b class="mono">${NOME_IA}<span class="hl__popTag"></span></b><p class="ln" aria-live="polite"></p><span class="hl__popXp"><i></i></span><span class="mono hl__popRod"><em class="nv"></em><span class="hl__popXpT"></span></span><button type="button" class="hl__popMin" aria-label="Esconder a fala">×</button></div>
      <button type="button" class="hl__popAbre" aria-label="Abrir o ${NOME_IA}"><span class="hl__popOrbe"><canvas aria-hidden="true"></canvas></span><span class="hl__popChao" aria-hidden="true"></span></button>
      <button type="button" class="hl__popFala mono" aria-label="Mostrar a fala do ${NOME_IA}">fala</button>`;
    orbePop = criaOrbe(pop.querySelector('canvas'), { vol: true });
    pop.classList.toggle('min', !!st.popMin);
    const abre = () => { aoAba && aoAba('as'); const t = tagPop; if (t === 'incidente') { if (incAtivo && !incAtivo.fimRes) folha(true); else vista('incidentes'); } else if (t === 'sugestão' || t === 'certificação' || t === 'missão') vista(/Incidente/.test(pop.querySelector('.ln').textContent) ? 'incidentes' : 'treinos'); else if (t === 'nível' || t === 'sequência') vista('progresso'); else vista('inicio'); };
    pop.querySelector('.hl__popAbre').addEventListener('click', abre);
    pop.querySelector('.hl__popBalao').addEventListener('click', (e) => { if (!e.target.closest('.hl__popMin')) abre(); });
    pop.querySelector('.hl__popBalao').addEventListener('keydown', (e) => { if (e.key === 'Enter') abre(); });
    pop.querySelector('.hl__popMin').addEventListener('click', () => { st.popMin = true; pop.classList.add('min'); salva(); });
    pop.querySelector('.hl__popFala').addEventListener('click', () => { st.popMin = false; pop.classList.remove('min'); salva(); girarPop(true); });
    pop.addEventListener('mouseenter', () => { pausaPop = true; }); pop.addEventListener('mouseleave', () => { pausaPop = false; });
  }
  // o que o Atlas tem a dizer agora: estado do ambiente primeiro, depois sugestões de treino e o radar
  function montaFalas() {
    const f = [], emCurso = incAtivo && !incAtivo.fimRes && incAtivo.fase === 'curso';
    if (emCurso) return [['incidente', `Incidente em curso: ${incAtivo.def.titulo.toLowerCase()}. Toque em mim para voltar a ele.`]];
    const lt = [...el.querySelectorAll('.hl__leitura li')].map((li) => [li.className, li.querySelector('span').textContent]);
    lt.filter(([c]) => c !== 's0').forEach(([, t]) => f.push(['atenção', t]));
    if (falaClaude > Date.now() - 600000 && falaAtual) f.push(['leitura', falaAtual]);
    if (!lt.some(([c]) => c !== 's0')) f.push(['ambiente', lt.length ? `Tudo estável. ${lt.map(([, t]) => t).slice(0, 2).join(' ')}` : 'Lendo os indicadores…']);
    if (plano) {
      const l = itensPlano(), falta = l.filter((x) => !x).length, prox = plano.ex.find((e) => !(st.feitos[hoje] || []).includes(e.id));
      if (st.missao[hoje]) f.push(['missão', 'Missão de hoje cumprida. Se sobrar tempo, tente um incidente de nível acima.']);
      else if (prox) f.push(['sugestão', `Faltam ${falta} no treino de hoje. Que tal “${prox.titulo}”? Leva ${prox.min} min.`]);
      if (plano.comInc && !st.hist.some((x) => x.d === hoje)) f.push(['sugestão', `Incidente do dia: ${plano.inc.titulo.toLowerCase()} (${NIVEIS_INC[plano.inc.nivel].toLowerCase()}). Quer tentar? Você aprova antes.`]);
      if (plano.quiz && !st.quizFeito[hoje]) f.push(['certificação', `Quiz de ${plano.quiz.c.prova} hoje: ${plano.quiz.c.dominios[plano.quiz.dom][0]}.`]);
    }
    const seq = G.sequencia(); if (seq >= 2) f.push(['sequência', `${seq} dias seguidos treinando. Não deixe a sequência cair hoje.`]);
    const nv = G.nivel(); if (nv.prox && nv.prox - st.xp <= 150) f.push(['nível', `Faltam ${nv.prox - st.xp} xp para ${nv.proxNome}.`]);
    if (ultNoticia) f.push(['radar', ultNoticia]);
    return f;
  }
  async function digitaPop(tag, txt) {
    const p = pop.querySelector('.ln'), vez = ++vezPop; pop.querySelector('.hl__popTag').textContent = tag; tagPop = tag;
    if (orbePop) orbePop.estado('fala');
    for (let k = 1; k <= txt.length; k += 2) { if (vez !== vezPop || fim) return; p.textContent = txt.slice(0, k); await espera(18); }
    p.textContent = txt; if (orbePop) orbePop.estado(pop.classList.contains('red') ? 'alerta' : 'calmo');
  }
  function girarPop(agora) {
    clearTimeout(tPop); if (!pop || fim) return;
    if (!pausaPop || agora) {
      falasPop = montaFalas(); if (iPop >= falasPop.length) iPop = 0;
      const x = falasPop[iPop++]; if (x && (x[1] !== txtPop || agora)) { txtPop = x[1]; if (!st.popMin) digitaPop(x[0], x[1]); }
    }
    tPop = setTimeout(girarPop, 9000);
  }
  function pintaPop() {
    if (!pop || !pop.firstChild) return; const nv = G.nivel();
    pop.querySelector('.nv').textContent = nv.nome;
    pop.querySelector('.hl__popXp i').style.transform = `scaleX(${nv.frac})`;
    pop.querySelector('.hl__popXpT').textContent = `${st.xp.toLocaleString('pt-BR')} xp · missão ${st.missao[hoje] ? 'cumprida' : plano ? `${itensPlano().filter(Boolean).length}/${itensPlano().length}` : ''}`;
    const emCurso = incAtivo && !incAtivo.fimRes && incAtivo.fase === 'curso';
    pop.classList.toggle('red', !!emCurso || sevMax === 2);
    if (orbePop && txtPop) orbePop.estado(emCurso || sevMax === 2 ? 'alerta' : 'calmo');
    if (!txtPop || (emCurso && !txtPop.startsWith('Incidente em curso'))) { iPop = 0; girarPop(true); }
  }

  // ---------- radar de notícias (coluna da tela de monitoramento) ----------
  let tRadar = 0;
  async function pintaRadar() {
    if (!radar || fim) return;
    let n = null;
    if (vivo) { try { n = await fonte.atlas('noticias'); } catch (e) { /* cai no arquivo */ } }
    if (!n || !n.itens || !n.itens.length) { try { n = await fetch(AQUI + 'noticias.json', { cache: 'no-cache' }).then((r) => r.json()); } catch (e) { n = null; } }
    const lista = radar.querySelector('.hl__news'), T = radar.querySelector('.hl__radarT');
    if (!n || !n.itens) { T.textContent = 'sem notícias agora'; return; }
    const ms = (x) => (typeof x === 'number' ? x * 1000 : Date.parse(x));
    const rel = (x) => { const hh = (Date.now() - ms(x)) / 3.6e6; return hh < 1 ? 'agora' : hh < 24 ? `há ${Math.round(hh)} h` : `há ${Math.round(hh / 24)} d`; };
    T.textContent = `atualizado ${rel(n.gerado)}`;
    { const pt = n.itens.find((x) => x.lingua === 'pt') || n.itens[0]; if (pt) ultNoticia = `No radar: ${pt.titulo_pt || pt.titulo} (${pt.fonte}).`; }
    const it = n.itens.map((x) => ({ ...x, lingua: x.lingua || 'en' })).filter((x) => st.lingua === 'tudo' || x.lingua === st.lingua);
    lista.innerHTML = it.slice(0, 16).map((x, i) => `<li style="--i:${i}"><a href="${esc(x.link)}" target="_blank" rel="noopener"${x.titulo_pt ? ` title="${esc(x.titulo)}"` : ''}><span class="mono tg"><em>${x.lingua.toUpperCase()}</em>${esc(x.tag || '')}</span><span class="tt">${esc(x.titulo_pt || x.titulo)}</span><span class="mono fo">${esc(x.fonte)} · ${rel(x.data)}</span></a></li>`).join('') || '<li class="hl__k mono" style="padding:12px 0">nada nessa língua agora</li>';
    radar.querySelectorAll('.hl__seg[data-ling] button').forEach((b) => b.classList.toggle('on', b.dataset.v === st.lingua));
    clearTimeout(tRadar); tRadar = setTimeout(pintaRadar, 30 * 60000);
  }
  if (radar) radar.addEventListener('click', (e) => { const b = e.target.closest('.hl__seg[data-ling] button'); if (b) { st.lingua = b.dataset.v; salva(); pintaRadar(); } });

  monta(); pintaPerfil(); pintaRadar();
  // incidente que ficou em curso (recarregou a página)
  if (vivo && st.ativo && st.ativo.fim > Date.now()) { const d = C.incidentes.find((x) => x.id === st.ativo.id); if (d) inicia(d, true); }
  else if (st.ativo) { st.ativo = null; salva(); }

  return {
    atualiza,
    vista,
    aba(q) { abaAtual = q; if (q === 'as') { leituraClaude(); pintaSug(); } },
    fim() { fim = true; clearTimeout(tPop); pil.remove(); clearInterval(tInc); clearTimeout(tRel); clearTimeout(tRadar); orbe.fim(); if (orbePop) orbePop.fim(); G.fim(); },
  };
}
