// Terminal do Atlas: PowerShell ou cmd de verdade, no servidor, num painel embaixo do Atlas.
// O serviço fica no servidor (terminal/terminal.py); aqui é só a tela (xterm.js) e a conversa pelo WebSocket.
// Colar no terminal escreve o comando SEM o Enter: quem roda é você.
// Quando você aperta Enter, o painel avisa o Atlas (evento 'hl:linha') para marcar o passo como feito.

const XV = '5.5.0', FV = '0.10.0';
let libs = null;
async function carrega() {
  if (libs) return libs;
  if (!document.querySelector('link[data-xterm]')) {
    const l = document.createElement('link'); l.rel = 'stylesheet'; l.dataset.xterm = '1';
    l.href = `https://cdn.jsdelivr.net/npm/@xterm/xterm@${XV}/css/xterm.css`; document.head.appendChild(l);
  }
  const [x, f] = await Promise.all([import(`https://cdn.jsdelivr.net/npm/@xterm/xterm@${XV}/+esm`), import(`https://cdn.jsdelivr.net/npm/@xterm/addon-fit@${FV}/+esm`)]);
  libs = { Terminal: x.Terminal, FitAddon: f.FitAddon };
  return libs;
}

const escuro = () => document.documentElement.classList.contains('escuro');
const tema = () => (escuro()
  ? { background: '#0b0b0d', foreground: '#e6e6e1', cursor: '#ff3d5c', cursorAccent: '#0b0b0d', selectionBackground: 'rgba(236,236,232,.22)', black: '#1b1b1f', brightBlack: '#5f5f5a', red: '#ff5c74', brightRed: '#ff7a8e', green: '#4fd39a', brightGreen: '#6fe3b0', yellow: '#f0b84a', brightYellow: '#f5ca6e', blue: '#7aa7ff', brightBlue: '#9bbcff', magenta: '#c99bff', brightMagenta: '#d9b6ff', cyan: '#5fd0d8', brightCyan: '#86e0e6', white: '#d8d8d2', brightWhite: '#ffffff' }
  : { background: '#fbfbf9', foreground: '#1a1a1c', cursor: '#ff2b4e', cursorAccent: '#fbfbf9', selectionBackground: 'rgba(12,12,13,.16)', black: '#1a1a1c', brightBlack: '#74746d', red: '#d9183a', brightRed: '#ff2b4e', green: '#1f8a5c', brightGreen: '#1f9d6b', yellow: '#a86b00', brightYellow: '#c27c00', blue: '#2456c9', brightBlue: '#3b6fe0', magenta: '#8a3fc9', brightMagenta: '#9d52dc', cyan: '#0f7f8a', brightCyan: '#14939f', white: '#74746d', brightWhite: '#0c0c0d' });

