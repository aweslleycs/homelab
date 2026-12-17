"""Exporta os cursos do trilhas.json para Markdown (cursos/*.md), para ler no GitHub sem subir nada.

O console do homelab (http://localhost:8090/homelab/) continua sendo o lugar de estudar: lá o desafio é conferido,
o exercício conta ponto e o incidente quebra de verdade. Estes arquivos são a mesma matéria, para consulta.
Rodar depois de mudar as aulas:  python cursos/fonte/curriculo.py  e  python cursos/exportar.py
"""
import json, os, re

AQUI = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(AQUI, '..', 'hub', 'html', 'homelab', 'trilhas.json'), encoding='utf-8'))
NIVEIS = D.get('niveisEx') or ['', 'Fundamentos', 'Operação', 'Diagnóstico', 'Avançado', 'Especialista']
TRILHAS = {t['id']: t for t in D['trilhas']}
ORDEM = [t for t in D['formacao']['ordem'] if t in TRILHAS]
TIPO_DESAFIO = {'rx': 'conferido pelo terminal do console', 'num': 'conferido pelo número no Prometheus/Loki', 'auto': 'autoavaliação'}


def cod(c):
    c = str(c)
    return f'```\n{c}\n```' if '\n' in c or len(c) > 90 else f'`{c}`'


def bloco(c):
    return f'\n   ```\n   {c}\n   ```' if c else ''


def aula(e, n):
    L = [f'### {n}. {e["titulo"]}', '', f'*{NIVEIS[e["nivel"]] if e["nivel"] < len(NIVEIS) else ""} · {e["min"]} min · {e["ferramenta"]}*', '']
    if e.get('objetivo'): L += [f'**Objetivo:** {e["objetivo"]}', '']
    if e.get('conceito'): L += ['**Explicação**', '', e['conceito'], '']
    if e.get('passos'):
        L += ['**Faça como eu fiz**', '']
        for i, p in enumerate(e['passos'], 1):
            L.append(f'{i}. {p.get("f", "")}' + bloco(p.get('c')))
            if p.get('p'): L.append(f'   <br>*Por quê:* {p["p"]}')
        L.append('')
    if e.get('veja'): L += [f'**O que você deve ver:** {e["veja"]}', '']
    if e.get('erros'): L += ['**Travei aqui (erros comuns)**', ''] + [f'- {x}' for x in e['erros']] + ['']
    ds = e.get('desafio')
    if ds:
        L += [f'**Desafio** ({TIPO_DESAFIO.get(ds.get("tipo"), "desafio")})', '', ds.get('t', ''), '']
        if ds.get('sol'):
            L += ['<details><summary>Solução</summary>', '', cod(ds['sol']), '', ds.get('por', ''), '', '</details>', '']
    mc = e.get('mc')
    if mc:
        L += ['**Exercício**', '', mc['p'], '']
        L += [f'- {a[0]}' for a in mc['alts']]
        L += ['', '<details><summary>Resposta comentada</summary>', '']
        L += [f'- {"✅" if a[1] else "❌"} **{a[0]}** {a[2]}' for a in mc['alts']]
        L += ['', '</details>', '']
    if e.get('resposta'): L += [f'<details><summary>Resposta da prática</summary>\n\n{e["resposta"]}\n\n</details>', '']
    if e.get('apr'): L += ['**O que aprendemos**', ''] + [f'- {x}' for x in e['apr']] + ['']
    if e.get('alem'): L += [f'**Para ir além:** {e["alem"]}', '']
    return '\n'.join(L)


def curso(tid, pos):
    t = TRILHAS[tid]
    ex = sorted([e for e in D['exercicios'] if e['trilha'] == tid], key=lambda e: (e['nivel'], D['exercicios'].index(e)))
    inc = [i for i in D['incidentes'] if tid in i.get('trilhas', [])]
    L = [f'# Curso {pos}: {t["nome"]}', '', f'{t["desc"][0].upper() + t["desc"][1:]}.', '', f'**Meta:** {t["meta"]}', '',
         f'[← todos os cursos](README.md) · {len(ex)} aulas', '', '## Aulas', '']
    nivel = None
    for i, e in enumerate(ex, 1):
        if e['nivel'] != nivel:
            nivel = e['nivel']; L += [f'#### Nível {nivel} · {NIVEIS[nivel] if nivel < len(NIVEIS) else ""}', '']
        alvo = ancora(f'{i}. ' + e['titulo'])
        L.append(f'{i}. [{e["titulo"]}](#{alvo})')
    L += ['', '---', '']
    L += [aula(e, i) + '\n---\n' for i, e in enumerate(ex, 1)]
    if inc:
        L += ['## Projeto final: incidentes desta área', '', 'Cada um quebra o laboratório de verdade. Ligue pelo console (aba Incidentes) e investigue.', '']
        L += [f'- **{i["titulo"]}** (nível {i["nivel"]}, até {i["min"]} min) · [ver em incidentes.md](incidentes.md#{ancora(i["titulo"])})' for i in inc]
    return '\n'.join(L) + '\n'


