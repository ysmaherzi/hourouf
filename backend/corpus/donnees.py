"""Données de référence saisies à la main ; les ouvertures sont vérifiées à l'import."""

NOMS_FR = """L'Ouverture|La Vache|La Famille d'Imran|Les Femmes|La Table servie|Les Bestiaux|Al-Araf
Le Butin|Le Repentir|Jonas|Houd|Joseph|Le Tonnerre|Abraham|Al-Hijr|Les Abeilles|Le Voyage nocturne
La Caverne|Marie|Ta-Ha|Les Prophètes|Le Pèlerinage|Les Croyants|La Lumière|Le Discernement
Les Poètes|Les Fourmis|Le Récit|L'Araignée|Les Romains|Luqman|La Prosternation|Les Coalisés|Saba
Le Créateur|Ya-Sin|Les Rangés|Sad|Les Groupes|Le Pardonneur|Les Versets détaillés|La Consultation
Les Ornements|La Fumée|L'Agenouillée|Al-Ahqaf|Muhammad|La Victoire éclatante|Les Appartements|Qaf
Qui éparpillent|At-Tur|L'Étoile|La Lune|Le Tout Miséricordieux|L'Événement|Le Fer|La Discussion
L'Exode|L'Éprouvée|Le Rang|Le Vendredi|Les Hypocrites|La Grande Perte|Le Divorce|L'Interdiction
La Royauté|La Plume|Celle qui montre la vérité|Les Voies d'ascension|Noé|Les Djinns|L'Enveloppé
Le Revêtu d'un manteau|La Résurrection|L'Homme|Les Envoyés|La Nouvelle|Les Anges qui arrachent
Il s'est renfrogné|L'Obscurcissement|La Rupture|Les Fraudeurs|La Déchirure|Les Constellations
L'Astre nocturne|Le Très-Haut|L'Enveloppante|L'Aube|La Cité|Le Soleil|La Nuit|Le Jour montant
L'Ouverture de la poitrine|Le Figuier|L'Adhérence|La Destinée|La Preuve|La Secousse
Les Coursiers|Le Fracas|La Course aux richesses|Le Temps|Les Calomniateurs|L'Éléphant|Quraych
L'Ustensile|L'Abondance|Les Infidèles|Les Secours|Les Fibres|Le Monothéisme pur|L'Aube naissante
Les Hommes"""
NOMS_FR = [nom for ligne in NOMS_FR.splitlines() for nom in ligne.split("|")]

OUVERTURES = {
    2: "الم", 3: "الم", 7: "المص", 10: "الر", 11: "الر", 12: "الر", 13: "المر", 14: "الر",
    15: "الر", 19: "كهيعص", 20: "طه", 26: "طسم", 27: "طس", 28: "طسم", 29: "الم", 30: "الم",
    31: "الم", 32: "الم", 36: "يس", 38: "ص", 40: "حم", 41: "حم", 42: "حمعسق", 43: "حم",
    44: "حم", 45: "حم", 46: "حم", 50: "ق", 68: "ن",
}  # fmt: skip
