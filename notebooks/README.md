# Les notebooks : la démarche, étape par étape

Trois des cinq projets sont repris ici pas à pas, avec les essais, les graphiques et les erreurs. Ces notebooks réutilisent les fonctions des programmes.

| Notebook | Famille d'IA | Question suivie |
|---|---|---|
| [02_ml_prospects](02_ml_prospects.ipynb) | Machine learning | Un modèle fait-il signer plus de clients qu'un simple tri ? |
| [03_dl_trajectoires](03_dl_trajectoires.ipynb) | Deep learning | Quand un réseau de neurones se justifie-t-il vraiment ? |
| [04_genai_appels_offres](04_genai_appels_offres.ipynb) | IA générative | Que faut-il ajouter à un LLM pour pouvoir s'y fier ? |

GitHub les affiche avec leurs résultats. Pour les relancer, les ouvrir dans VS Code après :

```bash
uv sync --group notebooks
```

Le notebook 4 demande un LLM : Ollama en local, ou un fichier `.env` (voir `.env.example`).
