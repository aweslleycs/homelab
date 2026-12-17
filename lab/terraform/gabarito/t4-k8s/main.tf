terraform {
  required_version = ">= 1.6"
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 3.6"
    }
  }
}

provider "kubernetes" {
  config_path    = "~/.kube/config"
  config_context = "docker-desktop"
}

data "kubernetes_namespace_v1" "lab" {
  metadata {
    name = "tf-lab"
  }
}

resource "kubernetes_deployment_v1" "web" {
  metadata {
    name      = "tf-web"
    namespace = data.kubernetes_namespace_v1.lab.metadata[0].name
    labels    = { app = "tf-web" }
  }

  spec {
    replicas = 1

    selector {
      match_labels = { app = "tf-web" }
    }

    template {
      metadata {
        labels = { app = "tf-web" }
      }

      spec {
        container {
          name  = "web"
          image = "nginx:alpine"

          port {
            container_port = 80
          }

          resources {
            limits   = { cpu = "50m", memory = "32Mi" }
            requests = { cpu = "10m", memory = "16Mi" }
          }
        }
      }
    }
  }
}

resource "kubernetes_service_v1" "web" {
  metadata {
    name      = "tf-web"
    namespace = data.kubernetes_namespace_v1.lab.metadata[0].name
  }

  spec {
    type     = "NodePort"
    selector = { app = "tf-web" }

    port {
      port        = 80
      target_port = 80
      node_port   = 30095
    }
  }
}
