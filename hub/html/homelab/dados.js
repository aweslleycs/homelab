// Dados do console: ao vivo (Prometheus pelo proxy do Hub, com login) ou gravação (60 min reais, gravacao.json).
// Página https (pátio publicado) não alcança o servidor de casa: vai direto para a gravação.
const BASE_PADRAO = 'http://localhost:8090';
const AQUI = '/homelab/';   // caminho fixo: no pátio publicado o JS vira um pacote só (publica.py)
const JANELA = 30 * 60, PASSO = 15, TICK = 5000;

export function hubBase() {
  const p = new URLSearchParams(location.search).get('hub');
  if (p) return p.replace(/\/$/, '');
  return location.port === '8090' ? '' : BASE_PADRAO;
}
export const alcancavel = () => !(location.protocol === 'https:' && hubBase().startsWith('http:'));

let Q = null;
async function consultas() { if (!Q) { const j = await (await fetch(AQUI + 'consultas.json')).json(); delete j._; Q = j; } return Q; }

// sonda sem login: só diz se o servidor responde na rede (o /healthz é aberto)
export async function sonda() {
  if (!alcancavel()) return { ok: false, ms: 0, motivo: 'https' };
  const t0 = performance.now(), ctl = new AbortController(), to = setTimeout(() => ctl.abort(), 2500);
  try { await fetch(hubBase() + '/healthz', { mode: 'no-cors', cache: 'no-store', signal: ctl.signal }); return { ok: true, ms: Math.round(performance.now() - t0) }; }
  catch (e) { return { ok: false, ms: 0, motivo: 'rede' }; } finally { clearTimeout(to); }
}

