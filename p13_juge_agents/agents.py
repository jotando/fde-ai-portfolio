"""Deux agents et un état : un rédacteur écrit, un relecteur critique, le rédacteur corrige."""

from dataclasses import dataclass, field

from commun.llm import LLM

from .dossiers import AVIS, Dossier, Note
from .juges import POLITIQUE, Juge, juge_code, objet

CONSIGNE = f"""Tu rédiges une note d'analyse de crédit de 4 à 6 phrases, à partir du dossier seulement.
Donne les ventes et leur évolution en %, la marge d'EBITDA en %, le levier avec une décimale (« x,x fois l'EBITDA »),
et tout risque important du dossier. N'ajoute aucun fait ni aucun chiffre extérieur. Termine par l'avis.
{POLITIQUE}"""
SCHEMA = objet(a_note={"type": "string"}, avis={"type": "string", "enum": list(AVIS)})


@dataclass
class Etat:
    """Tout ce qu'il faut pour comprendre, ou reprendre, le travail : rien n'est caché dans les agents."""

    dossier: Dossier
    notes: list[Note] = field(default_factory=list)
    reproches: list[list[str]] = field(default_factory=list)
    secours: bool = False
    issue: str = "en cours"


def ecrire(etat: Etat, llm: LLM, secours: LLM | None) -> Note:
    messages = [{"role": "system", "content": CONSIGNE}, {"role": "user", "content": f"DOSSIER\n{etat.dossier.texte()}"}]
    if etat.notes:
        messages += [{"role": "assistant", "content": f"{etat.notes[-1].texte}\nAvis : {etat.notes[-1].avis}"},
                     {"role": "user", "content": "Le relecteur a trouvé : " + " ; ".join(etat.reproches[-1]) + ". Corrige."}]
    try:
        r = llm(messages, SCHEMA)
    except (OSError, ValueError):  # modèle injoignable ou réponse illisible
        if secours is None:
            raise
        etat.secours = True
        r = secours(messages, SCHEMA)
    return Note(r["a_note"], r["avis"])


def produire(dossier: Dossier, redacteur: LLM, relecteur: Juge, tours: int = 3, secours: LLM | None = None) -> Etat:
    etat = Etat(dossier)
    for _ in range(tours):
        try:
            etat.notes.append(ecrire(etat, redacteur, secours))
        except (OSError, ValueError):
            etat.issue = "modèles en panne, à rédiger par un analyste"
            return etat
        etat.reproches.append(relecteur(dossier, etat.notes[-1]))
        if not etat.reproches[-1]:
            etat.issue = "à valider par un analyste"
            return etat
    etat.issue = "à reprendre par un analyste"  # le doute est dit, jamais caché
    return etat


def verite(d: Dossier, n: Note) -> list[str]:
    """Contrôle indépendant du relecteur, par le code : chiffres, avis, et mots du risque attendus dans la note."""
    reproches = juge_code(d, n)
    if d.risque and not any(m in n.texte.lower() for m in d.risque[2]):
        reproches.append("risque oublié")
    return reproches
