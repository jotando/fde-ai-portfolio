variable "kubeconfig" {
  type    = string
  default = "~/.kube/config"
}

variable "image" {
  type        = string
  description = "Image à déployer, avec sa version. Jamais « latest » : on ne saurait pas ce qui tourne."
  default     = "assistant:1.0"
}

variable "reglage" {
  type        = string
  description = "« prototype » : un exemplaire, sans contrôle. « service » : ce que demande la production."
  default     = "service"
  validation {
    condition     = contains(["prototype", "service"], var.reglage)
    error_message = "Valeurs possibles : prototype, service."
  }
}

variable "modele" {
  type        = string
  description = "« simulateur » pour les épreuves, sinon le nom du modèle hébergé."
  default     = "simulateur"
}

variable "questions_par_minute" {
  type    = number
  default = 30
}
