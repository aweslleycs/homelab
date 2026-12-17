variable "nome" {
  description = "Nome do contêiner"
  type        = string
  default     = "tf-web"
}

variable "porta" {
  description = "Porta no servidor (reservadas: 8095 e 8096)"
  type        = number
  default     = 8095

  validation {
    condition     = contains([8095, 8096], var.porta)
    error_message = "Use 8095 ou 8096: são as portas reservadas para o laboratório."
  }
}
