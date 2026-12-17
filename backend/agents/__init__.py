"""Agents IA de Mercuriale (ticket #18).

- agent.py : la classe mère Agent (appel à l'IA, réponse JSON, outils communs)
  et l'interface ClientIA, que chaque fournisseur d'IA implémente.
- agent_lecture.py : AgentLecture, qui lit une facture ou un devis.

Règle des CMO reprise ici : l'IA lit et recopie, elle ne calcule jamais.
Les calculs sont faits par backend/calculs.py (#20).
"""
