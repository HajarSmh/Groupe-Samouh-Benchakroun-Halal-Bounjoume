# Compte rendu · TP8, partie 1 : un LLM dans MaintAI, et la recherche par le sens

**Groupe :** Samouh · Benchakroun · Halal · Bounjoume  ·  **Membres :** Hajar Samouh, Imane Benchakroun, Saad Halal, Oussama Bounjoume  ·  **Date :** 23/12/2026

> Remplissez chaque partie dans ce fichier, puis rendez-le avec la pull request du TP8.
> Collez les sorties du terminal entre les lignes ``` (trois accents graves).
> Quand une partie demande une **prédiction**, écrivez-la **avant** d'exécuter, et ne la corrigez pas ensuite.

---

## 1. Mise en place (dans `TP/TP8`)

Sortie de `ollama list` (les deux modèles) :

Ollama tourne dans un conteneur Docker (projet d'un autre cours), port 11434 publié : la commande est
donc lancée dans le conteneur.

```
> docker exec 4182f6961dbc ollama list
NAME                    ID              SIZE      MODIFIED
qwen3-embedding:0.6b    ac6da0dfba84    639 MB    3 seconds ago
qwen2.5:1.5b            65ec06548149    986 MB    About a minute ago
qwen2.5:3b              357c53fb659c    1.9 GB    3 weeks ago
```

Dernière ligne de `python -m pytest` avant d'écrire le moindre code :

```
============= 17 failed, 56 passed, 4 warnings in 64.49s (0:01:04) =============
```

Les 16 échecs attendus (8 dans `test_llm.py`, 8 dans `test_rag.py`), plus
`test_ci.py::test_workflow_works_in_the_project_folder` : le `ci.yml` à la racine du dépôt du
groupe pointe vers le dossier TP8 de Hajar (`Tps/Tp8/Hajar_Samouh/maintai-starter-tp8`), pas vers
le mien. Il n'y a qu'un `ci.yml` par dépôt.

## 2. Sprint 1 : du message du technicien à un incident vérifié

**Prédiction.** Sur les 5 messages de `messages.txt`, combien de réponses du LLM seront valides **sans** le schéma imposé ? Et avec ?

Sans : 0  ·  Avec : 5

Votre classe `Incident` et votre fonction `extraire_incident` :

```python
class Incident(BaseModel):
    """Le formulaire que le LLM doit remplir."""

    machine: str
    symptome: Literal["surchauffe", "vibration", "bruit", "fuite", "arret", "autre"]
    urgence: int = Field(ge=1, le=3)
    temperature_c: float | None = Field(default=None, ge=-20, le=150)


def extraire_incident(message: str, llm: LLM) -> Incident:
    """Demande au LLM de remplir le formulaire ; vérifie ; renvoie l'erreur une fois ; abandonne."""
    consigne = (
        "Extrais l'incident de ce message de technicien. Réponds uniquement en JSON "
        f"avec les champs machine, symptome, urgence (1 à 3), temperature_c.\n\n{message}"
    )
    for _ in range(2):
        brut = llm(consigne)
        try:
            return Incident.model_validate_json(brut)
        except ValidationError as err:
            consigne += (
                f"\n\nRéponse invalide : {err.errors()[0]['msg']}. "
                "Corrige-la et réponds uniquement en JSON."
            )
    raise ValueError("Le LLM n'a pas produit de JSON valide")
```

`python -m pytest tests/test_llm.py` : `10 passed in 0.67s`.

Sortie de `python -m maintai.llm "..."` pour deux messages, et le temps de réponse :

```
> python -m maintai.llm "la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin"
{"machine": "la presse 3", "symptome": "vibration", "urgence": 3, "temperature_c": 85.0}
TEMPS : 55.2 s

