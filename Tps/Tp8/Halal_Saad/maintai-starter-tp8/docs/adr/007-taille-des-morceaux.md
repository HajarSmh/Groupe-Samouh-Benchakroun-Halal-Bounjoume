# ADR 007 : taille des morceaux

**Groupe :** G6  ·  **Membres :** [Samouh Hajar - Benchakroune Imane - Halal Saad - Bounjoume Oussama]  ·  **Date :** 23/12/2026 17h40

## Contexte
 
La recherche par le sens découpe les documents en morceaux. Leur taille change ce que la recherche retrouve et ce que le LLM devra lire en séance 11. Nous avons comparé deux tailles sur 15 questions de test.
 
| Taille, chevauchement | Morceaux | Durée de l'index | hit@1 | hit@3 |
|---|---|---|---|---|
| 30, 10 | 118 | 87 s | 0,53 (8/15) | 0,80 (12/15) |
| 150, 30 | 22 | 57 s | 0,67 (10/15) | 0,87 (13/15) |
 
## Décision
 
Morceaux de 150 mots avec un chevauchement de 30 mots.
 
## Conséquences
 
- Meilleurs résultats sur nos mesures : deux questions de plus au rang 1, une de plus dans les trois premiers.
- Moins de vecteurs à calculer et à ranger.
- Coût en séance 11 : avec k = 3, le LLM peut lire jusqu'à 450 mots, contre 90 avec des morceaux de 30 mots. La réponse sera plus lente, avec plus de texte hors sujet.
- Limites : 15 questions seulement, donc une question pèse environ 0,07. Certaines questions trouvées avec 30 mots sont ratées avec 150 (les chiffons pleins d'huile).
 
