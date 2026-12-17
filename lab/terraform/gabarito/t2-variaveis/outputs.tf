output "url" {
  description = "Onde o site responde"
  value       = "http://localhost:${var.porta}"
}

output "container_id" {
  value = docker_container.web.id
}