> python -m maintai.llm "Compresseur C2 : bruit métallique au démarrage, rien d'urgent"
{"machine": "Compresseur C2", "symptome": "bruit", "urgence": 1, "temperature_c": null}
TEMPS : 7.9 s
```

Les 5 messages de `messages.txt` (schéma imposé, température 0) :

| Message | Réponse | Temps |
|---|---|---|
| la presse 3 chauffe, 85 °C, et vibre fort depuis ce matin | presse 3 · vibration · 3 · 85.0 | 55,2 s |
| Compresseur C2 : bruit métallique au démarrage, rien d'urgent | C2 · bruit · 1 · null | 7,9 s |
| fuite d'huile sous le tour T1, la flaque grandit, j'ai arrêté la machine | T1 · fuite · 2 · null | 9,3 s |
| convoyeur 4 à l'arrêt complet, la ligne est bloquée | Convoyeur 4 · arret · 3 · null | 4,9 s |
| pompe P7 un peu chaude (62 degrés) mais tourne normalement | Pompe P7 · autre · 2 · 62.0 | 6,7 s |

Les 5 réponses sont valides (prédiction : 5 avec le schéma). La première est plus lente : le
modèle se charge en mémoire (Ollama dans Docker, sans carte graphique).

Un incident **valide mais faux** que vous avez obtenu : le message, la réponse, et ce qui est faux.

Message : « pompe P7 un peu chaude (62 degrés) mais tourne normalement ».
Réponse : `{"machine": "Pompe P7", "symptome": "autre", "urgence": 2, "temperature_c": 62.0}`.
Pydantic l'accepte (symptôme dans la liste, urgence entre 1 et 3, température dans les bornes),
mais l'urgence est fausse : la pompe « tourne normalement », ce devrait être 1. Le symptôme
« autre » est aussi discutable : « un peu chaude » correspond plutôt à « surchauffe ».

Autre cas : pour la presse 3, qui « chauffe » **et** « vibre », le formulaire n'a qu'une case
`symptome` : le modèle a choisi « vibration » et la surchauffe est perdue. Ici, c'est le
formulaire qui est trop étroit, pas le modèle qui se trompe.

## 3. Sprint 2 : chercher par le sens

**Prédiction.** Avec des morceaux de 30 mots, puis de 150 mots : lequel aura le meilleur hit@3 ? le meilleur hit@1 ? Pourquoi ?

Je pense que 150 mots aura le meilleur hit@3, car chaque morceau contient plus de contexte et a plus de chances d'inclure la réponse. Je pense que 30 mots aura le meilleur hit@1, car un petit morceau traite une idée plus précise, donc son vecteur est plus proche de la question.


Vos fonctions `decouper` et `chercher` :

```python
def decouper(texte: str, taille: int = 60, chevauchement: int = 15) -> list[str]:
    """Des morceaux de `taille` mots ; deux morceaux voisins partagent `chevauchement` mots."""
    if not 0 <= chevauchement < taille:
        raise ValueError("Il faut 0 <= chevauchement < taille")
    mots = texte.split()
    morceaux = []
    for debut in range(0, len(mots), taille - chevauchement):
        morceaux.append(" ".join(mots[debut:debut + taille]))
        if debut + taille >= len(mots):
            break
    return morceaux


def chercher(question: str, index: Index, embed: Embedder, k: int = 3) -> list[dict]:
    """Les k morceaux les plus proches de la question, du plus proche au moins proche."""
    q = normaliser(embed([question]))[0]
    scores = index.vecteurs @ q
    meilleurs = np.argsort(scores)[::-1][:k]
    return [{**index.morceaux[i], "score": round(float(scores[i]), 3)} for i in meilleurs]
```

Tests : `ruff check` → `All checks passed!` ; `python -m pytest` →
`1 failed, 72 passed, 4 warnings in 45.43s` (le seul échec est le `ci.yml` partagé, voir section 1).

Index par défaut (60 mots, chevauchement 15) et la question du polycopié :

```
> python -m maintai.rag.index
55 morceaux de 60 mots (chevauchement 15), vecteurs de 1024 nombres, 81 s -> ...\TP8\index
> python -m maintai.rag.index --question "Que faire si la vibration dépasse 15 mm/s ?"
0.671  procedure_vibration.md           # Procédure : vibration anormale Cette procédure s'applique à toutes l...
0.638  procedure_vibration.md           et 15 mm/s, la machine reste en service mais une inspection est progra...
0.580  procedure_vibration.md           dans le registre de maintenance. La remise en service n'est autorisée ...
> python -m maintai.rag.evaluate
hit@3 = 0.87 (13/15 questions)
  ratée : Le moteur de la presse est brûlant, faut-il l'arrêter ?
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
> python -m maintai.rag.evaluate -k 1
hit@1 = 0.53 (8/15 questions)
```

Sorties de `python -m maintai.rag.index` et `python -m maintai.rag.evaluate` (et `-k 1`) pour vos deux tailles :

```
> python -m maintai.rag.index --taille 30 --chevauchement 10
118 morceaux de 30 mots (chevauchement 10), vecteurs de 1024 nombres, 77 s -> ...\TP8\index
> python -m maintai.rag.evaluate
hit@3 = 0.80 (12/15 questions)
  ratée : Tous les combien faut-il vidanger l'huile de la presse hydraulique ?
  ratée : Pourquoi la presse 3 est-elle tombée en panne en 2024 ?
  ratée : Quelle pression doit-on avoir aux prises d'air de l'atelier ?
> python -m maintai.rag.evaluate -k 1
hit@1 = 0.53 (8/15 questions)

> python -m maintai.rag.index --taille 150 --chevauchement 30
22 morceaux de 150 mots (chevauchement 30), vecteurs de 1024 nombres, 41 s -> ...\TP8\index
> python -m maintai.rag.evaluate
hit@3 = 0.87 (13/15 questions)
  ratée : Où faut-il jeter les chiffons pleins d'huile ?
  ratée : Quand a-t-on changé la courroie du compresseur C1 ?
