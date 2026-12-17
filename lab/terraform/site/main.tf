# t1 · Seu primeiro recurso declarado
# Complete os dois TODO, depois: terraform init, terraform plan, terraform apply.
# Confira em http://localhost:8095

terraform {
  required_version = ">= 1.6"
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 4.7"
    }
  }
}

# O Docker Desktop no Windows atende por este "named pipe".
provider "docker" {
  host = "npipe:////./pipe/docker_engine"
}

# TODO 1: declare a imagem "nginx:alpine" (resource "docker_image" "web").
#   Dica: use keep_locally = true para o destroy não apagar a imagem.

# TODO 2: declare o contêiner (resource "docker_container" "web") com:
#   name = "tf-web", image = a imagem do TODO 1 (docker_image.web.image_id),
#   memory = 32, memory_swap = 32 (sem swap; sem isso o Docker põe 2x e o plan acusa diferença),
#   restart = "unless-stopped",
#   um bloco ports { internal = 80, external = 8095 } (um argumento por linha)
#   e um bloco labels { label = "homelab.lab", value = "terraform" }.
