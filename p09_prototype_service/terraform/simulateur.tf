# Faux modèle, pour éprouver le service sans clé ni coût.
resource "kubernetes_deployment_v1" "simulateur" {
  count = local.simulateur ? 1 : 0
  metadata {
    name      = "simulateur"
    namespace = local.espace
  }
  wait_for_rollout = false
  spec {
    replicas = 1
    selector { match_labels = { app = "simulateur" } }
    template {
      metadata { labels = { app = "simulateur" } }
      spec {
        automount_service_account_token = false
        security_context {
          run_as_non_root = true
          run_as_user     = 10001
          seccomp_profile { type = "RuntimeDefault" }
        }
        container {
          name    = "simulateur"
          image   = "assistant:1.0"
          command = ["python", "-m", "p09_prototype_service.simulateur"]
          port { container_port = 9000 }
          resources {
            requests = { cpu = "50m", memory = "32Mi" }
            limits   = { memory = "128Mi" }
          }
          security_context {
            run_as_non_root            = true # à redire ici : le module Terraform écrit « false » par défaut
            allow_privilege_escalation = false
            read_only_root_filesystem  = true
            capabilities { drop = ["ALL"] }
          }
        }
      }
    }
  }
  lifecycle {
    ignore_changes = [spec[0].replicas] # l'épreuve de panne le met à zéro
  }
}

resource "kubernetes_service_v1" "simulateur" {
  count = local.simulateur ? 1 : 0
  metadata {
    name      = "simulateur"
    namespace = local.espace
  }
  spec {
    selector = { app = "simulateur" }
    port { port = 9000 }
  }
}