def ancora(s):
    s = s.lower().strip()
    s = re.sub(r'[^\w\- ]', '', s, flags=re.U)
    return s.replace(' ', '-')


def incidentes():
    L = ['# Incidentes de treino', '', 'Cada incidente quebra o laboratório de verdade, por um prazo. Quem conserta é você; se o prazo acabar, o Atlas desfaz.',
         'Ligue pelo console (aba **Incidentes**): ele mostra o relato, as dicas, o modo guiado e confere quando o problema some.', '',
         'Leia a resolução só depois de tentar.', '', '[← todos os cursos](README.md)', '']
    for i in sorted(D['incidentes'], key=lambda x: x['nivel']):
        L += [f'## {i["titulo"]}', '', f'*Nível {i["nivel"]} · até {i["min"]} min · áreas: {", ".join(TRILHAS[t]["curto"] for t in i.get("trilhas", []) if t in TRILHAS)}*', '']
        if i.get('relato'): L += [f'> {i["relato"]}', '']
        if i.get('aprende'): L += ['**O que treina:** ' + '; '.join(i['aprende']) + '.', '']
        if i.get('dicas'): L += ['<details><summary>Dicas (uma de cada vez)</summary>', ''] + [f'{n}. {d}' for n, d in enumerate(i['dicas'], 1)] + ['', '</details>', '']
        L += ['<details><summary>Resolução</summary>', '']
        if i.get('causas') and isinstance(i.get('certa'), int): L += [f'**Causa:** {i["causas"][i["certa"]]}', '']
        for n, p in enumerate(i.get('passos', []), 1):
            L.append(f'{n}. **{p.get("t", "")}**: {p.get("d", "")}')
            for k in ('q', 'cmd'):
                if p.get(k): L.append(f'   ```\n   {p[k]}\n   ```')
        if i.get('porque'): L += ['', f'**Por que aconteceu:** {i["porque"]}']
        L += ['', '</details>', '']
    return '\n'.join(L) + '\n'


def leia_me():
    tot = len(D['exercicios'])
    L = [f'# {D["formacao"]["nome"]}', '', D['formacao']['desc'], '',
         f'{len(ORDEM)} cursos, {tot} aulas e {len(D["incidentes"])} incidentes. Cada aula tem 6 atividades: explicação, faça como eu fiz,',
         'desafio (o mesmo problema com outro alvo, sem o comando), para saber mais, exercício e o que aprendemos.', '',
         '**Onde estudar:** no console, em http://localhost:8090/homelab/ (depois de subir o homelab). Lá o desafio é conferido de verdade,',
         'o exercício conta ponto, os incidentes quebram o laboratório e o curso completo gera certificado.',
         'Estas páginas são a mesma matéria para ler no GitHub.', '', '| # | Curso | Aulas | Do que trata |', '|---|---|---|---|']
    for n, tid in enumerate(ORDEM, 1):
        t = TRILHAS[tid]; q = sum(1 for e in D['exercicios'] if e['trilha'] == tid)
        L.append(f'| {n} | [{t["nome"]}]({n:02d}-{tid}.md) | {q} | {t["desc"]} |')
    L += ['', f'Mais: [Incidentes de treino](incidentes.md) · [Preparatório para certificações](certificacoes.md)', '',
          'As aulas são geradas por `fonte/curriculo.py` (com `fonte/aulas_*.py`). Mudou uma aula? Rode `python cursos/fonte/curriculo.py`',
          'e depois `python cursos/exportar.py`.', '']
    return '\n'.join(L)


def certificacoes():
    L = ['# Preparatório para certificações', '', 'No console, a trilha Certificação monta o estudo do dia pelo peso de cada domínio da prova e pela sua taxa de erro,',
         'com quiz e prática no homelab. Os pesos são aproximados: confira sempre o guia oficial da prova.', '', '[← todos os cursos](README.md)', '']
    for c in D['certificacoes']:
        L += [f'## {c.get("nome", c.get("id"))}', '']
        if c.get('prova'): L += [f'Prova: {c["prova"]}', '']
        for dm in c.get('dominios', []):
            L.append(f'- {dm[0]} ({dm[1]}%)' if len(dm) > 1 else f'- {dm[0]}')
        for k in ('guia', 'url', 'link'):
            if c.get(k): L += ['', f'Guia oficial: {c[k]}']
        L.append('')
    return '\n'.join(L) + '\n'


def grava(nome, txt):
    with open(os.path.join(AQUI, nome), 'w', encoding='utf-8', newline='\n') as f: f.write(txt)


grava('README.md', leia_me())
for n, tid in enumerate(ORDEM, 1):
    grava(f'{n:02d}-{tid}.md', curso(tid, n))
grava('incidentes.md', incidentes())
grava('certificacoes.md', certificacoes())
print(f'{len(ORDEM)} cursos, {len(D["exercicios"])} aulas e {len(D["incidentes"])} incidentes exportados')