> python -m maintai.rag.evaluate -k 1
hit@1 = 0.67 (10/15 questions)
```

| Taille, chevauchement | Morceaux | Durée de l'index (s) | hit@1 | hit@3 |
|---|---|---|---|---|
| 30, 10 | 118 | 77 | 0,53 (8/15) | 0,80 (12/15) |
| 60, 15 (défaut) | 55 | 81 | 0,53 (8/15) | 0,87 (13/15) |
| 150, 30 | 22 | 41 | 0,67 (10/15) | 0,87 (13/15) |

**Écart avec la prédiction.** Pour hit@3, 150 mots fait au moins aussi bien que 30 mots
(0,87 contre 0,80) : prédiction juste. Pour hit@1, la prédiction est fausse : 150 mots fait mieux
(0,67) que 30 mots (0,53). Un petit morceau est plus précis, mais il perd le contexte : il ne dit
plus de quelle machine ou de quel document il parle, et beaucoup de petits morceaux se
ressemblent (118 morceaux en concurrence). L'index de 150 mots est aussi le plus rapide à
construire (22 vecteurs à calculer, 41 s).

Une question ratée : quel morceau la recherche a-t-elle rendu à la place, et pourquoi selon vous ?

« Tous les combien faut-il vidanger l'huile de la presse hydraulique ? » est ratée avec 30 et
60 mots, et trouvée avec 150 mots.

Avec l'index de 30 mots, la recherche rend à la place :

```
> python -m maintai.rag.index --question "Tous les combien faut-il vidanger l'huile de la presse hydraulique ?"
0.568  notice_presse_hydraulique.md     Groupe hydraulique de 30 kW, réservoir de 250 litres d'huile HLP 46. #...
0.552  manuel_atelier.md                jamais laisser un chariot à moins de deux mètres d'une presse en fonct...
0.538  notice_presse_hydraulique.md     # Notice : presse hydraulique PH-200 (presses 1 à 4) ## Description Pr...
```

Le premier morceau est le bon document mais le mauvais passage : la description du groupe
hydraulique, qui contient « huile » et « hydraulique » mais pas l'intervalle de vidange. Le
deuxième vient d'un autre document et ne parle que d'une « presse » ; le troisième est le titre
de la notice.

Selon moi, la recherche a trouvé les morceaux qui partagent le **vocabulaire** de la question
(presse, huile, hydraulique), pas celui qui contient la **réponse**. Le passage de la vidange est
une ligne courte du plan d'entretien (des heures et le mot « vidange ») : coupée en morceaux de
30 mots, elle se retrouve loin du titre qui nomme la presse hydraulique. Son vecteur ne ressemble
plus assez à la question, et des morceaux plus « proches en mots » passent devant. Avec 150 mots,
le nom de la machine et le plan d'entretien sont dans le même morceau, et la question est trouvée.

## 4. Décision : l'ADR 007 « taille des morceaux »

Copiez `docs/adr/000-modele.md` en `docs/adr/007-taille-des-morceaux.md` et remplissez-le avec **vos** mesures.

Fait : morceaux de **150 mots, chevauchement 30** (meilleur hit@1 : 0,67, hit@3 : 0,87, index le
plus rapide : 41 s). Le coût : en séance 11, le LLM lira 3 × 150 mots par question, ce qui allonge
la consigne et le temps de réponse sur un portable sans carte graphique.

## 5. Questions de compréhension

1. Pourquoi `extraire_incident` reçoit-elle le LLM en paramètre ? Que se passerait-il dans la CI de GitHub sinon ?
Pour pouvoir remplacer le vrai modèle par un faux dans les tests, qui deviennent rapides et reproductibles. Sinon, la CI de GitHub, où Ollama ne tourne pas, échouerait avec une erreur de connexion.
2. Votre test `test_une_reponse_invalide_est_renvoyee_une_fois_avec_l_erreur` passe. Prouve-t-il que le vrai modèle corrige ses erreurs ?
Non. Le faux LLM renvoie une réponse valide écrite à l'avance. Le test prouve seulement que le code renvoie l'erreur une fois et accepte la seconde réponse.
3. Pourquoi faut-il le même modèle d'embedding pour l'index et pour les questions ?
Chaque modèle construit son propre espace de vecteurs. Comparer des vecteurs de deux modèles différents donne des scores sans signification.
4. Un score de 0,40 entre une question et un morceau : est-ce une bonne correspondance ?
Probablement pas. Dans l'exemple du cours, une phrase sans rapport obtient 0,38 et une phrase proche 0,634. Il faut toutefois comparer avec les autres scores et lire le morceau.

## 6. Le rendu Git

Branche, commits, lien de la pull request, état de la CI (verte ?) :

…

## 7. Ce qui reste flou

Tout est clair
