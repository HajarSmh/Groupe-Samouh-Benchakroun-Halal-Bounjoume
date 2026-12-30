"""Mesurer la recherche : hit@k sur le jeu de questions de test (rag_eval/questions.jsonl).

Un « hit » : parmi les k morceaux trouvés, l'un vient du bon document ET contient la réponse attendue.

Usage : python -m maintai.rag.evaluate           (avec l'index construit par python -m maintai.rag.index)
        python -m maintai.rag.evaluate -k 1
"""
import argparse
import json
import sys
from pathlib import Path

from maintai.config import ROOT, get_settings
from maintai.rag.index import Embedder, Index, chercher, ollama_embed

QUESTIONS = ROOT / "rag_eval" / "questions.jsonl"


def charger_questions(chemin: Path = QUESTIONS) -> list[dict]:
    with chemin.open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def est_trouve(question: dict, resultats: list[dict]) -> bool:
    """Le bon passage est-il parmi les résultats ?"""
    attendu = question["attendu"].lower()
    return any(r["source"] == question["source"] and attendu in r["texte"].lower() for r in resultats)


def hit_at_k(questions: list[dict], index: Index, embed: Embedder, k: int = 3) -> tuple[float, list[str]]:
    """La part des questions dont le bon passage est parmi les k premiers, et la liste des ratées."""
    ratees = [q["question"] for q in questions if not est_trouve(q, chercher(q["question"], index, embed, k))]
    return 1 - len(ratees) / len(questions), ratees


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m maintai.rag.evaluate")
    p.add_argument("-k", type=int, default=3)
    args = p.parse_args(sys.argv[1:] if argv is None else argv)
    questions = charger_questions()
    score, ratees = hit_at_k(questions, Index.charger(get_settings().index_dir), ollama_embed, args.k)
    print(f"hit@{args.k} = {score:.2f} ({len(questions) - len(ratees)}/{len(questions)} questions)")
    for q in ratees:
        print(f"  ratée : {q}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
