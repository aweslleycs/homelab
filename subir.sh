#!/usr/bin/env bash
# Sobe o homelab no macOS ou Linux com Docker Desktop (Kubernetes ligado). Pode rodar de novo: só atualiza.
#   ./subir.sh                 pilha principal + Kubernetes + Balcão + console
#   ./subir.sh --tudo          + Zabbix, Portainer e ERP
#   opções avulsas: --zabbix --portainer --erp --sem-kubernetes
# As aulas são escritas para PowerShell (Windows). No macOS/Linux, kubectl, docker, terraform, PromQL e LogQL
# funcionam igual; os comandos de PowerShell (curso Terminal) pedem o pwsh instalado.
set -euo pipefail
cd "$(dirname "$0")"

ZABBIX=0; PORTAINER=0; ERP=0; K8S=1
for a in "$@"; do
  case "$a" in
    --tudo) ZABBIX=1; PORTAINER=1; ERP=1 ;;
    --zabbix) ZABBIX=1 ;; --portainer) PORTAINER=1 ;; --erp) ERP=1 ;; --sem-kubernetes) K8S=0 ;;
    *) echo "opção desconhecida: $a"; exit 1 ;;
  esac
done
passo() { printf '\n\033[36m== %s\033[0m\n' "$1"; }
novo() { LC_ALL=C tr -dc 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789' </dev/urandom | head -c "$1"; }

passo 'Docker'
command -v docker >/dev/null || { echo 'Docker não encontrado: instale o Docker Desktop.'; exit 1; }
docker info >/dev/null 2>&1 || { echo 'O Docker não está rodando: abra o Docker Desktop e rode de novo.'; exit 1; }
if [ "$K8S" = 1 ]; then
  ctx=$(kubectl config current-context 2>/dev/null || true)
  if [ "$ctx" != docker-desktop ] || ! kubectl get nodes >/dev/null 2>&1; then
    echo "Kubernetes do Docker Desktop não respondeu (contexto: ${ctx:-nenhum})."
    echo 'Ligue em Settings › Kubernetes › Enable Kubernetes, ou rode com --sem-kubernetes.'; exit 1
  fi
  echo 'Kubernetes ok (docker-desktop)'
fi

passo 'Senhas (.env)'
if [ ! -f .env ]; then
  cat > .env <<EOF
# Gerado pelo subir.sh. Não vai para o git.
HUB_USUARIO=aluno
HUB_SENHA=$(novo 16)
GRAFANA_PASSWORD=$(novo 20)
DB_PASSWORD=$(novo 20)
ZBX_API_PASSWORD=$(novo 20)
MINIO_SENHA=$(novo 20)
TERM_CHAVE=$(novo 43)
TZ=America/Sao_Paulo
EOF
  echo '.env criado com senhas aleatórias'
fi
set -a; . ./.env; set +a
[ -s hub/.htpasswd ] || docker run --rm httpd:2.4-alpine htpasswd -nbB "$HUB_USUARIO" "$HUB_SENHA" | sed '/^$/d' > hub/.htpasswd
[ -f hub/atlas-api/.env ] || cp hub/atlas-api/.env.example hub/atlas-api/.env
mkdir -p hub/atlas-api/k8s hub/atlas-api/dados alloy/k8s prometheus/secrets
touch prometheus/secrets/k8s-token

token() {  # namespace secret arquivo [campo]
  for _ in $(seq 20); do
    v=$(kubectl -n "$1" get secret "$2" -o jsonpath="{.data.${4:-token}}" 2>/dev/null || true)
    if [ -n "$v" ]; then echo "$v" | base64 -d > "$3"; return; fi
    sleep 2
  done
  echo "o token $1/$2 não apareceu"; exit 1
}
if [ "$K8S" = 1 ]; then
  passo 'Kubernetes: base do laboratório'
  kubectl apply -f k8s/balcao/00-namespace.yaml -f k8s/atlas/tf-lab.yaml
  kubectl get secret minio-credentials -n balcao >/dev/null 2>&1 || \
    kubectl create secret generic minio-credentials -n balcao --from-literal=user=minio-lab --from-literal=password="$MINIO_SENHA"
  kubectl apply -f k8s/system -f k8s/balcao -f k8s/atlas/rbac.yaml -f k8s/logs/alloy-rbac.yaml
  kubectl -n kube-system scale deploy/coredns --replicas=1 >/dev/null 2>&1 || true
  passo 'Kubernetes: tokens'
  token kube-system prom-reader-token prometheus/secrets/k8s-token
  token balcao atlas-token hub/atlas-api/k8s/token; token balcao atlas-token hub/atlas-api/k8s/ca.crt 'ca\.crt'
  token monitoring alloy-token alloy/k8s/token;     token monitoring alloy-token alloy/k8s/ca.crt 'ca\.crt'
  cp alloy/kubernetes.alloy.modelo alloy/kubernetes.alloy   # liga a coleta de logs dos pods no Alloy
  kubectl rollout status statefulset/mongodb -n balcao --timeout=300s

  passo 'Balcão (o app dos treinos)'
  docker build -q -t balcao-api:lab-1 balcao/api
  docker build -q -t balcao-ferramentas:lab-1 balcao/ferramentas
  kubectl get secret balcao-lab -n balcao >/dev/null 2>&1 || kubectl create secret generic balcao-lab -n balcao \
    --from-literal=JWT="$(novo 64)" --from-literal=REG_KEY="$(novo 24)" --from-literal=OP_SENHA="Op-$(novo 12)" \
    --from-literal=MK_SENHA="Mk-$(novo 12)" --from-literal=CLI_SENHA="Cli-$(novo 12)"
  kubectl apply -f balcao/k8s/40-balcao.yaml
  kubectl rollout status deploy/balcao-api -n balcao --timeout=240s
  kubectl wait --for=condition=complete job/balcao-semente -n balcao --timeout=300s || true
fi

passo 'Pilhas Docker'
perfis=(); [ "$ZABBIX" = 1 ] && perfis+=(--profile zabbix); [ "$PORTAINER" = 1 ] && perfis+=(--profile portainer)
[ "$K8S" = 1 ] || rm -f alloy/kubernetes.alloy
docker compose ${perfis[@]+"${perfis[@]}"} up -d
docker compose restart alloy >/dev/null
if [ "$ERP" = 1 ]; then
  docker compose -f erp/docker-compose.yml up -d --build
  cp prometheus/opcionais/erp.yml prometheus/extras/erp.yml; curl -s -X POST localhost:9090/-/reload >/dev/null || true
fi
docker compose --env-file .env -f hub/docker-compose.yml up -d --build

passo 'Pronto'
echo "Console e cursos:  http://localhost:8090/homelab/   (usuário $HUB_USUARIO, senha HUB_SENHA do .env)"
echo 'Grafana:           http://localhost:3000            (admin / GRAFANA_PASSWORD do .env)'
echo 'Prometheus:        http://localhost:9090'
[ "$K8S" = 1 ] && echo 'Balcão (API):      http://localhost:30502/scalar/'
[ "$ZABBIX" = 1 ] && echo 'Zabbix:            http://localhost:8080            (Admin / zabbix, troque a senha)'
[ "$PORTAINER" = 1 ] && echo 'Portainer:         http://localhost:9000'
[ "$ERP" = 1 ] && echo 'ERP:               http://localhost:8088'
exit 0
