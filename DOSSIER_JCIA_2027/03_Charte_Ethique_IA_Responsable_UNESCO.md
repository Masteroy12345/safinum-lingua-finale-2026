# CHARTE ÉTHIQUE & IA RESPONSABLE — CONFORMITÉ JCIA 2027 (UNESCO / CAIPI)

**Projet :** Safinum Lingua (Équipe Dev space ICT)  
**Référentiel :** Recommandation de l'UNESCO sur l'éthique de l'intelligence artificielle & Critère Éthique JCIA 2027 (15 % de la note).

---

## 1. Protection de la vie privée et des données bancaires (*Privacy-by-Design*)
- **Anonymisation par variables dynamiques** : les noms de clients (`{name}`, `{beneficiary}`), montants (`{amount}`, `{fee}`, `{total}`), numéros de téléphone (`{phone}`, `{to_phone}`) et références (`{reference}`) sont systématiquement isolés avant toute traduction.
- **Zéro donnée sensible en dur** : un test automatisé bloquant (`test_banking_security_numbers_client_names_and_studio_endpoints`) vérifie en continu qu'aucune des 2 112 chaînes statiques ne contient de numéro de téléphone ou de somme personnelle.
- **Pas de persistance non sollicitée** : les sessions USSD/IVR sont éphémères en mémoire et purgent automatiquement l'état après expiration.

## 2. Contrôle humain et sécurité des transactions (*Human-in-the-Loop*)
- **Double validation obligatoire** : aucune action financière irréversible (transfert, achat de crédit, paiement de facture, retrait GAB) n'est exécutée sur une simple intention IA. L'utilisateur reçoit toujours un récapitulatif clair dans sa langue (montant, frais exacts, bénéficiaire) et doit confirmer explicitement au tour suivant.
- **Refus sûr des requêtes hors périmètre** : sur le canal vocal IVR, `gemini-3.1-flash-lite` vérifie d'abord la faisabilité bancaire de la requête et décline poliment dans la langue configurée toute demande non bancaire ou ambiguë.

## 3. Inclusion, équité et accessibilité universelle
- **Inclusion sans smartphone** : prise en charge native des téléphones basiques via **USSD (`*123#`, GSM-7 strict ≤ 182 septets)**, **SMS (1 segment)** et **Vocal IVR** pour les personnes peu alphabétisées ou malvoyantes.
- **Équité territoriale et linguistique** : couverture équilibrée de **9 langues nationales** représentant les grandes aires culturelles du Cameroun (Littoral, Centre, Sud, Ouest, Nord, Extrême-Nord, Adamaoua, Nord-Ouest, Sud-Ouest) + Français et Anglais.

## 4. Souveraineté linguistique et intégrité culturelle
- **Respect des langues nationales** : refus strict des faux emprunts phonétiques inventés (garde-fou automatisé interdisant les déformations telles que `karte`, `kɛtɛ`, `kàd`, `karti`, `kredit`, `faktir`, `telefon`, etc.). Les termes techniques sans équivalent attesté restent intacts.
- **Rigueur grammaticale** : intégration des retours de locuteurs natifs (ex. distinction grammaticale Ewondo entre `bele` au présent et `bili` à l'infinitif/futur/impératif).

## 5. Transparence, explicabilité et traçabilité
- **Origine documentée des données** : tous les datasets utilisés sont publics et sourcés (`OlameMend/soreva` sous licence CC-BY-4.0, `FredMike23/french-FULFULDE-ADAMAOUA`, `BATBAINA/fulfulde-dataset-asr-agri`, `michsethowusu/english-cameroon-pidgin_sentence-pairs_mt560`).
- **Auditabilité en temps réel** : chaque requête est journalisée avec son `trace_id`, son intention, sa latence et sa conformité GSM-7 sur le tableau de bord `/` et exposée via l'endpoint public `GET /api/jcia-compliance`.
- **Architecture hybride souveraine** : les moteurs de traduction neuronale (`CTranslate2`, `OPUS-MT`), de correction (`T5`) et de synthèse vocale de secours (`Meta MMS-TTS`) fonctionnent **100 % localement hors-ligne**, limitant la dépendance aux clouds étrangers.
