# 1) Crie um contêiner "na mão", fora do Terraform:
#    docker run -d --name tf-importado -m 32m nginx:alpine
# 2) Descubra o ID completo: docker inspect -f "{{.Id}}" tf-importado
# 3) Bloco import (Terraform 1.5+): diz "este recurso já existe, adote-o".
import {
  to = docker_container.importado
  id = "COLE_O_ID_COMPLETO_AQUI"
}
# 4) Deixe o Terraform escrever a configuração por você:
#    terraform plan -generate-config-out=gerado.tf
# 5) Rode terraform plan de novo e LEIA: vai aparecer "must be replaced" por causa do env
#    ("# forces replacement"). Importar não pode destruir nada! No recurso do gerado.tf, acrescente:
#      lifecycle {
#        ignore_changes = [env]
#      }
#    O plan certo: "1 to import, 0 to destroy" (mudar must_run, logs e afins é só do provider: normal).
#    Então terraform apply e veja "1 imported".
# 6) No fim: terraform destroy -target=docker_container.importado
