# Par défaut, rien n'entre et rien ne sort. On ouvre ensuite le strict nécessaire.
resource "kubernetes_network_policy_v1" "tout_fermer" {
  metadata {
    name      = "tout-fermer"
    namespace = local.espace
  }
  spec {
    pod_selector {}
    policy_types = ["Ingress", "Egress"]
  }
}

resource "kubernetes_network_policy_v1" "assistant" {
  metadata {
    name      = "assistant"
    namespace = local.espace
  }
  spec {
    pod_selector { match_labels = { app = "assistant" } }
    policy_types = ["Ingress", "Egress"]
    ingress {
      ports { port = 8000 }
    }
    egress { # noms de domaine
      to {
        namespace_selector { match_labels = { "kubernetes.io/metadata.name" = "kube-system" } }
      }
      ports {
        port     = 53
        protocol = "UDP"
      }
      ports {
        port     = 53
        protocol = "TCP"
      }
    }
    egress { # le modèle, et rien d'autre
      dynamic "to" {
        for_each = local.simulateur ? [1] : []
        content {
          pod_selector { match_labels = { app = "simulateur" } }
        }
      }
      ports { port = local.simulateur ? 9000 : 443 }
    }
  }
}

resource "kubernetes_network_policy_v1" "simulateur" {
  count = local.simulateur ? 1 : 0
  metadata {
    name      = "simulateur"
    namespace = local.espace
  }
  spec {
    pod_selector { match_labels = { app = "simulateur" } }
    policy_types = ["Ingress", "Egress"]
    ingress {
      from {
        pod_selector { match_labels = { app = "assistant" } }
      }
      ports { port = 9000 }
    }
  }
}
