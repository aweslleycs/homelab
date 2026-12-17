// Gamificação do Atlas: XP, níveis, conquistas e sequência de dias. O estado mora no objeto do Atlas
// (localStorage) e é espelhado no servidor (/atlas-api/perfil) para valer no PC e no celular.
export const XP = {
  ex: [0, 20, 30, 40, 60, 80],  // exercício por nível (1 fundamentos … 5 especialista)
  mira: 10,                     // Conferir certo de primeira
  quizCerta: 10, quizPerfeito: 30,
  inc: [0, 100, 200, 350],      // incidente resolvido sozinho, por nível
  ajuda: .3,                    // encerrado sem resolver ou no fim do prazo: 30% da base
  guiado: .6,                   // você resolveu seguindo o modo guiado: 60%
  causa: 50, semDica: 50, rapido: 50,
  missao: 100, seqDia: 10, seqMax: 70,
};

export function nivelDe(niveis, xp) {
  let i = 0; while (i + 1 < niveis.length && xp >= niveis[i + 1][0]) i++;
  const base = niveis[i][0], prox = niveis[i + 1] ? niveis[i + 1][0] : null;
  return { i, nome: niveis[i][1], base, prox, frac: prox ? (xp - base) / (prox - base) : 1, proxNome: niveis[i + 1] ? niveis[i + 1][1] : null };
}

export function criaJogo({ C, st, salva, raiz, esc, hoje }) {
  st.xp = st.xp || 0; st.conq = st.conq || {}; st.xpLog = st.xpLog || [];
  const ouvintes = [];
  const pilha = document.createElement('div'); pilha.className = 'hl__toasts'; pilha.setAttribute('aria-live', 'polite'); raiz.appendChild(pilha);

  function toast(html, tipo = '') {
    const t = document.createElement('div'); t.className = 'hl__toast mono ' + tipo; t.innerHTML = html; pilha.appendChild(t);
    setTimeout(() => t.classList.add('sai'), tipo === 'nivel' ? 4200 : 2600); setTimeout(() => t.remove(), tipo === 'nivel' ? 4800 : 3200);
  }
  function ganha(n, motivo) {
    if (!n) return; const antes = nivelDe(C.niveis, st.xp).i;
    st.xp += Math.round(n); st.xpLog.push({ d: hoje, n: Math.round(n), m: motivo }); if (st.xpLog.length > 300) st.xpLog.splice(0, st.xpLog.length - 300);
    salva(); toast(`<b>+${Math.round(n)} XP</b><span>${esc(motivo)}</span>`);
    const nv = nivelDe(C.niveis, st.xp);
    if (nv.i > antes) setTimeout(() => toast(`<span>subiu de nível</span><b>${esc(nv.nome)}</b>`, 'nivel'), 700);
    ouvintes.forEach((f) => f());
  }
  function conquista(id) {
    if (st.conq[id]) return; const c = C.conquistas.find((x) => x[0] === id); if (!c) return;
    st.conq[id] = hoje; salva(); setTimeout(() => toast(`<span>conquista</span><b>${esc(c[1])}</b><span>${esc(c[2])}</span>`, 'conq'), 400);
    ouvintes.forEach((f) => f());
  }
  // dias com alguma atividade (exercício, quiz ou incidente)
  function sequencia() {
    const dias = new Set([...Object.keys(st.feitos || {}).filter((d) => st.feitos[d].length), ...(st.hist || []).map((x) => x.d), ...st.xpLog.map((x) => x.d)]);
    let seq = 0; const d = new Date(); const fmt = (x) => `${x.getFullYear()}-${String(x.getMonth() + 1).padStart(2, '0')}-${String(x.getDate()).padStart(2, '0')}`;
    if (!dias.has(fmt(d))) d.setDate(d.getDate() - 1);
    while (dias.has(fmt(d))) { seq++; d.setDate(d.getDate() - 1); }
    return seq;
  }
  function confereSequencia() { const s = sequencia(); if (s >= 7) conquista('semana'); if (s >= 30) conquista('ritmo'); return s; }
  const xpHoje = () => st.xpLog.filter((x) => x.d === hoje).reduce((a, x) => a + x.n, 0);
  return {
    ganha, conquista, toast, sequencia, confereSequencia, xpHoje,
    nivel: () => nivelDe(C.niveis, st.xp),
    muda: (f) => ouvintes.push(f),
    fim: () => pilha.remove(),
  };
}
