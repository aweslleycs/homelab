terraform {
  required_version = ">= 1.6"
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 4.7"
    }
  }
}

provider "docker" {
  host = "npipe:////./pipe/docker_engine"
}

resource "docker_image" "web" {
  name         = "nginx:alpine"
  keep_locally = true
}

resource "docker_container" "web" {
  name        = var.nome
  image       = docker_image.web.image_id
  memory      = 32
  memory_swap = 32 # igual à memória = sem swap (o Docker poria 2x)
  restart     = "unless-stopped"

  ports {
    internal = 80
    external = var.porta
  }

  labels {
    label = "homelab.lab"
    value = "terraform"
  }
}
