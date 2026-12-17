# Laboratório de Terraform do homelab

Tudo roda aqui no servidor, sem nuvem e sem custo. Você escreve o código; o Atlas guia pelos treinos (trilha **Terraform**).

| Pasta | Para quê |
|---|---|
| `site\` | um site em contêiner Docker, gerenciado pelo Terraform (t1, t2, t3, t5, t6) |
| `k8s\` | o mesmo site no Kubernetes, dentro do namespace `tf-lab` (t4 e o incidente de drift) |
| `gabarito\` | a resposta de cada exercício. Tente antes; olhe só se travar. |

Comandos do dia a dia (rode dentro da pasta):

```
terraform init      # baixa os providers (uma vez por pasta)
terraform fmt       # arruma a formatação
terraform validate  # confere a sintaxe
terraform plan      # mostra o que VAI mudar, sem mudar nada
terraform apply     # aplica (pede "yes")
terraform destroy   # remove o que este código criou
```

Regras do laboratório (para não pesar na máquina):
- Imagem sempre `nginx:alpine`, memória de no máximo 32 MB por contêiner.
- O namespace `tf-lab` tem cota pequena: até 4 pods. Ele já existe; o Terraform só **lê** o namespace (data source) e cria o que vai dentro.
- Portas reservadas: 8095 e 8096 (Docker) e 30095 (Kubernetes). O Prometheus já vigia 8095 e 30095 (job `tf-lab`).
- O cache de providers fica em `C:\.terraform.d\plugin-cache`: o segundo `init` é instantâneo.
