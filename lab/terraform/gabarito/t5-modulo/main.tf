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

# O site de antes, agora como módulo. O "moved" diz ao Terraform que é o MESMO recurso:
# sem ele, o plan destruiria e recriaria o contêiner.
module "site" {
  source = "./modules/site"
  nome   = "tf-web"
  porta  = 8095
}

# Reaproveitar é só chamar de novo:
module "site2" {
  source = "./modules/site"
  nome   = "tf-web-2"
  porta  = 8096
}

moved {
  from = docker_container.web
  to   = module.site.docker_container.web
}

moved {
  from = docker_image.web
  to   = module.site.docker_image.web
}

output "urls" {
  value = [module.site.url, module.site2.url]
}
