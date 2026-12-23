# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Membres :** Oussama Bounjoume, Halal Saad, Hajar Samouh, Imane Benchakroune  ·  **Date :** 23/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP8.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

```text
Non utilisé dans cet environnement : modèles servis en local via llama-server.exe (CUDA 13.4) sur Elucidator (192.168.1.201) :
- Qwen2.5-3B-Instruct-Q4_K_M.gguf (port 8081)
- Qwen3-Embedding-0.6B-Q8_0.gguf (port 8082)
Environnement Python : Conda maintai_tp8 (Python 3.11.18)
```

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```text
================ 16 failed, 57 passed, 4 warnings in 14.57s ================
```

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

Sans : 1–2 / 5 (risque de blocs Markdown, champs manquants ou valeurs hors bornes)  ·  Avec : 5 / 5 (contrainte JSON Schema)

Votre classe `Incident` et votre fonction `extraire_incident` (`maintai/llm.py`) :

```python
Symptome = Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]


class Incident(BaseModel):
    """Le formulaire que le LLM doit remplir."""

    machine: str
    symptome: Symptome
    urgence: int = Field(ge=1, le=3)
    temperature_c: float | None = Field(default=None, ge=-20, le=150)


def extraire_incident(message: str, llm: LLM) -> Incident:
    """Demande au LLM de remplir le formulaire ; vérifie ; renvoie l'erreur une fois ; abandonne."""
    consigne = (
        "Extrais l'incident de ce message de technicien. Réponds uniquement en JSON "
        f"avec les champs machine, symptome, urgence (1 à 3), temperature_c.\n\n{message}"
    )
    for essai in range(2):
        brut = llm(consigne)
        try:
            return Incident.model_validate_json(brut)
        except ValidationError as err:
            if essai == 0:
                msg = err.errors()[0]["msg"]
                consigne = f"{consigne}\n\nRéponse invalide : {msg}"
            else:
                raise ValueError("Le LLM n'a pas produit de JSON valide") from err
```

Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

```text
[0.58s] la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin
  -> {'machine': 'la presse', 'symptome': 'vibration', 'urgence': 3, 'temperature_c': 85.0}
[0.24s] Compresseur C2 : bruit métallique au démarrage, rien d'urgent
  -> {'machine': 'Compresseur C2', 'symptome': 'bruit', 'urgence': 1, 'temperature_c': None}
[0.26s] fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine
  -> {'machine': 'T1', 'symptome': 'fuite', 'urgence': 3, 'temperature_c': None}
[0.27s] convoyeur 4 à l'arrêt complet, la ligne est bloquée
  -> {'machine': 'convoyeur 4', 'symptome': 'arret', 'urgence': 3, 'temperature_c': None}
[0.28s] pompe P7 un peu chaude (62 degrés) mais tourne normalement
  -> {'machine': 'pompe P7', 'symptome': 'bruit', 'urgence': 1, 'temperature_c': 62.0}

Validation unitaire : tests\test_llm.py .......... [100%] — 10 passed in 0.12s
```

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

Message : `pompe P7 un peu chaude (62 degrés) mais tourne normalement`. Réponse : `{'machine': 'pompe P7', 'symptome': 'bruit', 'urgence': 1, 'temperature_c': 62.0}`. Ce qui est faux : le message décrit un léger échauffement (`62 degrés`, `un peu chaude`) et non un bruit, donc `symptome` aurait dû être `surchauffe` (ou `autre`). De plus, sur le premier message, `machine` est tronqué en `'la presse'` au lieu de `'presse 3'`.

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

Les morceaux de 150 mots sont attendus meilleurs en `hit@1` et `hit@3` (avec chevauchement) car ils conservent davantage de contexte autour de la réponse, alors que 30 mots peuvent scinder une règle ou une donnée chiffrée.

Vos fonctions `decouper` et `chercher` (`maintai/rag/index.py`) :

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    if len(mots) <= taille:
        return [" ".join(mots)] if mots else [texte]
    pas = taille - chevauchement
    return [
        " ".join(mots[debut : debut + taille])
        for debut in range(0, len(mots), pas)
        if debut == 0 or debut + chevauchement < len(mots)
    ]


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    q = normaliser(embed([question]))[0]
    scores = index.vecteurs @ q
    top_idx = np.argsort(-scores)[:k]
    return [
        {
            "source": index.morceaux[i]["source"],
            "texte": index.morceaux[i]["texte"],
            "score": round(float(scores[i]), 3),
        }
        for i in top_idx
    ]
```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour vos deux tailles :

```text
60/15 -> chunks=55 build=0.52s hit@1=0.53 hit@3=0.87 missed@3=["Le moteur de la presse est brûlant, faut-il l'arrêter ?", "Tous les combien faut-il vidanger l'huile de la presse hydraulique ?"]
30/10 -> chunks=118 build=0.46s hit@1=0.53 hit@3=0.80 missed@3=["Tous les combien faut-il vidanger l'huile de la presse hydraulique ?", 'Pourquoi la presse 3 est-elle tombée en panne en 2024 ?', "Quelle pression doit-on avoir aux prises d'air de l'atelier ?"]
150/30 -> chunks=22 build=0.18s hit@1=0.67 hit@3=0.87 missed@3=["Où faut-il jeter les chiffons pleins d'huile ?", 'Quand a-t-on changé la courroie du compresseur C1 ?']

Suite complète : 73 passed, 4 warnings in 14.42s
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
| --- | --- | --- | --- | --- |
| 30, 10 | 118 | 0.46 | 0.53 | 0.80 |
| 150, 30 | 22 | 0.18 | 0.67 | 0.87 |

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

En `150/30`, la question `Où faut-il jeter les chiffons pleins d'huile ?` a été ratée en `@3` (et en `30/10`, `Tous les combien faut-il vidanger l'huile de la presse hydraulique ?`) : des morceaux longs regroupent plusieurs sections d'un même document et peuvent diluer le score cosinus face à un extrait plus proche des mots clés de la requête.

## 4. Décision : l'ADR 007 « taille des morceaux »

Rédigé dans `docs/adr/007-taille-des-morceaux.md` à partir de `docs/adr/000-modele.md` (150/30 retenu : `hit@1 = 0.67`, `hit@3 = 0.87`, 22 morceaux, 0.18 s).

## 5. Questions de compréhension

1. **Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ?** Pour découpler la validation Pydantic et la relance de tout appel réseau, ce qui permet de tester la logique avec un faux LLM sans dépendre d'un serveur local.
2. **Le test de renvoi d'erreur prouve-t-il que le vrai modèle corrige ses erreurs ?** Non : il vérifie uniquement que le message d'erreur est réinjecté dans la consigne et qu'une seconde réponse valide est acceptée ; un modèle réel peut répéter la même erreur.
3. **Même modèle d'embedding pour l'index et les questions ?** Oui : deux modèles projettent les textes dans des espaces vectoriels différents, rendant les produits scalaires non comparables.
4. **Score de 0,40 : bonne correspondance ?** C'est une correspondance faible à modérée : il faut vérifier le rang et le document source plutôt que de s'y fier seul.

## 6. Le rendu Git

Copie du dossier `TP/TP8` vers Legion pour commit/push via Git GUI sur la branche `tp8`, fusion (`PR`), puis tag `tp8` (sans `.venv/` ni `index/`). Suite `pytest` : **73 passed**.

## 7. Ce qui reste flou

L'assemblage final avec le LLM en séance 11 et la prise en compte des consignes parasites éventuelles dans le corpus (`corpus/note_fournisseur_filtres.md`).
