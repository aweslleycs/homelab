# Curso 7: Monitoramento e alertas

Zabbix, regras do Prometheus, Grafana e Alertmanager.

**Meta:** Escrever alertas que acordam só quando precisa: sintomas, limiares, testes e rotas de aviso.

[← todos os cursos](README.md) · 12 aulas

## Aulas

#### Nível 1 · Fundamentos

1. [Uptime da máquina](#1-uptime-da-máquina)
2. [Sondas dos serviços](#2-sondas-dos-serviços)
3. [Hosts e problemas no Zabbix](#3-hosts-e-problemas-no-zabbix)
#### Nível 2 · Operação

4. [Ler uma regra de alerta](#4-ler-uma-regra-de-alerta)
5. [Trigger de CPU no Zabbix](#5-trigger-de-cpu-no-zabbix)
6. [Alerta no Grafana](#6-alerta-no-grafana)
#### Nível 3 · Diagnóstico

7. [Alerta bom x alerta ruim](#7-alerta-bom-x-alerta-ruim)
8. [for, keep_firing_for e alerta que pisca](#8-for-keep_firing_for-e-alerta-que-pisca)
#### Nível 4 · Avançado

9. [Testar uma regra antes de subir](#9-testar-uma-regra-antes-de-subir)
10. [Zabbix: template próprio e descoberta](#10-zabbix-template-próprio-e-descoberta)
#### Nível 5 · Especialista

11. [Alertmanager: rotas, agrupamento e silêncio](#11-alertmanager-rotas-agrupamento-e-silêncio)
12. [Alerta de SLO por burn rate](#12-alerta-de-slo-por-burn-rate)

---

### 1. Uptime da máquina

*Fundamentos · 5 min · prometheus*

**Objetivo:** Calcular há quanto tempo o notebook está ligado.

**Explicação**

Muitas métricas são timestamps (segundos desde 1970). time() é a hora atual do Prometheus. A diferença dá a idade de alguma coisa: boot, último backup, última coleta.

**Faça como eu fiz**

1. A hora do boot:
   ```
   windows_system_boot_time_timestamp
   ```
   <br>*Por quê:* Um número grande: segundos desde 1/1/1970.
2. Há quanto tempo, em horas:
   ```
   (time() - windows_system_boot_time_timestamp)/3600
   ```
   <br>*Por quê:* time() - boot = segundos ligado; / 3600 = horas.

**O que você deve ver:** As horas desde o último reinício do servidor.

**Travei aqui (erros comuns)**

- Esquecer o /3600 e ler segundos como horas.

**Desafio** (conferido pelo número no Prometheus/Loki)

Há quantos dias (não horas) a máquina está ligada?

<details><summary>Solução</summary>

`(time() - windows_system_boot_time_timestamp) / 86400`

Um dia tem 86400 segundos.

</details>

**Exercício**

O que (time() - windows_system_boot_time_timestamp) / 3600 calcula?

- Há quantas horas a máquina ligou.
- Quantas vezes a máquina reiniciou.
- O uso de CPU desde o boot.

<details><summary>Resposta comentada</summary>

- ✅ **Há quantas horas a máquina ligou.** Isso: hora atual menos a hora do boot, em segundos, dividida por 3600.
- ❌ **Quantas vezes a máquina reiniciou.** Contagem de reinícios seria outra métrica. Aqui é uma diferença de horários.
- ❌ **O uso de CPU desde o boot.** Não há CPU na conta: só dois horários.

</details>

<details><summary>Resposta da prática</summary>

(time() - windows_system_boot_time_timestamp)/3600

</details>

**O que aprendemos**

- Muitas métricas são timestamps (segundos desde 1970).
- time() é a hora atual do Prometheus.
- time() − timestamp = idade de alguma coisa (boot, backup, coleta).

---

### 2. Sondas dos serviços

*Fundamentos · 10 min · prometheus*

**Objetivo:** Ver como o blackbox exporter mede se cada serviço está no ar, de fora para dentro.

**Explicação**

O blackbox faz o que o cliente faria: abre a URL e mede. probe_success diz se deu certo (1 ou 0); probe_duration_seconds diz quanto demorou. Mede o serviço de fora, sem precisar que ele exponha métrica nenhuma.

**Faça como eu fiz**

1. Quem está no ar:
   ```
   probe_success{job="hub-services"}
   ```
   <br>*Por quê:* Uma série por serviço do Hub.
2. Quanto cada um demora:
   ```
   probe_duration_seconds{job="hub-services"}
   ```
   <br>*Por quê:* Inclui DNS, conexão e resposta.
3. Qual serviço responde mais devagar?
   ```
   topk(1, probe_duration_seconds{job="hub-services"})
   ```
   <br>*Por quê:* topk(1, …) responde direto.

**O que você deve ver:** Todos com 1 e tempos de milissegundos.

**Travei aqui (erros comuns)**

- Achar que up do blackbox = serviço no ar: up diz que o blackbox respondeu; probe_success diz se o serviço respondeu.

**Desafio** (conferido pelo número no Prometheus/Loki)

Quantos serviços o blackbox está sondando no job hub-services?

<details><summary>Solução</summary>

`count(probe_success{job="hub-services"})`

Uma série por serviço sondado; count conta.

</details>

**Exercício**

O que o blackbox exporter mede que o próprio serviço não mede?

- Se o serviço responde de fora, como o cliente veria.
- A memória usada pelo serviço.
- Quantas linhas de log o serviço escreveu.

<details><summary>Resposta comentada</summary>

- ✅ **Se o serviço responde de fora, como o cliente veria.** Isso. Ele abre a URL e mede, sem o serviço precisar expor métrica.
- ❌ **A memória usada pelo serviço.** Isso vem de dentro (cAdvisor, exportadores).
- ❌ **Quantas linhas de log o serviço escreveu.** Log é com o Loki.

</details>

**O que aprendemos**

- O blackbox testa o serviço de fora para dentro.
- probe_success: 1 deu certo, 0 falhou.
- probe_duration_seconds: quanto a resposta demorou.

---

### 3. Hosts e problemas no Zabbix

*Fundamentos · 10 min · Z*

**Objetivo:** Navegar pelo Zabbix: hosts, problemas e dados recentes.

**Explicação**

O Zabbix trabalha com hosts (máquinas), itens (o que coletar), triggers (quando é problema) e templates (pacotes de itens e triggers prontos). O agente 2 roda no host homelab e coleta Windows e Docker. Os 8 hosts de demonstração estão desativados de propósito.

**Faça como eu fiz**

1. Monitoring → Problems.
   <br>*Por quê:* Os problemas abertos agora, por severidade.
2. Monitoring → Hosts: veja a disponibilidade (ícone ZBX verde) de cada host.
   <br>*Por quê:* ZBX verde = o agente responde.
3. Abra Latest data do host homelab e ache a CPU.
   <br>*Por quê:* Latest data mostra o último valor de cada item. Filtre por "cpu".
4. Data collection → Hosts → homelab → Templates: quais templates ele usa?
   <br>*Por quê:* É dali que vêm os itens e triggers do host.

**O que você deve ver:** O host homelab disponível e alguns itens de CPU e Docker com valores recentes.

**Travei aqui (erros comuns)**

- Reativar os hosts demo sem ligar o mock: eles ficam vermelhos e enchem a tela de problemas.

**Desafio** (desafio)

No Zabbix, quantos itens o host homelab coleta e qual o item de memória?

<details><summary>Solução</summary>

```
Data collection › Hosts › homelab › Items (o número aparece ao lado); procure “memory” no filtro.
```

Itens são o que o Zabbix coleta; o filtro poupa rolagem.

</details>

**Exercício**

No Zabbix, o que é um template?

- Um pacote de itens e triggers prontos que se aplica a vários hosts.
- Um modelo de dashboard.
- Um host desativado.

<details><summary>Resposta comentada</summary>

- ✅ **Um pacote de itens e triggers prontos que se aplica a vários hosts.** Isso. É como o Zabbix escala: define uma vez, usa em mil hosts.
- ❌ **Um modelo de dashboard.** Dashboards são outra coisa. Template define o que coletar e quando é problema.
- ❌ **Um host desativado.** Host desativado é só um host com a coleta parada.

</details>

**O que aprendemos**

- Host é a máquina; item é o que coletar; trigger é quando vira problema.
- Template reúne itens e triggers para reaproveitar.
- Monitoring → Problems mostra o que está errado agora.

---

### 4. Ler uma regra de alerta

*Operação · 15 min · prometheus*

**Objetivo:** Entender a regra BalcaoErros5xx linha por linha e calcular quanto ela demora para tocar.

**Explicação**

Uma regra tem expr (a condição), for (a duração), labels (gravidade, time) e annotations (o texto humano). O tempo até tocar = tempo até a expr ficar verdadeira + for + intervalo de avaliação.

**Faça como eu fiz**

1. Prometheus → Alerts → BalcaoErros5xx. Leia expr, for, labels e annotations.
2. Rode a expr na aba Query e veja o valor agora.
   <br>*Por quê:* Uma regra que devolve vazio está inactive.
3. Responda: com rate de 2m, for de 1m e avaliação a cada 15 s, quanto tempo depois do primeiro 5xx o alerta toca?
   <br>*Por quê:* O rate precisa de parte da janela para refletir o erro, depois o for conta 1 min, e a avaliação soma até 15 s.

**O que você deve ver:** A regra com expr baseada em taxa de 5xx acima de 5%.

**Travei aqui (erros comuns)**

- Esquecer que o rate também atrasa: a janela de 2m suaviza o começo do problema.

**Desafio** (desafio)

Leia a regra BalcaoLatenciaAlta e calcule quanto tempo depois de o p95 passar do limite ela toca.

<details><summary>Solução</summary>

`Janela do rate + for + intervalo de avaliação, como na aula.`

A mesma conta vale para qualquer regra.

</details>

**Exercício**

Com rate de 2m, for de 1m e avaliação a cada 15 s, o alerta toca em torno de quanto tempo depois do primeiro erro?

- Uns 2 a 3 minutos: a taxa precisa subir, depois esperar o for e a próxima avaliação.
- Na hora, no primeiro erro.
- Só depois de 15 minutos.

<details><summary>Resposta comentada</summary>

- ✅ **Uns 2 a 3 minutos: a taxa precisa subir, depois esperar o for e a próxima avaliação.** Isso. Tempo até tocar = expressão ficar verdadeira + for + intervalo de avaliação.
- ❌ **Na hora, no primeiro erro.** A janela do rate e o for existem justamente para não tocar no primeiro erro.
- ❌ **Só depois de 15 minutos.** Nenhum dos tempos da regra chega perto disso.

</details>

<details><summary>Resposta da prática</summary>

Na prática de 1,5 a 3 minutos: o rate leva parte da janela para passar de 5%, mais o for de 1 min, mais até 15 s de avaliação.

</details>

**O que aprendemos**

- Uma regra tem expr, for, labels e annotations.
- Atraso até tocar = condição verdadeira + for + avaliação.
- Rodar a expr na aba Query mostra o valor de agora.

---

### 5. Trigger de CPU no Zabbix

*Operação · 20 min · Z*

**Objetivo:** Criar uma trigger que avisa CPU acima de 90% por 5 minutos.

**Explicação**

Trigger é uma expressão sobre os dados de um item. Funções como avg, min e last olham uma janela. Usar avg em 5 minutos evita disparar por um pico curto, igual ao for do Prometheus.

**Faça como eu fiz**

1. Data collection → Hosts → homelab → Triggers → Create trigger.
2. Expressão (use o botão Add para montar):
   ```
   avg(/homelab/system.cpu.util,5m)>90
   ```
   <br>*Por quê:* avg da utilização de CPU nos últimos 5 minutos acima de 90.
3. Severidade High. Em Recovery expression, use < 80.
   <br>*Por quê:* Recuperar abaixo de 80 evita o pisca-pisca quando a CPU fica em volta de 90 (histerese).
4. Ligue o incidente "Servidor engasgando" e veja o problema aparecer em Monitoring → Problems.

**O que você deve ver:** A trigger criada e, durante o incidente, um problema High.

**Travei aqui (erros comuns)**

- Usar last() e receber alarme a cada pico de 1 coleta.

**Desafio** (desafio)

Crie uma trigger de memória: avisa se o uso de memória ficar acima de 90% por 5 minutos.

<details><summary>Solução</summary>

`avg(/homelab/vm.memory.utilization,5m)>90, severidade High, recovery < 85.`

Mesma ideia da CPU: média na janela evita alarme por pico.

</details>

**Exercício**

Por que usar avg(...,5m) > 90 em vez de last(...) > 90 numa trigger de CPU?

- Para não disparar por um pico curto: só avisa se ficar alto em média por 5 minutos.
- Porque last não existe no Zabbix.
- Para a trigger ficar mais rápida.

<details><summary>Resposta comentada</summary>

- ✅ **Para não disparar por um pico curto: só avisa se ficar alto em média por 5 minutos.** Isso. É o mesmo papel do for no Prometheus.
- ❌ **Porque last não existe no Zabbix.** last existe. A diferença é olhar uma janela em vez de um ponto.
- ❌ **Para a trigger ficar mais rápida.** Fica mais lenta, de propósito, para evitar alarme falso.

</details>

**O que aprendemos**

- Trigger é uma expressão sobre os dados de um item.
- avg, min e last olham uma janela ou um ponto.
- Recovery expression (< 80) evita o problema piscar.

---

### 6. Alerta no Grafana

*Operação · 15 min · grafana*

**Objetivo:** Criar uma regra de alerta no Grafana para o disco C: acima de 90%.

**Explicação**

O Grafana também avalia alertas: consulta, reduz a um número, compara com o limiar, e espera o pending period. Útil quando a regra depende de várias fontes ou quando o time vive no Grafana.

**Faça como eu fiz**

1. Grafana → Alerting → Alert rules → New alert rule. Fonte Prometheus.
2. Consulta:
   ```
   100 * (1 - windows_logical_disk_free_bytes{volume="C:"} / windows_logical_disk_size_bytes{volume="C:"})
   ```
   <br>*Por quê:* Porcentagem usada do C:.
3. Threshold acima de 90, avaliação a cada 1m, pending period 5m. Pasta "Treino".
4. Teste com o botão Preview: a regra mostra Normal e o valor atual.

**O que você deve ver:** A regra Normal, com o valor do disco no preview.

**Travei aqui (erros comuns)**

- Esquecer o pending period e disparar com uma leitura só.

**Desafio** (desafio)

Crie no Grafana um alerta para o p95 do Balcão acima de 800 ms por 3 minutos.

<details><summary>Solução</summary>

`Consulta do p95, Threshold > 800, pending 3m, pasta Treino.`

Mesmo caminho da aula com outra consulta.

</details>

**Exercício**

O que o pending period faz num alerta do Grafana?

- Espera a condição ficar verdadeira por um tempo antes de disparar.
- Define de quanto em quanto tempo a regra é avaliada.
- Silencia o alerta por um período.

<details><summary>Resposta comentada</summary>

- ✅ **Espera a condição ficar verdadeira por um tempo antes de disparar.** Isso. É o for do Prometheus com outro nome.
- ❌ **Define de quanto em quanto tempo a regra é avaliada.** Isso é o intervalo de avaliação, outro campo.
- ❌ **Silencia o alerta por um período.** Silêncio é configuração de notificação, não da regra.

</details>

**O que aprendemos**

- O Grafana avalia: consulta → reduce → threshold → pending.
- Preview mostra o valor atual e o estado antes de salvar.
- Serve quando o time vive no Grafana ou a regra usa várias fontes.

---

### 7. Alerta bom x alerta ruim

*Diagnóstico · 20 min · prometheus*

**Objetivo:** Revisar os 16 alertas do homelab e separar sintoma de causa.

**Explicação**

Alerta que acorda alguém tem que indicar sofrimento do cliente (sintoma): erro, lentidão, serviço fora. Causa (CPU alta, disco 80%) vira aviso ou painel: CPU em 95% com o cliente feliz não é emergência. Cada alerta precisa ter uma ação: se ninguém faz nada quando ele toca, apague.

**Faça como eu fiz**

1. Prometheus → Alerts: liste as 16 regras num papel.
2. Classifique cada uma: sintoma (o cliente sente) ou causa (pode levar a problema).
   <br>*Por quê:* BalcaoErros5xx é sintoma; CPU alta é causa.
3. Para cada uma, escreva a ação de quem recebe.
   <br>*Por quê:* Se a ação é "olhar e esperar", é aviso, não página.
4. Escolha uma regra para mudar (limiar, for ou severidade) e justifique em uma linha.

**O que você deve ver:** Uma lista com sintoma/causa e ação para cada alerta.

**Travei aqui (erros comuns)**

- Manter alerta que dispara toda semana e todo mundo ignora: ensina o time a ignorar alertas.

**Desafio** (desafio)

Escolha um alerta de causa e reescreva como sintoma (o que o cliente sente).

<details><summary>Solução</summary>

`Ex.: em vez de “CPU acima de 85%”, alertar no p95 acima de 800 ms.`

Sintoma acorda; causa vira painel.

</details>

**Exercício**

Qual destes alertas deveria acordar alguém de madrugada?

- Clientes recebendo erro acima de 5% (sintoma).
- CPU do servidor em 95% (causa).
- Disco em 80%.

<details><summary>Resposta comentada</summary>

- ✅ **Clientes recebendo erro acima de 5% (sintoma).** Isso. Alerta que acorda tem que indicar sofrimento do cliente.
- ❌ **CPU do servidor em 95% (causa).** Com o cliente feliz, CPU alta é aviso ou painel, não emergência.
- ❌ **Disco em 80%.** Importante, mas dá para tratar de manhã: vira ticket.

</details>

**O que aprendemos**

- Sintoma (o cliente sente) acorda; causa vira aviso ou painel.
- Todo alerta precisa ter uma ação para quem recebe.
- Se ninguém faz nada quando toca, apague o alerta.

---

### 8. for, keep_firing_for e alerta que pisca

*Diagnóstico · 15 min · prometheus*

**Objetivo:** Evitar alerta que liga e desliga sem parar (flapping).

**Explicação**

Uma métrica que oscila em volta do limiar faz o alerta piscar: firing, resolved, firing. Três remédios: janela maior no rate (suaviza), for maior (exige duração) e keep_firing_for (segura o firing um tempo depois que a condição some).

**Faça como eu fiz**

1. Veja como o 5xx oscila com janelas diferentes:
   ```
   100*sum(rate(balcao_http_requests_total{status=~"5.."}[1m]))/clamp_min(sum(rate(balcao_http_requests_total[1m])),0.001)
   ```
   <br>*Por quê:* Compare [1m] e [5m] no gráfico: a de 5m é bem mais lisa.
2. Leia no rules.yml se alguma regra usa keep_firing_for.
   <br>*Por quê:* keep_firing_for: 5m = depois que a condição some, continua firing por 5 min. Evita o "resolveu, voltou".
3. Desenhe numa folha: métrica oscilando entre 4% e 6% com limiar 5%. Como fica o alerta com for: 0, for: 2m e keep_firing_for: 5m?

**O que você deve ver:** A diferença de suavidade entre as janelas.

**Travei aqui (erros comuns)**

- Resolver flapping só subindo o limiar: o alerta para de pegar o problema real.

**Desafio** (desafio)

Mude a janela do rate de 1m para 5m na consulta de 5xx e descreva o que acontece com as oscilações.

<details><summary>Solução</summary>

`Com 5m a linha fica mais suave e o alerta pisca menos, mas demora mais para perceber.`

Janela maior = menos ruído, mais atraso.

</details>

**Exercício**

Um alerta liga e desliga sem parar. Qual destes ajuda?

- keep_firing_for, que segura o firing um tempo depois que a condição some.
- Diminuir o for para 0.
- Avaliar a regra com mais frequência.

<details><summary>Resposta comentada</summary>

- ✅ **keep_firing_for, que segura o firing um tempo depois que a condição some.** Isso. Janela maior no rate e for maior também ajudam.
- ❌ **Diminuir o for para 0.** Com for 0, cada pico vira alerta: piora o pisca-pisca.
- ❌ **Avaliar a regra com mais frequência.** Avaliar mais vezes pega ainda mais oscilações.

</details>

**O que aprendemos**

- Métrica oscilando em volta do limiar faz o alerta piscar (flapping).
- Remédios: janela maior, for maior e keep_firing_for.
- Desenhar o cenário no papel ajuda a escolher.

---

### 9. Testar uma regra antes de subir

*Avançado · 25 min · prometheus*

**Objetivo:** Validar a sintaxe e escrever teste de unidade para uma regra de alerta com promtool.

**Explicação**

promtool vem com o Prometheus. check rules valida o arquivo; test rules roda cenários: você descreve séries no tempo e o que espera do alerta em cada momento. Em empresa, isso roda no CI e impede regra quebrada de chegar em produção.

**Faça como eu fiz**

1. No servidor, valide o arquivo de regras pelo contêiner do Prometheus:
   ```
   docker exec (docker ps -qf name=prometheus) promtool check rules /etc/prometheus/rules.yml
   ```
   <br>*Por quê:* docker ps -qf name=prometheus devolve o id do contêiner. Confira em prometheus.yml (rule_files) o caminho do rules.yml dentro dele.
2. Crie C:\homelab-sre\prometheus\testes.yml com um teste para a BalcaoErros5xx:
   ```
   rule_files: [rules.yml]
evaluation_interval: 15s
tests:
  - interval: 15s
    input_series:
      - series: 'balcao_http_requests_total{status="500",route="/api/pedidos"}'
        values: "0+10x40"
      - series: 'balcao_http_requests_total{status="200",route="/api/pedidos"}'
        values: "0+10x40"
    alert_rule_test:
      - eval_time: 8m
        alertname: BalcaoErros5xx
        exp_alerts:
          - exp_labels: {severity: critical}
   ```
   <br>*Por quê:* input_series descreve as séries ao longo do tempo ("0+10x20" = começa em 0 e soma 10 a cada passo, 20 vezes). alert_rule_test diz o que deve estar firing em cada instante.
3. Rode o teste (ajuste o caminho e a severidade para os da sua regra):
   ```
   docker exec (docker ps -qf name=prometheus) promtool test rules /etc/prometheus/testes.yml
   ```
   <br>*Por quê:* Se a severidade ou os rótulos não baterem, o promtool mostra a diferença.
4. Quebre o teste de propósito (mude o eval_time para 30s) e leia a falha.
   <br>*Por quê:* Teste que nunca falha não testa nada.

**O que você deve ver:** "SUCCESS" no check e no test.

**Travei aqui (erros comuns)**

- O testes.yml fora da pasta montada no contêiner: o promtool não acha o arquivo.

**Desafio** (conferido pelo terminal do console)

Rode os testes de unidade das regras com o promtool.

<details><summary>Solução</summary>

`docker exec (docker ps -qf name=prometheus) promtool test rules /etc/prometheus/testes.yml`

check valida a sintaxe; test valida o comportamento.

</details>

**Exercício**

O que o promtool test rules permite?

- Descrever séries no tempo e conferir se o alerta dispara quando deveria, antes de subir a regra.
- Disparar o alerta de verdade em produção.
- Formatar o rules.yml.

<details><summary>Resposta comentada</summary>

- ✅ **Descrever séries no tempo e conferir se o alerta dispara quando deveria, antes de subir a regra.** Isso. Teste de unidade para alerta, rodando no CI.
- ❌ **Disparar o alerta de verdade em produção.** Nada vai para produção: é tudo simulado.
- ❌ **Formatar o rules.yml.** Formatar não é testar. check rules valida a sintaxe; test rules valida o comportamento.

</details>

**O que aprendemos**

- promtool check rules valida a sintaxe.
- promtool test rules roda cenários com séries inventadas.
- Em empresa isso roda no CI e barra regra quebrada.

---

### 10. Zabbix: template próprio e descoberta

*Avançado · 25 min · Z*

**Objetivo:** Criar um template seu e entender a descoberta automática (LLD).

**Explicação**

Template é como o Zabbix escala: você define itens e triggers uma vez e aplica em mil hosts. LLD (low-level discovery) cria itens sozinho para o que existe no host: cada disco, cada interface, cada container. É assim que o template Docker acha os containers.

**Faça como eu fiz**

1. Data collection → Templates → Create template: "Treino Balcão", grupo Templates.
2. Nele, crie um item HTTP agent que lê http://host.docker.internal:30502/health (a saúde do Balcão, pela borda) a cada 30 s.
   <br>*Por quê:* Item HTTP agent: o próprio servidor Zabbix faz a requisição, sem agente.
3. Crie a trigger: o item não respondeu nas últimas 3 coletas.
   <br>*Por quê:* nodata ou count resolvem. Exige 3 falhas seguidas, não 1.
4. Ligue o template no host homelab e veja os dados em Latest data.
5. Abra o template "Docker by Zabbix agent 2" → Discovery rules e leia a regra de containers.
   <br>*Por quê:* A regra descobre a lista; os item prototypes viram um item por container encontrado.

**O que você deve ver:** O item novo com dados e os itens descobertos do Docker.

**Travei aqui (erros comuns)**

- Criar item direto no host em vez do template: não escala.

**Desafio** (desafio)

Acrescente ao seu template um item que lê o /health do Balcão e uma trigger se ele não responder 200.

<details><summary>Solução</summary>

```
Item HTTP agent com “Retrieve mode: Headers” ou item de código de resposta; trigger quando for diferente de 200.
```

Template reaproveita: aplique em outro host e funciona igual.

</details>

**Exercício**

O que o LLD (low-level discovery) faz no Zabbix?

- Cria itens sozinho para o que existe no host: cada disco, interface ou container.
- Descobre hosts novos na rede.
- Apaga itens que pararam de coletar.

<details><summary>Resposta comentada</summary>

- ✅ **Cria itens sozinho para o que existe no host: cada disco, interface ou container.** Isso. É assim que o template Docker acha os containers.
- ❌ **Descobre hosts novos na rede.** Isso é a descoberta de rede (network discovery), outra função.
- ❌ **Apaga itens que pararam de coletar.** Ele pode marcar itens perdidos, mas a função principal é criar.

</details>

**O que aprendemos**

- Template próprio: itens e triggers definidos uma vez.
- Item HTTP agent lê uma URL a cada intervalo.
- LLD cria itens para cada coisa descoberta no host.

---

### 11. Alertmanager: rotas, agrupamento e silêncio

*Especialista · 30 min · prometheus*

**Objetivo:** Desenhar como os alertas chegam às pessoas: rota, agrupamento, inibição e silêncio.

**Explicação**

O Prometheus só decide que um alerta está firing. O Alertmanager decide quem recebe, como agrupa (10 alertas do mesmo incidente viram 1 mensagem), o que inibe (se o servidor caiu, não avisa de cada serviço dele) e o que silencia (manutenção). O homelab ainda não tem um: falta você escolher o canal.

**Faça como eu fiz**

1. Crie C:\homelab-sre\lab\alertmanager\alertmanager.yml com uma rota padrão e uma rota para severity=critical.
   <br>*Por quê:* group_by: [alertname] junta alertas iguais; group_wait 30s espera chegar o resto; repeat_interval 4h lembra se continuar.
2. Use um receiver de teste (webhook para um endereço qualquer) e acrescente uma inhibit_rule: AlvoPrometheusFora inibe os outros alertas do mesmo job.
3. Valide sem subir nada:
   ```
   docker run --rm -v C:\homelab-sre\lab\alertmanager:/c --entrypoint amtool prom/alertmanager check-config /c/alertmanager.yml
   ```
   <br>*Por quê:* amtool vem na imagem do Alertmanager. --rm apaga o contêiner no fim.
4. Teste a rota de um alerta imaginário:
   ```
   docker run --rm -v C:\homelab-sre\lab\alertmanager:/c --entrypoint amtool prom/alertmanager config routes test --config.file=/c/alertmanager.yml severity=critical alertname=BalcaoErros5xx
   ```
   <br>*Por quê:* Mostra qual receiver receberia um alerta com esses rótulos.
5. Escreva qual canal você quer de verdade (e-mail, Telegram…) e o que mudaria no arquivo.
   <br>*Por quê:* Essa decisão está pendente no homelab.

**O que você deve ver:** "SUCCESS" no check-config e o nome do receiver certo no teste de rota.

**Travei aqui (erros comuns)**

- Não agrupar: um incidente vira 40 mensagens.
- Silenciar sem prazo.

**Desafio** (conferido pelo terminal do console)

Valide o seu alertmanager.yml com o amtool.

<details><summary>Solução</summary>

```
docker run --rm -v C:\homelab-sre\lab\alertmanager:/c --entrypoint amtool prom/alertmanager check-config /c/alertmanager.yml
```

Valida sem subir nada.

</details>

**Exercício**

O servidor caiu e 10 alertas dos serviços dele dispararam. Qual recurso do Alertmanager evita as 10 mensagens?

- Inibição (inhibit_rule): o alerta do servidor fora cala os dos serviços dele.
- Silêncio permanente para todos os alertas.
- Aumentar o for de todas as regras.

<details><summary>Resposta comentada</summary>

- ✅ **Inibição (inhibit_rule): o alerta do servidor fora cala os dos serviços dele.** Isso. Agrupamento também ajuda, juntando o mesmo incidente numa mensagem.
- ❌ **Silêncio permanente para todos os alertas.** Silêncio é para manutenção programada; permanente esconde problema real.
- ❌ **Aumentar o for de todas as regras.** Só atrasa as 10 mensagens; elas continuam chegando.

</details>

**O que aprendemos**

- O Prometheus decide o firing; o Alertmanager decide quem recebe.
- Rotas, agrupamento, inibição e silêncio.
- amtool check-config e config routes test validam sem subir nada.

---

### 12. Alerta de SLO por burn rate

*Especialista · 25 min · prometheus*

**Objetivo:** Trocar alertas de limiar fixo por alertas de queima de error budget em duas janelas.

**Explicação**

Alerta de burn rate pergunta "nesse ritmo, quando acaba o budget?". Duas janelas juntas dão rapidez e precisão: a longa (1h) confirma que é sério; a curta (5m) confirma que ainda está acontecendo. Burn 14,4 em 1h e em 5m = página. Burn 6 em 6h e em 30m = ticket.

**Faça como eu fiz**

1. Burn rate de 1 hora (SLO 99,5% → budget 0,005):
   ```
   (sum(rate(balcao_http_requests_total{status=~"5.."}[1h])) / sum(rate(balcao_http_requests_total[1h]))) / 0.005
   ```
   <br>*Por quê:* Faça o o13 antes se ainda não fez.
2. A mesma conta em 5 minutos. Escreva a regra com as duas condições juntas:
   ```
   (sum(rate(balcao_http_requests_total{status=~"5.."}[1h])) / sum(rate(balcao_http_requests_total[1h]))) / 0.005 > 14.4
and
(sum(rate(balcao_http_requests_total{status=~"5.."}[5m])) / sum(rate(balcao_http_requests_total[5m]))) / 0.005 > 14.4
   ```
   <br>*Por quê:* and exige as duas ao mesmo tempo.
3. Acrescente como regra BalcaoQueimaBudgetRapida no rules.yml (for: 2m, severity: critical), valide com promtool e recarregue.
4. Ligue o incidente "Erro 500" e compare quando toca a BalcaoErros5xx e quando toca a sua.
   <br>*Por quê:* O burn rate costuma tocar um pouco depois, mas não toca por pico curto que não ameaça o mês.

**O que você deve ver:** A regra nova em /alerts, inactive em dia calmo e firing durante o incidente.

**Travei aqui (erros comuns)**

- Usar só a janela longa: o alerta continua tocando muito depois de o problema acabar.

**Desafio** (desafio)

Escreva a regra de “ticket” do burn rate: 6 em 6h e em 30m, severity warning.

<details><summary>Solução</summary>

`(... [6h]) / 0.005 > 6 and (... [30m]) / 0.005 > 6, for: 15m, severity: warning`

Queima lenta não acorda ninguém: vira ticket.

</details>

**Exercício**

Por que o alerta de burn rate usa duas janelas (1h e 5m) juntas?

- A longa confirma que é sério; a curta confirma que ainda está acontecendo.
- Para gastar menos memória.
- Porque o Prometheus exige duas condições.

<details><summary>Resposta comentada</summary>

- ✅ **A longa confirma que é sério; a curta confirma que ainda está acontecendo.** Isso. Juntas dão rapidez e evitam alerta de problema que já passou.
- ❌ **Para gastar menos memória.** São duas consultas: gasta mais, não menos.
- ❌ **Porque o Prometheus exige duas condições.** Não exige; é uma escolha de desenho.

</details>

**O que aprendemos**

- Burn rate: nesse ritmo, quando acaba o budget?
- Burn 14,4 em 1h e 5m = página; 6 em 6h e 30m = ticket.
- Alerta de SLO substitui limiar fixo com menos alarme falso.

---

## Projeto final: incidentes desta área

Cada um quebra o laboratório de verdade. Ligue pelo console (aba Incidentes) e investigue.

- **O monitor do Mongo sumiu** (nível 2, até 15 min) · [ver em incidentes.md](incidentes.md#o-monitor-do-mongo-sumiu)
- **Ninguém foi avisado** (nível 2, até 15 min) · [ver em incidentes.md](incidentes.md#ninguém-foi-avisado)
