"""Faux modèle, compatible OpenAI : il répond avec le premier passage reçu. Pour éprouver le service sans clé et sans coût."""

import json
import os
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def repondre(messages: list[dict]) -> dict:
    passage = json.loads(messages[1]["content"].removeprefix("Passages :\n").split("\n\nQuestion : ")[0])[0]
    phrase = re.split(r"(?<=\.)\s", passage["texte"])[0]
    return {"preuves": [{"passage": passage["passage"], "phrase": phrase}], "reponse": phrase, "suffisant": True}


class Modele(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        time.sleep(float(os.getenv("SIMULATEUR_SECONDES", "0.5")))
        texte = json.dumps(repondre(corps["messages"]), ensure_ascii=False)
        contenu = json.dumps({"choices": [{"message": {"content": texte}}],
                              "usage": {"prompt_tokens": len(str(corps)) // 4, "completion_tokens": len(texte) // 4}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(contenu)))
        self.end_headers()
        self.wfile.write(contenu)

    def log_message(self, *_: object) -> None:
        pass


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 9000), Modele).serve_forever()
