# FICHE TECHNIQUE — JCIA 2027 / CAMEROON AI AWARDS (2 pages max)

**Projet :** Safinum Lingua — Infrastructure IA Multilingue d'Inclusion Financière  
**Équipe :** Dev space ICT (Cameroun)  
**Catégorie recommandée :** **Fintech et inclusion financière** *(secondaire : Langues nationales et industries créatives)*  
**Thème JCIA 2027 :** *« Penser l'intelligence artificielle au Cameroun, pour le Cameroun »*

---

## 1. Problématique & Impact Socio-Économique (Critère : 25 %)

Au Cameroun, des millions de citoyens (commerçants, agriculteurs, artisans, zones rurales et périurbaines) restent exclus ou vulnérables face aux services financiers numériques en raison de **deux barrières cumulées** :
1. **La barrière linguistique** : les interfaces USSD, Mobile Money, Web, SMS, GAB/ATM et centres vocaux sont quasi exclusivement en français ou en anglais.
2. **La barrière technologique et d'alphabétisation** : une grande partie des usagers utilise un téléphone basique (sans Internet) ou préfère interagir à la voix.

**Impact concret de Safinum Lingua :**
- Permet à tout citoyen de consulter son solde, transférer de l'argent, payer ses factures (ENEO, CAMWATER, CANAL+, CAMTEL), acheter du crédit (MTN, Orange) ou retirer au GAB dans **9 langues nationales camerounaises** (**Duálá, Ewondo, Ɓasaá, Ghɔmálá', Mə̀dûmbà, Fulfulde, Haoussa, Bulu, Pidgin/Kamtok**) + Français et Anglais.
- **Zéro smartphone requis** : fonctionne nativement sur **USSD (`*123#`, GSM-7 strict ≤ 182 septets)**, **SMS (1 segment)**, **Vocal IVR** et **GAB/ATM**, en plus du **Mobile** et du **Web**.
- Réduit drastiquement les erreurs de transfert et les risques d'arnaque liés à la mauvaise compréhension des frais ou des confirmations.

---

## 2. Innovation IA & Architecture Technique (Critère : 25 %)

Safinum Lingua n'est pas un simple traducteur de texte : c'est un **middleware IA omnicanal plug-and-play** conçu pour se brancher devant n'importe quelle banque, microfinance ou opérateur Mobile Money sans modifier son cœur métier.

- **Architecture hybride souveraine (local + cloud)** :
  - **IVR Vocal Multimodal Intelligent** : propulsé par **`gemini-3.1-flash-lite`** (latence ~2,4 s, repli `gemini-2.5-flash`), il comprend l'audio naturel dans les langues locales, évalue la faisabilité bancaire de la requête, extrait les entités (montant, bénéficiaire, téléphone) et répond vocalement dans la langue configurée.
  - **Traduction Neuronale & Correction Hors-Ligne** : modèles quantifiés locaux **CTranslate2 (`flagship-ai/cameroon-int8`)**, **OPUS-MT-Bantu/Mul** et **T5 FR/EN** (services dédiés ports `3001` et `3002`).
  - **Synthèse Vocale Fluide Calibrée sur Corpus Natifs** : tonalité calibrée sur le dataset camerounais **SOREVA (CC-BY-4.0)**, avec repli local **Meta MMS-TTS**, et **formateur audio dynamique** convertissant en temps réel n'importe quel montant (`253 177 FCFA` → *« deux cent cinquante-trois mille cent soixante-dix-sept francs CFA »*) et numéro de téléphone (`+237 657 09 64 50` → blocs camerounais naturels sans jamais avaler les zéros).
- **Continuité multicanale** : une transaction initiée en Ewondo sur USSD peut être confirmée sur Mobile ou Web dans la même langue avec traçabilité `X-Trace-Id`.

---

## 3. Maturité de la Solution & Preuves de Fonctionnement (Critère : 20 %)

**Statut : Prototype fonctionnel complet, déjà éprouvé en conditions réelles** (finaliste et évalué en direct sur les 6 terminaux du bac à sable bancaire SAFINUM).

| Indicateur vérifié | Valeur mesurée |
| --- | --- |
| Canaux bancaires opérationnels | **6 / 6** (`USSD`, `Mobile`, `Web`, `SMS`, `GAB/ATM`, `Vocal IVR`) |
| Langues prises en charge | **11** (9 langues nationales camerounaises + FR + EN) |
| Couverture terminologique vérifiée | **192 clés × 11 langues = 2 112 chaînes** (152 UI + 40 templates) |
| Conformité contraintes matérielles | **0 dépassement** (USSD ≤ 182 septets GSM-7, GAB ≤ 18/38 car., SMS 1 segment) |
| Qualité linguistique | **Audit complet A-à-Z** + garde-fou automatisé (0 faux emprunt inventé) |
| Suite de tests automatisés (`pytest`) | **17 / 17 tests passés** + endpoint temps réel `GET /api/jcia-compliance` |

---

## 4. Éthique, Souveraineté & IA Responsable — Normes UNESCO / CAIPI (Critère : 15 %)

- **Confidentialité dès la conception (*Privacy-by-Design*)** : anonymisation stricte par variables dynamiques (`{name}`, `{amount}`, `{phone}`, `{reference}`). Aucune donnée bancaire personnelle n'est jamais stockée en dur ni injectée dans les gabarits de traduction.
- **Supervision humaine (*Human-in-the-Loop*)** : toute opération financière (transfert, retrait, paiement de facture) impose une **confirmation explicite en 2 tours** affichant le montant, les frais exacts et le bénéficiaire avant tout débit.
- **Souveraineté et respect linguistique** : zéro invention de faux emprunts phonétiques (les termes techniques sans équivalent attesté comme `carte`, `PIN`, `FCFA` restent intacts) ; respect des règles grammaticales locales (ex. distinction Ewondo `bele` au présent vs `bili` à l'infinitif/futur).
- **Transparence des données** : datasets open-source documentés (`OlameMend/soreva` CC-BY-4.0, `FredMike23/french-FULFULDE-ADAMAOUA`, `BATBAINA/fulfulde-dataset-asr-agri`, `michsethowusu/english-cameroon-pidgin_sentence-pairs_mt560`) et endpoint public `/api/jcia-compliance`.

---

## 5. Équipe & Modèle de Déploiement (Critères : 10 % + 5 %)

- **Équipe Dev space ICT** : ingénieurs logiciels, IA/NLP, intégration API bancaire et UX inclusive basés au Cameroun, ayant démontré leur capacité d'exécution sur un système multicanal complet en production.
- **Modèle économique B2B2C** : licence SaaS / API *middleware* (facturation par volume de sessions ou abonnement mensuel) auprès des banques, établissements de microfinance (EMF), opérateurs Mobile Money et administrations publiques (e-Gov).
- **Feuille de route 2027** : extension à 15+ langues nationales camerounaises, déploiement pilote avec 1 EMF partenaire au Cameroun, et publication d'un SDK open-source de normalisation audio/USSD pour l'écosystème IA camerounais.

*(Pour compléter avant export PDF : ajouter les noms, rôles, âges et contacts des membres de l'équipe Dev space ICT).*
