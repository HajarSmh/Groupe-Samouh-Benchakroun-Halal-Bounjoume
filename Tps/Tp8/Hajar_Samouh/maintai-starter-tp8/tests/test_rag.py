"""TP8 · sprint 2 : découper, indexer, chercher, mesurer, avec un faux modèle d'embedding."""
import zlib

import numpy as np
import pytest

from maintai.config import ROOT
from maintai.rag.evaluate import charger_questions, est_trouve, hit_at_k
from maintai.rag.index import Index, chercher, construire_index, decouper, normaliser


def faux_embed(textes: list[str]) -> np.ndarray:
    """Un faux modèle d'embedding : chaque mot allume une case du vecteur (sac de mots)."""
    v = np.zeros((len(textes), 256), dtype=np.float32)
    for i, texte in enumerate(textes):
        for mot in texte.lower().replace("?", " ").replace(",", " ").split():
            v[i, zlib.crc32(mot.encode()) % 256] += 1
    return v + 1e-6                      # jamais de vecteur nul


def test_decouper_avance_de_taille_moins_chevauchement():
    texte = " ".join(f"m{i}" for i in range(100))
    morceaux = decouper(texte, taille=60, chevauchement=15)
    assert [m.split()[0] for m in morceaux] == ["m0", "m45"]
    assert len(morceaux[0].split()) == 60


def test_deux_morceaux_voisins_partagent_le_chevauchement():
    texte = " ".join(f"m{i}" for i in range(100))
    premier, second = decouper(texte, taille=60, chevauchement=15)
    assert premier.split()[-15:] == second.split()[:15]


def test_aucun_mot_n_est_perdu():
    mots = [f"m{i}" for i in range(137)]
    morceaux = decouper(" ".join(mots), taille=40, chevauchement=10)
    assert {m for morceau in morceaux for m in morceau.split()} == set(mots)


def test_un_texte_court_donne_un_seul_morceau():
    assert decouper("panne du moteur", taille=60, chevauchement=15) == ["panne du moteur"]


def test_un_chevauchement_trop_grand_est_refuse():
    with pytest.raises(ValueError):
        decouper("a b c", taille=10, chevauchement=10)


def test_normaliser_donne_des_vecteurs_de_longueur_1():
    v = normaliser(np.array([[3.0, 4.0], [1.0, 0.0]]))
    assert np.allclose(np.linalg.norm(v, axis=1), 1)


@pytest.fixture
def petit_corpus(tmp_path):
    (tmp_path / "vibration.md").write_text("La vibration du palier dépasse le seuil : arrêter la machine.",
                                           encoding="utf-8")
    (tmp_path / "dechets.md").write_text("Les chiffons pleins d'huile vont dans le fût rouge.", encoding="utf-8")
    (tmp_path / "notes.txt").write_text("pas un document markdown", encoding="utf-8")
    return tmp_path


def test_l_index_garde_la_source_de_chaque_morceau(petit_corpus):
    index = construire_index(petit_corpus, faux_embed)
    assert {m["source"] for m in index.morceaux} == {"vibration.md", "dechets.md"}
    assert index.vecteurs.shape == (2, 256)


def test_chercher_rend_les_k_plus_proches_dans_l_ordre(petit_corpus):
    index = construire_index(petit_corpus, faux_embed)
    resultats = chercher("où vont les chiffons pleins d'huile ?", index, faux_embed, k=2)
    assert resultats[0]["source"] == "dechets.md"
    assert resultats[0]["score"] >= resultats[1]["score"]


def test_l_index_se_relit_a_l_identique(petit_corpus, tmp_path_factory):
    dossier = tmp_path_factory.mktemp("index")
    index = construire_index(petit_corpus, faux_embed)
    index.enregistrer(dossier)
    relu = Index.charger(dossier)
    assert relu.morceaux == index.morceaux
    assert np.allclose(relu.vecteurs, index.vecteurs)


def test_un_index_absent_donne_un_message_clair(tmp_path):
    with pytest.raises(FileNotFoundError, match="maintai.rag.index"):
        Index.charger(tmp_path)


def test_un_hit_demande_la_bonne_source_et_la_reponse():
    q = {"question": "?", "source": "dechets.md", "attendu": "fût rouge"}
    assert est_trouve(q, [{"source": "dechets.md", "texte": "dans le fût rouge"}])
    assert not est_trouve(q, [{"source": "dechets.md", "texte": "le local technique"}])
    assert not est_trouve(q, [{"source": "autre.md", "texte": "dans le fût rouge"}])


def test_hit_at_k_compte_les_questions_trouvees(petit_corpus):
    index = construire_index(petit_corpus, faux_embed)
    questions = [{"question": "chiffons pleins d'huile", "source": "dechets.md", "attendu": "fût rouge"},
                 {"question": "chiffons pleins d'huile", "source": "vibration.md", "attendu": "palier"}]
    score, ratees = hit_at_k(questions, index, faux_embed, k=1)
    assert score == 0.5
    assert len(ratees) == 1


def test_chaque_question_de_test_a_sa_reponse_dans_son_document():
    questions = charger_questions()
    assert len(questions) >= 10
    for q in questions:
        texte = (ROOT / "corpus" / q["source"]).read_text(encoding="utf-8").lower()
        assert q["attendu"].lower() in texte, q["question"]
