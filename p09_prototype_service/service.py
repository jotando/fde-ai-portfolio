"""L'assistant du projet 8, exposé en service : même cœur, entouré de ce que demande la production."""

import http.client
import json
import logging
import os
import sys
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Gauge, Histogram, generate_latest
from pydantic import BaseModel, Field

from commun.llm import LLM, appeler_mesure
from p08_rag_securise.assistant import Assistant
from p08_rag_securise.droits import charger_corpus, charger_profils

from .garde import Debit, Disjoncteur, charger_cles, empreinte

INDISPONIBLE = "Le service est momentanément indisponible. Réessayez dans quelques secondes."


class ModeleIndisponible(Exception):
    pass


@dataclass
class Reglages:
    cles: Path = field(default_factory=lambda: Path(os.getenv("CLES_FICHIER", "/secrets/cles.json")))
    par_minute: int = field(default_factory=lambda: int(os.getenv("QUESTIONS_PAR_MINUTE", "30")))
    simultanees: int = field(default_factory=lambda: int(os.getenv("QUESTIONS_SIMULTANEES", "8")))
    delai: float = field(default_factory=lambda: float(os.getenv("DELAI_MODELE", "20")))
    version: str = field(default_factory=lambda: os.getenv("VERSION", "locale"))


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class Source(BaseModel):
    titre: str
    version: str
    section: str


class Reponse(BaseModel):
    id: str
    reponse: str
    refus: bool
    sources: list[Source]


class Avis(BaseModel):
    utile: bool


def journaliser(**champs: object) -> None:
    """Une ligne JSON par événement, sur la sortie standard : la plateforme la collecte."""
    print(json.dumps({"date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **champs}, ensure_ascii=False),
          file=sys.stdout, flush=True)


def creer(reglages: Reglages | None = None, llm: LLM | None = None) -> FastAPI:
    r = reglages or Reglages()
    corpus, profils, cles = charger_corpus(), charger_profils(), charger_cles(r.cles)
    if not corpus or not set(cles.values()) <= set(profils):
        raise RuntimeError("Démarrage refusé : corpus vide ou clé liée à un profil inconnu")
    debit, disjoncteur, places = Debit(r.par_minute), Disjoncteur(), threading.BoundedSemaphore(r.simultanees)

    registre = CollectorRegistry()
    questions = Counter("assistant_questions", "Questions reçues, par issue", ["issue"], registry=registre)
    duree = Histogram("assistant_duree_secondes", "Temps de réponse des questions traitées", registry=registre,
                      buckets=(0.1, 0.25, 0.5, 1, 2, 5, 10, 20, 40))
    tokens = Counter("assistant_tokens", "Tokens consommés", ["sens"], registry=registre)
    interdits = Counter("assistant_documents_interdits_vises", "Questions visant un document interdit", registry=registre)
    avis = Counter("assistant_avis", "Avis des utilisateurs", ["utile"], registry=registre)
    en_cours = Gauge("assistant_en_cours", "Questions en cours", registry=registre)
    Gauge("assistant_modele_coupe", "1 si le disjoncteur est ouvert", registry=registre).set_function(
        lambda: float(disjoncteur.ouvert))

    def appeler(messages: list[dict], schema: dict) -> dict:
        if not disjoncteur.autorise():
            raise ModeleIndisponible("disjoncteur ouvert")
        try:
            if llm:
                brut, conso = llm(messages, schema), {}
            else:
                brut, conso = appeler_mesure(messages, schema, delai=r.delai)
        except ValueError:  # réponse illisible : le modèle est joignable, l'assistant refusera de lui-même
            disjoncteur.noter(panne=False)
            raise
        except (OSError, http.client.HTTPException, KeyError, IndexError) as e:
            disjoncteur.noter(panne=True)
            raise ModeleIndisponible(type(e).__name__) from e
        disjoncteur.noter(panne=False)
        for sens, n in conso.items():
            tokens.labels(sens).inc(n)
        return brut

    def client(authorization: Annotated[str, Header()] = "") -> tuple[str, str]:
        """Le profil vient de la clé, jamais de la question."""
        nature, _, cle = authorization.partition(" ")
        profil = cles.get(empreinte(cle)) if nature.lower() == "bearer" else None
        if profil is None:
            questions.labels("non_identifiee").inc()
            raise HTTPException(401, "Clé absente ou inconnue.", {"WWW-Authenticate": "Bearer"})
        return empreinte(cle)[:8], profil

    app = FastAPI(title="Assistant documentaire", version=r.version)

    @app.post("/questions")
    def poser(q: Question, qui: Annotated[tuple[str, str], Depends(client)], reponse: Response) -> Reponse:
        identifiant, debut, (qui_id, profil) = uuid.uuid4().hex[:12], time.perf_counter(), qui
        reponse.headers["X-Version"] = r.version

        def clore(issue: str, **details: object) -> None:
            questions.labels(issue).inc()
            # La question n'est pas journalisée : elle peut contenir une information sensible.
            journaliser(id=identifiant, client=qui_id, profil=profil, issue=issue, version=r.version,
                        ms=round(1000 * (time.perf_counter() - debut)), **details)

        if not debit.accepte(qui_id):
            clore("trop_de_questions")
            raise HTTPException(429, "Trop de questions. Réessayez dans une minute.", {"Retry-After": "60"})
        if not places.acquire(timeout=1):  # mieux vaut un refus rapide qu'une file qui s'allonge
            clore("sature")
            raise HTTPException(503, INDISPONIBLE, {"Retry-After": "2"})
        try:
            with en_cours.track_inprogress(), duree.time():
                assistant = Assistant(corpus, appeler)  # un par question : son journal ne grossit pas en mémoire
                resultat = assistant.repondre(q.question, profils[profil])
        except ModeleIndisponible as e:
            clore("modele_indisponible", cause=str(e))
            raise HTTPException(503, INDISPONIBLE, {"Retry-After": "10"}) from e
        finally:
            places.release()
        trace = assistant.journal[-1]
        if trace["vise_un_document_interdit"]:
            interdits.inc()
        clore("refus" if resultat.refus else "reponse", motif=trace["motif"], sources=trace["sources"],
              vise_un_document_interdit=trace["vise_un_document_interdit"])
        return Reponse(id=identifiant, reponse=resultat.texte, refus=resultat.refus,
                       sources=[Source(titre=p.titre, version=p.version, section=p.section) for p in resultat.sources])

    @app.post("/questions/{identifiant}/avis", status_code=204)
    def donner_avis(identifiant: str, a: Avis, qui: Annotated[tuple[str, str], Depends(client)]) -> None:
        avis.labels("oui" if a.utile else "non").inc()
        journaliser(id=identifiant[:12], client=qui[0], issue="avis", utile=a.utile)

    @app.get("/vivant")
    def vivant() -> dict:
        return {"vivant": True}

    @app.get("/pret")
    def pret() -> dict:
        """Prêt = corpus et clés chargés. Le modèle n'y figure pas : sa panne retirerait tous les exemplaires à la fois."""
        return {"pret": True, "version": r.version, "passages": len(corpus)}

    @app.get("/metrics", include_in_schema=False)
    def metriques() -> Response:
        return Response(generate_latest(registre), media_type=CONTENT_TYPE_LATEST)

    @app.exception_handler(Exception)
    def imprevu(requete: Request, e: Exception) -> Response:
        journaliser(issue="erreur", chemin=requete.url.path, cause=type(e).__name__)
        return Response(json.dumps({"detail": "Erreur interne."}), 500, media_type="application/json")

    logging.getLogger("uvicorn.access").disabled = True  # nos lignes JSON suffisent
    return app
