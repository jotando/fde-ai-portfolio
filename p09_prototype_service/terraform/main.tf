locals {
  service    = var.reglage == "service"
  simulateur = var.modele == "simulateur"
  espace     = kubernetes_namespace_v1.assistant.metadata[0].name
}

# Kubernetes refuse ici tout conteneur trop permissif (root, privilèges, etc.).
resource "kubernetes_namespace_v1" "assistant" {
  metadata {
    name   = "assistant"
    labels = { "pod-security.kubernetes.io/enforce" = "restricted" }
  }
}

resource "kubernetes_deployment_v1" "assistant" {
  metadata {
    name      = "assistant"
    namespace = local.espace
  }
  wait_for_rollout = false # les épreuves observent elles-mêmes la mise en place

  spec {
    replicas = local.service ? 2 : 1
    selector { match_labels = { app = "assistant" } }

    strategy {
      type = "RollingUpdate"
      rolling_update {
        max_surge       = 1
        max_unavailable = 0 # la nouvelle version d'abord, l'ancienne s'arrête ensuite
      }
    }

    template {
      metadata { labels = { app = "assistant" } }
      spec {
        automount_service_account_token  = false
        termination_grace_period_seconds = 40
        security_context {
          run_as_non_root = true
          run_as_user     = 10001
          fs_group        = 10001
          seccomp_profile { type = "RuntimeDefault" }
        }

        container {
          name              = "assistant"
          image             = var.image
          image_pull_policy = "IfNotPresent"
          port { container_port = 8000 }

          env {
            name  = "VERSION"
            value = var.image
          }
          env {
            name  = "QUESTIONS_PAR_MINUTE"
            value = tostring(var.questions_par_minute)
          }
          env {
            name  = "LLM_MODEL"
            value = var.modele
          }
          dynamic "env" {
            for_each = local.simulateur ? { LLM_BASE_URL = "http://simulateur:9000/v1", LLM_API_KEY = "aucune" } : {}
            content {
              name  = env.key
              value = env.value
            }
          }
          # L'adresse et la clé du vrai modèle viennent d'un secret créé à la main :
          # Terraform écrit en clair tout ce qu'il gère dans son fichier d'état.
          dynamic "env" {
            for_each = local.simulateur ? [] : ["LLM_BASE_URL", "LLM_API_KEY"]
            content {
              name = env.value
              value_from {
                secret_key_ref {
                  name = "modele"
                  key  = env.value
                }
              }
            }
          }

          resources {
            requests = { cpu = "100m", memory = "128Mi" }
            limits   = { memory = "256Mi" }
          }
          security_context {
            run_as_non_root            = true # à redire ici : le module Terraform écrit « false » par défaut
            allow_privilege_escalation = false
            read_only_root_filesystem  = true
            capabilities { drop = ["ALL"] }
          }
          volume_mount {
            name       = "cles"
            mount_path = "/secrets"
            read_only  = true
          }

          # Reçoit des questions seulement une fois prêt.
          dynamic "readiness_probe" {
            for_each = local.service ? [1] : []
            content {
              http_get {
                path = "/pret"
                port = 8000
              }
              period_seconds    = 2
              failure_threshold = 2
            }
          }
          # Redémarré s'il ne répond plus.
          dynamic "liveness_probe" {
            for_each = local.service ? [1] : []
            content {
              http_get {
                path = "/vivant"
                port = 8000
              }
              initial_delay_seconds = 10
              period_seconds        = 10
              timeout_seconds       = 3
            }
          }
          # Laisse au réseau le temps d'oublier cet exemplaire avant de l'arrêter.
          dynamic "lifecycle" {
            for_each = local.service ? [1] : []
            content {
              pre_stop {
                exec { command = ["sleep", "5"] }
              }
            }
          }
        }

        volume {
          name = "cles"
          secret {
            secret_name  = "cles-clients"
            default_mode = "0440"
          }
        }
      }
    }
  }
}

resource "kubernetes_service_v1" "assistant" {
  metadata {
    name      = "assistant"
    namespace = local.espace
  }
  spec {
    type     = "NodePort"
    selector = { app = "assistant" }
    port {
      port        = 80
      target_port = 8000
      node_port   = 30080
    }
  }
}

# Lors d'une maintenance du cluster, toujours garder au moins un exemplaire.
resource "kubernetes_pod_disruption_budget_v1" "assistant" {
  count = local.service ? 1 : 0
  metadata {
    name      = "assistant"
    namespace = local.espace
  }
  spec {
    min_available = "1"
    selector { match_labels = { app = "assistant" } }
  }
}