export function criaTerminal({ casa, fonte, vivo, esc }) {
  const el = document.createElement('section');
  el.className = 'hl__term'; el.hidden = true; el.setAttribute('aria-label', 'Terminal no servidor');
  el.innerHTML = `
    <div class="hl__termPuxa" title="Arraste para mudar a altura" aria-hidden="true"></div>
    <div class="hl__termCab mono">
      <b>Terminal</b><span class="hl__termOnde">no servidor</span>
      <div class="hl__seg hl__termShell" role="group" aria-label="Shell"><button type="button" data-sh="powershell" class="on">PowerShell</button><button type="button" data-sh="cmd">cmd</button></div>
      <span class="hl__termEst"><span class="hl__ponto"></span><em>desligado</em></span>
      <div class="hl__dir"><button type="button" class="hl__link mono" data-t="dicas" aria-expanded="false">atalhos</button><button type="button" class="hl__link mono" data-t="limpa">limpar</button><button type="button" class="hl__link mono" data-t="reconecta">reconectar ↻</button><button type="button" class="hl__sair mono" data-t="fecha">Fechar ✕</button></div>
    </div>
    <p class="hl__termDicas mono" hidden>Enter roda · ↑ ↓ repetem comandos anteriores · Tab completa nomes · Ctrl+C interrompe (com texto selecionado, copia) · Ctrl+V cola · cls limpa · o PowerShell abre em C:\\homelab-sre</p>
    <div class="hl__termCorpo"></div>
    <div class="hl__termFora" hidden></div>`;
  casa.appendChild(el);
  const $ = (s) => el.querySelector(s);
  let term = null, fit = null, ws = null, shell = 'powershell', linha = '', confiavel = true, pronto = null, abrindo = null;

  const estado = (t, cls) => { $('.hl__termEst em').textContent = t; $('.hl__termEst .hl__ponto').className = `hl__ponto ${cls || ''}`; };
  const fora = (html) => { const f = $('.hl__termFora'); f.hidden = !html; f.innerHTML = html || ''; };

  async function monta() {
    if (term) return;
    const { Terminal, FitAddon } = await carrega();
    term = new Terminal({ fontFamily: '"Geist Mono", ui-monospace, Consolas, monospace', fontSize: 13, lineHeight: 1.25, cursorBlink: true, scrollback: 5000, theme: tema(), allowProposedApi: false, convertEol: false });
    fit = new FitAddon(); term.loadAddon(fit); term.open($('.hl__termCorpo'));
    // Ctrl+C com seleção copia (como no Windows Terminal); Ctrl+V deixa o navegador colar
    term.attachCustomKeyEventHandler((e) => {
      if (e.type !== 'keydown') return true;
      if (e.ctrlKey && !e.shiftKey && e.key.toLowerCase() === 'c' && term.hasSelection()) { navigator.clipboard && navigator.clipboard.writeText(term.getSelection()).catch(() => {}); term.clearSelection(); return false; }
      if (e.ctrlKey && e.key.toLowerCase() === 'v') return false;
      return true;
    });
    term.onData((d) => { envia(d); acompanha(d); });
    new ResizeObserver(() => ajusta()).observe($('.hl__termCorpo'));
    new MutationObserver(() => { term.options.theme = tema(); }).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
  }
  let tAj = 0;
  function ajusta() { clearTimeout(tAj); tAj = setTimeout(() => { if (!term || el.hidden) return; try { fit.fit(); } catch (e) { return; } if (ws && ws.readyState === 1) ws.send(JSON.stringify({ t: 'tam', c: term.cols, l: term.rows })); }, 60); }
  function envia(d) { if (ws && ws.readyState === 1) ws.send(JSON.stringify({ t: 'in', d })); }

  // acompanha a linha que está sendo digitada, para saber qual comando foi rodado
  function acompanha(d) {
    for (const ch of d.includes('\x1b') ? [d] : d) {
      if (ch.startsWith('\x1b')) {   // setas e Home/End: a linha deixa de ser conhecida; avisos do próprio terminal (foco, cursor) não contam
        if (/^\x1b(\[|O)([ABCDHF]|\d+~)/.test(ch)) confiavel = false;
        continue;
      }
      if (ch === '\t') { confiavel = false; continue; }   // Tab completa nomes: o texto final muda
      if (ch === '\r') { if (confiavel && linha.trim()) casa.dispatchEvent(new CustomEvent('hl:linha', { detail: linha.trim(), bubbles: true })); linha = ''; confiavel = true; continue; }
      if (ch === '\x7f' || ch === '\b') { linha = linha.slice(0, -1); continue; }
      if (ch === '\x03') { linha = ''; confiavel = true; continue; }
      if (ch >= ' ') linha += ch;
    }
  }

  async function conecta() {
    if (!vivo) { estado('só ao vivo'); fora('<p>O terminal só funciona ao vivo, logado no Hub. Na gravação não há servidor para conversar.</p>'); return false; }
    if (abrindo) return abrindo;
    abrindo = (async () => {
      await monta(); fit.fit();
      if (ws) { try { ws.close(); } catch (e) { /* nada */ } ws = null; }
      estado('conectando…'); fora('');
      let url;
      try { url = await fonte.terminal(shell, term.cols, term.rows); } catch (e) {
        estado('desligado');
        fora(`<p>O serviço do terminal não respondeu (${esc(e.message)}).</p><p>Ele roda no servidor como a tarefa agendada <code>HomelabTerminal</code>. Para ligar: <code>Start-ScheduledTask HomelabTerminal</code> no servidor.</p>`);
        return false;
      }
      return await new Promise((ok) => {
        const s = new WebSocket(url); ws = s; let abriu = false;
        pronto = new Promise((r) => { s.addEventListener('message', () => r(), { once: true }); });
        s.onopen = () => { abriu = true; estado(shell === 'cmd' ? 'cmd · conectado' : 'PowerShell · conectado', 'verde'); term.reset(); linha = ''; confiavel = true; ajusta(); ok(true); };
        s.onmessage = (m) => term.write(typeof m.data === 'string' ? m.data : new Uint8Array(m.data));
        s.onclose = (e) => {
          if (ws !== s) return;
          ws = null; estado('desligado');
          if (!abriu) { fora('<p>O servidor recusou a conexão. Tente "reconectar".</p>'); ok(false); return; }
          term.write(`\r\n\x1b[90m— terminal encerrado${e.reason ? ` (${e.reason})` : ''}. "reconectar" abre outro —\x1b[0m\r\n`);
        };
      });
    })();
    try { return await abrindo; } finally { abrindo = null; }
  }

  async function abre(sh) {
    if (sh && sh !== shell) { shell = sh; el.querySelectorAll('[data-sh]').forEach((b) => b.classList.toggle('on', b.dataset.sh === shell)); if (ws) { const v = ws; ws = null; v.close(); } }
    el.hidden = false; casa.classList.add('comTerm');
    await monta(); ajusta();
    if (!ws) await conecta();
    term && term.focus();
  }
  function fecha() { el.hidden = true; casa.classList.remove('comTerm'); }

  // escreve o comando no terminal, sem Enter: você confere e roda
  async function cola(txt) {
    await abre();
    if (!ws || ws.readyState !== 1) return false;
    await Promise.race([pronto, new Promise((r) => setTimeout(r, 2500))]);
    if (linha && confiavel) envia('\x7f'.repeat(linha.length));   // apaga o que estava digitado pela metade
    envia(txt); linha = txt; confiavel = true; term.focus();
    return true;
  }

  el.addEventListener('click', (e) => {
    const sh = e.target.closest('[data-sh]'); if (sh) { abre(sh.dataset.sh); return; }
    const t = e.target.closest('[data-t]'); if (!t) return;
    if (t.dataset.t === 'fecha') fecha();
    if (t.dataset.t === 'limpa' && term) { term.clear(); term.focus(); }
    if (t.dataset.t === 'reconecta') { if (ws) { const v = ws; ws = null; v.close(); } conecta().then(() => term && term.focus()); }
    if (t.dataset.t === 'dicas') { const p = $('.hl__termDicas'); p.hidden = !p.hidden; t.setAttribute('aria-expanded', String(!p.hidden)); ajusta(); }
  });
  // arrastar a borda de cima muda a altura (fica salva)
  const puxa = $('.hl__termPuxa');
  try { const h = +localStorage.getItem('hl-term-h'); if (h > 120) casa.style.setProperty('--termH', `${h}px`); } catch (e) { /* nada */ }
  puxa.addEventListener('pointerdown', (e) => {
    e.preventDefault(); puxa.setPointerCapture(e.pointerId);
    const r = casa.getBoundingClientRect();
    const mv = (ev) => { const h = Math.max(140, Math.min(r.height - 120, r.bottom - ev.clientY)); casa.style.setProperty('--termH', `${h}px`); ajusta(); };
    const up = () => { puxa.removeEventListener('pointermove', mv); try { localStorage.setItem('hl-term-h', parseInt(getComputedStyle(casa).getPropertyValue('--termH'), 10) || ''); } catch (er) { /* nada */ } };
    puxa.addEventListener('pointermove', mv); puxa.addEventListener('pointerup', up, { once: true });
  });

  return { abre, fecha, cola, get aberto() { return !el.hidden; }, el };
}