// ---------------- fonte ao vivo ----------------
// servido pelo próprio Hub (porta 8090) a API vem por /hl/…: mesma senha, mas sem a janela nativa de login do navegador
const noHub = () => location.port === '8090' && !new URLSearchParams(location.search).get('hub');
function fonteViva(aut) {
  let loteOk = true;
  const B = hubBase() + (noHub() ? '/hl' : ''), H = { Authorization: aut };
  const pede = async (cam, p, post) => {
    const u = `${B}/prom/api/v1/${cam}`;
    const r = post ? await fetch(u, { method: 'POST', headers: { ...H, 'Content-Type': 'application/x-www-form-urlencoded' }, body: new URLSearchParams(p), cache: 'no-store' })
      : await fetch(`${u}?${new URLSearchParams(p)}`, { headers: H, cache: 'no-store' });
    if (r.status === 401 || r.status === 403) throw Object.assign(new Error('senha'), { tipo: 'senha' });
    const j = await r.json(); if (j.status !== 'success') throw new Error('prom'); return j.data.result;
  };
  // Loki (logs): consulta LogQL de métrica; a resposta vem no mesmo formato do Prometheus (vetor)
  const pedeLoki = async (q) => {
    const r = await fetch(`${B}/loki/api/v1/query?${new URLSearchParams({ query: q })}`, { headers: H, cache: 'no-store' });
    if (r.status === 401 || r.status === 403) throw Object.assign(new Error('senha'), { tipo: 'senha' });
    const j = await r.json(); if (j.status !== 'success' || j.data.resultType !== 'vector') throw new Error('loki'); return j.data.result;
  };
  return {
    modo: 'vivo', pede,
    async historico(q) {
      const fim = Math.floor(Date.now() / 1000), ini = fim - JANELA, out = {};
      await Promise.all(Object.entries(q).filter(([, c]) => c.h).map(async ([k, c]) => {
        const s = {}; (await pede('query_range', { query: c.e, start: ini, end: fim, step: PASSO })).forEach((r) => { s[c.by ? r.metric[c.by] || '_' : '_'] = r.values.map(([t, v]) => [+t, +v]); }); out[k] = s;
      }));
      return out;
    },
    async agora(q) {
      const out = {}, tudo = Object.entries(q), ent = tudo.filter(([, c]) => !c.loki);
      // consultas de log ({ e, loki: true }) vão para o Loki, uma a uma (são poucas: exercício e passo de incidente)
      await Promise.all(tudo.filter(([, c]) => c.loki).map(async ([k, c]) => {
        try { out[k] = (await pedeLoki(c.e)).map((r) => ({ m: r.metric, v: +r.value[1] })); } catch (e) { if (e.tipo) throw e; out[k] = null; }
      }));
      // tudo numa requisição só: cada consulta ganha o rótulo hl_q e as respostas se juntam com "or".
      // Um console fazia ~50 requisições a cada 5 s; agora faz 1. Se o lote falhar (consulta escalar, erro), cai para uma por uma.
      if (ent.length > 1 && loteOk) {
        try {
          const res = await pede('query', { query: ent.map(([, c], n) => `label_replace(${c.e}, "hl_q", "${n}", "", "")`).join(' or ') }, true);
          ent.forEach(([k]) => { out[k] = []; });
          res.forEach((r) => { const n = +r.metric.hl_q, m = { ...r.metric }; delete m.hl_q; if (ent[n]) out[ent[n][0]].push({ m, v: +r.value[1] }); });
          ent.forEach(([k, c]) => { const o = /^\s*(topk|sort_desc)/.test(c.e) ? -1 : /^\s*(bottomk|sort)\b/.test(c.e) ? 1 : 0; if (o) out[k].sort((a, b) => o * (a.v - b.v)); });
          return { t: Date.now() / 1000, v: out };
        } catch (e) { if (e.tipo) throw e; loteOk = false; setTimeout(() => { loteOk = true; }, 60000); }
      }
      let i = 0;
      const vai = async () => { while (i < ent.length) { const [k, c] = ent[i++]; try { out[k] = (await pede('query', { query: c.e })).map((r) => ({ m: r.metric, v: +r.value[1] })); } catch (e) { if (e.tipo) throw e; out[k] = null; } } };
      await Promise.all([vai(), vai(), vai(), vai(), vai()]);   // 5 de cada vez: o servidor é um notebook de 2 núcleos
      return { t: Date.now() / 1000, v: out };
    },
    // atlas-api (no servidor, atrás do mesmo login): notícias, falhas de treino, perfil e Claude
    async atlas(cam, metodo = 'GET', corpo) {
      const o = { method: metodo, headers: { ...H }, cache: 'no-store' };
      if (corpo !== undefined) { o.headers['Content-Type'] = 'application/json'; o.body = JSON.stringify(corpo); }
      const r = await fetch(`${B}/atlas-api/${cam}`, o); if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    },
    // terminal no servidor: pede um bilhete (com o login) e devolve o endereço do WebSocket (vale 30 s, uma vez)
    async terminal(shell, c, l) {
      const r = await fetch(`${B}/term/bilhete`, { headers: H, cache: 'no-store' }); if (!r.ok) throw new Error('HTTP ' + r.status);
      const { bilhete } = await r.json();
      const base = (hubBase() || location.origin).replace(/^http/, 'ws');
      return `${base}/term/ws?b=${encodeURIComponent(bilhete)}&shell=${shell}&c=${c}&l=${l}`;
    },
  };
}

export async function entra(usuario, senha) {
  if (!alcancavel()) throw Object.assign(new Error('https'), { tipo: 'rede' });
  const aut = 'Basic ' + btoa(unescape(encodeURIComponent(`${usuario}:${senha}`)));
  const f = fonteViva(aut);
  try { await f.pede('query', { query: '1' }); }
  catch (e) { if (e.tipo === 'senha') throw e; throw Object.assign(new Error('rede'), { tipo: 'rede' }); }
  try { sessionStorage.setItem('hl_aut', aut); } catch (e) { /* aba anônima */ }
  return f;
}
export function sessaoSalva() { try { const a = sessionStorage.getItem('hl_aut'); return a ? fonteViva(a) : null; } catch (e) { return null; } }
export function sai() { try { sessionStorage.removeItem('hl_aut'); } catch (e) { /* nada */ } }

