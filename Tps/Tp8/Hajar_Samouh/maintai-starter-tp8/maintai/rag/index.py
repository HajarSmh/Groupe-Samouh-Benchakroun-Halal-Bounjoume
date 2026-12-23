"""L'index des documents : découper, calculer les vecteurs une fois, chercher par le sens.

Usage : python -m maintai.rag.index                       (construit l'index de corpus/)
        python -m maintai.rag.index --taille 150 --chevauchement 30
        python -m maintai.rag.index --question "Que faire si la vibration dépasse 15 mm/s ?"
"""
import argparse
import json
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import httpx
import numpy as np

from maintai.config import get_settings

# Un modèle d'embedding, pour le reste du code : des textes en entrée, une matrice en sortie
Embedder = Callable[[list[str]], np.ndarray]


def ollama_embed(textes: list[str]) -> np.ndarray:
    """Un vecteur par texte, calculé par le serveur Ollama (une ligne par texte)."""
    s = get_settings()
    r = httpx.post(f"{s.llm_url}/api/embed", json={"model": s.embed_model, "input": textes}, timeout=600)
    r.raise_for_status()
    return np.array(r.json()["embeddings"], dtype=np.float32)


def normaliser(vecteurs: np.ndarray) -> np.ndarray:
    """Ramène chaque ligne à la longueur 1 : le cosinus devient un simple produit scalaire."""
    return vecteurs / np.linalg.norm(vecteurs, axis=1, keepdims=True)


def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    # TODO sprint 2 : couper texte.split() en morceaux de `taille` mots, qui avancent de
    #   (taille - chevauchement) mots ; aucun mot ne doit être perdu ; un texte court donne un seul morceau
    raise NotImplementedError("decouper : à écrire au sprint 2")


@dataclass
class Index:
    morceaux: list[dict]          # {"source": "procedure_vibration.md", "texte": "..."}
    vecteurs: np.ndarray          # une ligne de longueur 1 par morceau

    def enregistrer(self, dossier: Path) -> None:
        dossier.mkdir(parents=True, exist_ok=True)
        np.save(dossier / "vecteurs.npy", self.vecteurs)
        with (dossier / "morceaux.jsonl").open("w", encoding="utf-8") as f:
            for m in self.morceaux:
                f.write(json.dumps(m, ensure_ascii=False) + "\n")

    @classmethod
    def charger(cls, dossier: Path) -> "Index":
        if not (dossier / "vecteurs.npy").exists():
            raise FileNotFoundError(f"Pas d'index dans {dossier} : lancez python -m maintai.rag.index")
        with (dossier / "morceaux.jsonl").open(encoding="utf-8") as f:
            morceaux = [json.loads(line) for line in f]
        return cls(morceaux, np.load(dossier / "vecteurs.npy"))


def construire_index(dossier: Path, embed: Embedder, taille: int = 60, chevauchement: int = 15) -> Index:
    """Découpe chaque document .md du dossier, et calcule le vecteur de chaque morceau."""
    morceaux = [
        {"source": chemin.name, "texte": morceau}
        for chemin in sorted(dossier.glob("*.md"))
        for morceau in decouper(chemin.read_text(encoding="utf-8"), taille, chevauchement)
    ]
    if not morceaux:
        raise FileNotFoundError(f"Aucun document .md dans {dossier}")
    return Index(morceaux, normaliser(embed([m["texte"] for m in morceaux])))


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Les k morceaux les plus proches de la question, du plus proche au moins proche."""
    # TODO sprint 2 :
    #   1. le vecteur de la question, ramené à la longueur 1 (embed, puis normaliser)
    #   2. un cosinus par morceau, en une seule opération (index.vecteurs @ ...)
    #   3. les indices des k plus grands scores, du plus grand au plus petit (np.argsort)
    #   4. pour chacun : la source et le texte du morceau, et son score arrondi à 3 chiffres
    raise NotImplementedError("chercher : à écrire au sprint 2")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m maintai.rag.index")
    p.add_argument("--taille", type=int, default=60, help="mots par morceau")
    p.add_argument("--chevauchement", type=int, default=15, help="mots partagés par deux morceaux voisins")
    p.add_argument("--question", help="chercher dans l'index existant au lieu de le construire")
    p.add_argument("-k", type=int, default=3)
    args = p.parse_args(sys.argv[1:] if argv is None else argv)
    s = get_settings()
    if args.question:
        for r in chercher(args.question, Index.charger(s.index_dir), ollama_embed, args.k):
            print(f"{r['score']:.3f}  {r['source']:<32} {r['texte'][:70]}...")
        return 0
    debut = time.perf_counter()
    index = construire_index(s.corpus_dir, ollama_embed, args.taille, args.chevauchement)
    index.enregistrer(s.index_dir)
    print(f"{len(index.morceaux)} morceaux de {args.taille} mots (chevauchement {args.chevauchement}), "
          f"vecteurs de {index.vecteurs.shape[1]} nombres, {time.perf_counter() - debut:.0f} s -> {s.index_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