// ---------------- fonte gravada ----------------
export async function gravacao() {
  const G = await (await fetch(AQUI + 'gravacao.json')).json();
  const t00 = performance.now() / 1000, n = G.n, ini = G.t0, meio = Math.floor((JANELA / PASSO));   // começa com 30 min de passado, toca os 30 seguintes em loop
  const cabeca = () => { const dec = (performance.now() / 1000 - t00) / PASSO; return meio + (dec % (n - 1 - meio)); };
  const val = (arr, p) => { const i = Math.floor(p), f = p - i; return arr[i] + ((arr[Math.min(i + 1, arr.length - 1)] ?? arr[i]) - arr[i]) * f; };
  return {
    modo: 'gravacao', gravado: G.gravado,
    relogio() { return ini + cabeca() * PASSO; },
    async historico(q) {
      const p = cabeca(), i0 = Math.max(0, Math.floor(p) - meio), out = {};
      for (const [k, s] of Object.entries(G.serie)) { out[k] = {}; for (const [ch, arr] of Object.entries(s)) { const a = []; for (let i = i0; i <= Math.floor(p); i++) if (arr[i] != null) a.push([ini + i * PASSO, arr[i]]); out[k][ch] = a; } }
      return out;
    },
    async agora(q) {
      const p = cabeca(), out = {};
      for (const k of Object.keys(q)) {
        const s = G.serie[k], a = G.agora[k];
        if (s) out[k] = Object.entries(s).map(([ch, arr]) => { const b = (a || []).find((x) => (q[k].by ? x.m[q[k].by] : '_') === ch || !q[k].by); return { m: b ? b.m : (q[k].by ? { [q[k].by]: ch } : {}), v: val(arr, p) }; });
        else out[k] = a || [];
      }
      return { t: ini + p * PASSO, v: out };
    },
    async atlas() { throw new Error('só ao vivo'); },
    async terminal() { throw new Error('só ao vivo'); },
  };
}

// ---------------- o laço: histórico uma vez, depois um quadro a cada 5 s ----------------
export async function liga(fonte, cb, erro) {
  const q = await consultas();
  const hist = await fonte.historico(q);
  let parado = false, timer = 0, ultT = 0;
  const passo = async () => {
    if (parado) return;
    if (document.hidden) { timer = setTimeout(passo, TICK); return; }   // aba em segundo plano: não pesa no servidor
    try {
      const a = await fonte.agora(q);
      if (a.t < ultT - 1) Object.assign(hist, await fonte.historico(q));   // a gravação deu a volta: recomeça o histórico
      ultT = a.t;
      for (const [k, c] of Object.entries(q)) if (c.h && a.v[k]) {
        const s = hist[k] || (hist[k] = {});
        a.v[k].forEach((r) => { const ch = c.by ? r.m[c.by] || '_' : '_'; const arr = s[ch] || (s[ch] = []); arr.push([a.t, r.v]); while (arr.length && arr[0][0] < a.t - JANELA) arr.shift(); });
      }
      if (!parado) cb({ t: a.t, v: a.v, h: hist, q });
    } catch (e) { if (erro) erro(e); }
    if (!parado) timer = setTimeout(passo, TICK);
  };
  const volta = () => { if (!document.hidden && !parado) { clearTimeout(timer); passo(); } };
  document.addEventListener('visibilitychange', volta);
  passo();
  return () => { parado = true; clearTimeout(timer); document.removeEventListener('visibilitychange', volta); };
}
export const um = (res, d = NaN) => (res && res.length ? res[0].v : d);
export const porChave = (res, k) => { const o = {}; (res || []).forEach((r) => { o[r.m[k] || '_'] = r.v; }); return o; };
