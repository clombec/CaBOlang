# DUL (Dental Unified Language) : inventaire (v0, brouillon)

DUL est la norme de données commune à CaBO et à ses connecteurs (OrthoAParse,
LogosParse, CaBOme…). Elle est codée dans le paquet **CaBOlang**.

2026-11-29. Proposition à relire (voir CABO-54). Codé dans CaBOlang v0.1.0 : règles
communes, manifeste, actions, `device` et `media_file` ; le reste viendra type par type.

2026-12-18, DUL 0.3 (plan multi-connecteurs, CaBO `docs/PLAN_CONNECTEURS.md`) :
clés de rapprochement dans le manifeste (§ 13), `patient.external_ids` et `url`
codés, `media_file.patient` et `url`, `gallery.date`, action `gallery.deposit_photo`.

2026-12-18, DUL 0.3.1 (décision 10 du plan) : marqueur `identity` sur les champs qui disent
qui est le patient (nom, prénom, téléphone, email, adresse, date de naissance), `patient.address`
codé. **Seul `patient` porte l'identité** ; les autres types ne désignent un patient que par son
id (vérifié par `cabolang.testing.check_identity`). Le texte libre reste `pii` sans `identity`.

2026-12-19, DUL 0.4.0 (revue des types, étape 6b du plan, 1 : les personnes) : `partner`
disparaît ; `person` couvre le personnel et les prothésistes (rôles `practitioner`,
`assistant`, `secretary`, `prosthetist`, `other` ; `external` pour un prothésiste ou un
laboratoire) ; `staff_group` pour les groupes d'assignation. Les ids sont neutres : CaBO ne
construit jamais un chemin du logiciel (OA : `7` pour `/users/7`, `secretaires` pour
`/config/groups/secretaires`).

2026-12-19, DUL 0.5.0 (étape 6b, 2 : les rendez-vous) : `appointment` a la même forme pour
tous les logiciels ; `slot_label` et `type_label` disparaissent (CaBO lit les libellés dans
`appointment_type` / `slot_type`) ; `patient_candidates` remplace `unresolved_appointment`,
qui disparaît. Filtres standard d'`appointment` (§ 4.1). `appointment_type` gagne `order` et
`duration` et perd ses `tags`, comme `slot_type` : le sens d'un type (empreinte, bilan…) se
règle dans CaBO, par id (« Catégories de rendez-vous »). Un rendez-vous annulé est gardé avec
`cancelled`.

2026-12-19, DUL 0.6.0 (étape 6b, 3 : les statistiques) : `native_stat` (le tableau mensuel
d'OA) est remplacé par `patient_stage_count` (mois, étape `treatment` / `retention` /
`monitoring`, rang dans l'étape, nombre de patients), § 10.1.

2026-12-19, DUL 0.7.0 (étape 6b, 4 : les actes prothésistes) : type `lab_act` (§ 5.3), le
patient par son id seulement ; `task.fields` disparaît ; actions `lab_act.create`,
`lab_act.update`, `lab_act.complete` à la place de `task.create` (genre `lab_act`),
`task.update_field` et `task.completion_form` ; `act_type` perd `task_kind` et gagne
`default_prosthetist`.

2026-12-19, DUL 0.8.0 (étape 6b, 5 : le reste, 1re partie) : `planning_day` et
`display_setting` disparaissent ; le planning du jour est construit par CaBO à partir de
`appointment` (rendez-vous d'un jour : `from` = `to`), et les couleurs viennent de
`slot_type` et `appointment_type`.

2026-12-19, DUL 0.9.0 (étape 6b, 5 : le reste, 2e partie) : `task` ne nomme plus personne
(`patient_name`, `patient_url`, `assigned_to_name` et `appointment_at` retirés : CaBO
trouve les noms dans `patient` et `person`) ; `patient` perd `color` et `archive_delay`
(inutilisés), `url_file` et `url_clinical` deviennent `url` ; le libellé d'une
`task_list` (nom d'un membre du cabinet) n'est plus `pii`.

2026-12-19, DUL 0.10.0 (étape 6b, 5 : le reste, 3e partie) : `fee_note_form` typé
(`FeeNoteInstallment`, `Choice`) ; `gallery` perd `number` et `uuid`, `created` devient une
date-heure ; `photo_series` perd `uuid` et ses `labels` sont des `Choice` ; les actions
`gallery.rename`, `gallery.add_photo` et `photo.set_label` prennent l'id de la galerie ou
de la photo (le connecteur retrouve ses numéros internes) ; `gallery.create` rend id, url,
titre, et `gallery.add_photo` l'id de la photo.

2026-12-20, DUL 0.10.1 : `Connector.forget()` efface ce que le connecteur garde sur la
machine (réglages, caches, secrets du trousseau), pour la remise à zéro de CaBO. Facultatif :
ne fait rien par défaut.

2026-12-22, DUL 0.11.0 (CaBO `docs/PLAN_CONNECTEURS.md`, étape 6c : un seul module Photos) :
une seule action d'envoi de photo, **`photo.file`** (patient, image, nom du fichier, jour ;
en option libellé, titre de galerie, galerie existante), dont la réponse est un `PhotoFiled`
(`cabolang.photos`) : où la photo est allée, et si le libellé ou le titre n'a pas pu être
posé. `gallery.create`, `gallery.rename`, `gallery.add_photo`, `gallery.deposit_photo` et
`photo.set_label` disparaissent : ce sont des détails internes des connecteurs.

2026-12-18, DUL 0.3.2 : autorisation d'un connecteur depuis CaBO (consentement OAuth donné une
fois par machine) : `Connector.needs_authorization()`, `authorization_start()` (adresse de la
page de consentement), `authorization_finish(callback_url)`. Facultatif, désactivé par défaut.

Ce document recense toutes les données que les connecteurs peuvent fournir à CaBO et toutes les
écritures que CaBO peut leur demander. Il couvre les connecteurs de logiciel métier
(OrthoAdvance, Logosw, OralData) et les autres connecteurs (réseau local, SMS, mail,
équipements).

La colonne « OA aujourd'hui » indique d'où vient la donnée dans orthoaget, ou `—` si
OrthoAdvance ne la fournit pas (ou pas encore), ou `?` si c'est à vérifier.

---

## 0. Principes

1. **Tout est un type de données**, nommé par un identifiant stable (`patient`,
   `appointment`, `task`…). La liste est ouverte :
   - **Un type inconnu de CaBO est ignoré.** Un connecteur peut fournir plus que ce que CaBO
     sait lire.
   - **Un type propre à un cabinet** porte le préfixe `x-<cabinet>.` (ex.
     `x-cab1.proth_plan`). Seuls les modules custom de ce cabinet le lisent.
2. **Chaque type déclare ses champs** : nom, type, obligatoire ou non.
   - **Ajouter un champ facultatif ne casse rien** : c'est une version mineure du type.
   - **Renommer ou retirer un champ** est une version majeure.
3. **Un champ absent n'est pas un champ vide.** Le manifeste du connecteur (§ 13) liste,
   pour chaque type, les champs qu'il remplit.
   - **Champ non fourni** : CaBO masque la colonne ou la fonction qui en dépend.
   - **Champ fourni mais vide** pour un enregistrement : la valeur s'affiche vide.
   - Exemple : un connecteur ajoute `assistant` aux rendez-vous. OrthoAdvance ne le déclare
     pas, donc le CaBO actuel ne voit aucune différence.
4. **Chaque enregistrement a un champ `extra`**, un dictionnaire libre pour ce qui n'est
   pas encore déclaré. Les modules génériques ne le lisent jamais. Un module custom peut le
   lire. Ce qui sert à plusieurs cabinets passe ensuite d'`extra` à un vrai champ.
5. **Identifiants :**
   - **`id` est un texte opaque**, unique pour un connecteur et un type. CaBO n'impose
     jamais un entier.
   - **Une référence** `ref<type>` est l'`id` d'un enregistrement du même connecteur.
   - **Relier un même patient entre deux connecteurs** (Logosw et OralData) est le rôle de
     CaBO (`PatientLink`), pas celui du contrat.
6. **Les libellés viennent du connecteur.** Catalogues de types de rdv, de genres de
   tâches, de catégories et d'actes ont un `label` affiché tel quel. CaBO ne code en dur
   aucun libellé de logiciel métier.
7. **Étiquettes normalisées (`tags`).** Quand CaBO doit raisonner sur un élément de
   catalogue (« ce type de rdv est une empreinte », « ce groupe de patients est en
   contention »), l'élément porte des `tags` choisis dans une petite liste connue de CaBO
   (§ 3.4).
   - **Le connecteur les remplit s'il sait.**
   - **Sinon le cabinet les choisit dans la configuration de CaBO.** On remplace ainsi les
     règles codées en dur d'aujourd'hui : « semestre », « empreinte », plages E10/E30/D80.
8. **Formats :**
   - dates `AAAA-MM-JJ` ; heures locales `HH:MM` (Europe/Paris) ; dates-heures ISO 8601 avec
     fuseau ;
   - durées en minutes (entier) ;
   - montants en `decimal` en euros (jamais du texte comme « 450,00 € ») ;
   - couleurs `#rrggbb`.
9. **Lectures et écritures :**
   - **Lecture par type**, avec des filtres standard : période (`from`/`to`), `patient`,
     `updated_since`.
   - **Écriture par actions nommées** (§ 12). Chaque action est une capacité déclarée dans
     le manifeste.
10. **Données personnelles.** Chaque champ porte un marqueur `pii` (nom, téléphone, texte
    libre…). CaBO sait ainsi quoi exclure des statistiques anonymes, des logs et des envois
    à Claude. Les champs qui disent **qui** est le patient portent en plus
    `identity` : ils n'existent que dans `patient`, que CaBO range dans un seul coffre chiffré
    ; tout le reste ne connaît que des ids. (Reste `appointment.patient_display_name`, pour un
    rendez-vous sans id de patient.)

### Types de base des champs

| Type | Sens |
|---|---|
| `text` | Chaîne. `text*` = obligatoire (vaut pour tous les types). |
| `int`, `decimal`, `bool` | Nombre entier, nombre décimal, oui/non |
| `money` | `decimal`, euros, 2 décimales |
| `date`, `time`, `datetime` | Voir principe 8 |
| `minutes` | Durée, entier |
| `color` | `#rrggbb` |
| `url` | Lien qui ouvre la fiche dans le logiciel source (« deep link ») |
| `ref<type>` | Identifiant d'un enregistrement d'un autre type, même connecteur |
| `list<…>` | Liste ordonnée |
| `enum{…}` | Valeur prise dans une liste fermée connue de CaBO |
| `tags` | `list<text>` pris dans la liste du § 3.4 |
| `extra` | Dictionnaire libre (principe 4), présent sur tous les types |

Chaque enregistrement a en plus `id: text*`, `updated_at: datetime` et `extra`. Ces champs
ne sont pas répétés dans les tableaux.

---

## 1. Cabinet et organisation

### 1.1 `practice`, le cabinet (un seul enregistrement)

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `name` | text* | Nom du cabinet | — (`.env` de CaBO) |
| `address`, `phone`, `email` | text | Coordonnées | — |
| `software_name` | text* | Nom affiché du logiciel (« OrthoAdvance »), remplace le nom écrit en dur dans les templates | — |
| `software_url` | url | Accueil du logiciel | `connexion.url` de config.yaml |
| `school_zone` | enum{A,B,C} | Zone des vacances scolaires | — (zone B en dur dans CaBO) |
| `country_holidays` | text | Calendrier des jours fériés (`FR`) | — (en dur) |

### 1.2 `person`, le personnel et les prothésistes

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `display_name` | text* | Nom affiché | membres du cabinet / prothésistes |
| `first_name`, `last_name` | text | | prothésistes |
| `initials` | text | Initiales (« AB ») | prothésistes |
| `roles` | list<enum{practitioner, assistant, secretary, prosthetist, other}> | Une personne peut avoir plusieurs rôles ; un laboratoire est un `prosthetist` | prothésistes : `prosthetist` |
| `external` | bool | Hors du cabinet (prothésiste, laboratoire) | prothésistes |
| `active` | bool | | — |
| `color` | color | Couleur dans l'agenda | ? |

Ce ne sont pas des données patient : aucun champ n'est marqué `identity`.

L'`id` OA d'un membre est le numéro de `/users/7` (`7`) : le `praticien_id` du calendrier.
Celui d'un prothésiste est son ID OA. Le connecteur traduit ; CaBO ne construit jamais un
chemin OA.

Le personnel CaBO (`StaffMember` : présences, connexion, PIN) reste propre à CaBO.

### 1.3 `staff_group`, les groupes d'assignation (ex. « secrétaires »)

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `label` | text* | | groupes des membres du cabinet |
| `members` | list<ref<person>> | | ? |
| `roles` | list<enum person.roles> | Rôles que le groupe représente | ? |

L'`id` OA est le nom du groupe : `secretaires` pour `/config/groups/secretaires`.

### 1.4 `chair`, les fauteuils et salles de soins

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `label` | text* | « Fauteuil 2 B » | MetatypesFauteuils `fauteuils` (value) |
| `short_label` | text | « F2b » | normalisé par `transform` |
| `kind` | enum{chair, room, other} | | — |
| `room` | text | Salle qui contient le fauteuil | — |
| `order` | int | Ordre d'affichage | ? |
| `active` | bool | | ? |

---

## 2. Patients

### 2.1 `patient`

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `first_name`, `last_name` | text* (pii) | | users / users_db |
| `display_name` | text* (pii) | Tel que le logiciel l'affiche | users `name` |
| `birth_date` | date (pii) | Indispensable pour rapprocher Logosw et OralData | ? |
| `sex` | enum{f, m, other} | | ? |
| `mobile`, `email` | text (pii) | Coordonnées propres du patient | `get_patient_mobile` |
| `external_ids` | dict | Ids du patient dans d'autres logiciels, par connecteur (`{"logos": "186137"}`) ; sert à le rapprocher entre connecteurs | — |
| `address` | text (pii) | | ? |
| `status` | enum{active, archived} | | ? |
| `stats_group` | ref<patient_group> | Groupe de stats (traitement, contention…) | user_params `user_statistics_group` |
| `coverage_type` | text | Couverture sociale (CMU, CSS…) | user_params `type_cs` |
| `insurer` | text | Mutuelle | — |
| `referrer` | text | Dentiste correspondant | — |
| `first_visit` | date | Première consultation | calculé depuis les rdv |
| `url` | url | Dossier du patient dans le logiciel | ? |
| `url_photos`, `url_payments` | url | Autres pages utiles | — |
| `created_at` | datetime | | ? |

### 2.2 `patient_group`, les groupes de statistiques

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `label` | text* | « traitement » | valeurs de `user_statistics_group` |
| `tags` | tags | `treatment`, `retention`, `monitoring`, `waiting`, `finished` | — (en dur dans `capacity_services`) |

### 2.3 `patient_contact`, les responsables, payeurs et destinataires

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `patient` | ref<patient>* | | |
| `display_name` | text* (pii) | | sms_recipients `title`, fee_note `recipients` |
| `relation` | text | Libellé (« Mère ») | sms_recipients `relation` |
| `relation_tag` | enum{self, parent, guardian, other} | | `recipient_group` |
| `mobile`, `email` | text (pii) | | `portable_value` |
| `is_payer` | bool | Peut recevoir une note d'honoraires | fee_note `recipients` |
| `is_sms_recipient`, `is_mail_recipient` | bool | | |

### 2.4 `treatment`, les traitements et leurs phases

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `patient` | ref<patient>* | | |
| `label` | text | « Multi-attaches 2 arcades » | ? |
| `phase` | tags | `consultation`, `bilan`, `waiting`, `active`, `retention`, `monitoring`, `finished` | déduit des rdv et du groupe |
| `start`, `end`, `planned_end` | date | | — (CaBO déduit le début depuis la 1re empreinte) |
| `semesters_planned`, `semesters_done` | int | | ? |
| `total_fee` | money | | ? |

### 2.5 `prior_approval`, l'entente préalable (DEP)

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `patient` | ref<patient>* | | |
| `status` | text | « A demander », « Accordée »… | planning_day `dep` |
| `status_tag` | enum{to_request, requested, granted, refused} | | — |
| `date`, `reference` | date, text | « AA 12 » | dans le texte de `dep` |

### 2.6 `quote`, les devis

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `patient` | ref<patient>* | | |
| `date`, `amount` | date, money | | ? |
| `status` | enum{draft, given, signed, refused, expired} | | ? |
| `url` | url | | ? |

---

## 3. Référentiels de l'agenda

### 3.1 `appointment_type`, les types de rendez-vous

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `label` | text* | « 1ere CS », « Contrôle » | appointment_types `label` |
| `color` | color | | appointment_types `color` |
| `order` | entier | Rang dans les listes du logiciel | ordre de la liste |
| `duration` | minutes | Durée par défaut | — |

L'id d'un type est celui que donnent les rendez-vous (OA : son libellé ; Logos : `<Type id>`).
Le type ne dit pas ce qu'il veut dire pour CaBO : chaque cabinet range ses types dans les
**catégories de rendez-vous** de CaBO (Première consultation, Bilan, Empreinte, Pose, Dépose,
Contrôle, Urgence, Collage direct), par id.

### 3.2 `slot_type`, les plages (« métatypes » d'OA)

Les plages portent le découpage du temps. Ce découpage devient une liste de phases
**ouverte**, pour qu'un cabinet puisse ajouter un rôle sans casser les autres.

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `label` | text* | « E10 », « CS50 », « PAUSE » | metatypes `value`, slot_types `title` |
| `color` | color | | metatypes / slot_types `color` |
| `duration` | minutes | | metatypes `duree` |
| `phases` | list<phase> | Découpage du temps, voir ci-dessous | `as1`, `dr`, `as2` |

Une **`phase`** décrit une portion du temps de la plage :

| Champ | Type | Description |
|---|---|---|
| `role` | enum{practitioner, assistant, other}* | Qui travaille pendant cette phase |
| `offset` | minutes* | Début, depuis le début du rdv |
| `duration` | minutes* | |
| `label` | text | |

Pour OA, on obtient trois phases : `assistant 0→as1`, `practitioner as1→as1+dr`, puis
`assistant` sur `as2`. Les calculs de temps Dr actuels (`dr_offset`, `dr_minutes`) en
découlent sans changement.

### 3.3 `day_template` (journée type) et `calendar_day`

**`day_template`**

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `label` | text* | | jt (clé) |
| `slots` | list<template_slot>* | | jt1 |

**`template_slot`**

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `chair` | ref<chair> | | `fauteuil` |
| `start` | time* | | `startminutes` |
| `duration` | minutes* | | `duration` |
| `slot_type` | ref<slot_type> | | `metatype` |
| `practitioner` | ref<person> | | `praticien_id` |
| `assistant` | ref<person> | | — |

**`calendar_day`**, le calendrier annuel vu par le logiciel

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `date` | date* | | alldaysyear |
| `open` | bool* | Jour ouvert dans le logiciel | alldaysyear (jour présent) |
| `day_template` | ref<day_template> | Journée type du jour | alldaysyear `jt_name` |
| `label` | text | « Férié », « Congés » | ? |
| `practitioners_present` | list<ref<person>> | | — |

Le calendrier annuel de CaBO (fermé, vacances scolaires, pas de Dr, présences) reste
propre à CaBO. Il est comparé à `calendar_day` pour les Divergences.

### 3.4 Étiquettes normalisées (liste initiale, extensible)

| Porté par | Étiquettes |
|---|---|
| `patient_group`, `treatment.phase` | `consultation`, `bilan`, `waiting`, `treatment`, `retention`, `monitoring`, `finished` |
| `installment`, `act_type` | `semester`, `retention`, `monitoring`, `consultation`, `lab`, `other` |
| `task_kind` | `task`, `lab_act` (voir § 5) |

Les règles des modules s'expriment avec ces étiquettes. Exemples : « une empreinte =
étiquette `impression` » ; « relancer les échéances `semester` » (et `retention`,
`monitoring` si la case est cochée).

---

## 4. Rendez-vous

### 4.1 `appointment`, un format unique

Ce format sert au planning du jour, au calendrier, à l'historique et aux statistiques.

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `date` | date* | | daily_calendar `date` |
| `start` | time* | | `startminutes` |
| `duration` | minutes* | | `duration` |
| `patient` | ref<patient> | Vide pour une pause ou un bloc | `patient_id` |
| `patient_display_name` | text (pii) | Utile quand `patient` est incertain | rdvs_all |
| `patient_candidates` | list<ref<patient>> | Les patients possibles quand le logiciel ne sait pas (homonymes) ; `patient` est alors vide | `get_user_rdv_records_checked` « unresolved » |
| `practitioner` | ref<person> | | `praticien_id` |
| `assistant` | ref<person> | Nouveau champ, vide chez OA | — |
| `chair` | ref<chair> | | `fauteuil` |
| `appointment_type` | ref<appointment_type> | | `procedure_type` |
| `slot_type` | ref<slot_type> | | `metatype` / `slot` |
| `phases` | list<phase> | Seulement si différentes de celles de la plage | — |
| `status` | enum{planned, confirmed, arrived, in_chair, done, missed, cancelled, late} | | ? |
| `is_block` | bool | Pause, rdv perso, bloc administratif | déduit (pas de patient) |
| `treatment` | ref<treatment> | | — |
| `url` | url | Ouvre le rdv dans le logiciel | user_rdvs_list `abspath` |
| `created_at` | datetime | | ? |

Chez OA, l'historique (`get_user_rdv_records`) donne les types sans les heures, l'agenda
(`get_daily_events`) les heures sans les types : pour un seul jour (`from` = `to`), le
connecteur complète l'historique avec l'agenda (heure, durée, fauteuil, praticien). Le
planning du jour est construit par CaBO à partir de ces rendez-vous (DUL 0.8.0).

**Filtres standard** d'`appointment` (un connecteur déclare ceux qu'il applique) :

| Filtre | Sens |
|---|---|
| `from`, `to` | Période, dates comprises |
| `patient` | Id d'un patient |
| `practitioner` | Id d'une `person` |
| `appointment_type` | Id d'un type |
| `include_cancelled` | Garder les rendez-vous annulés (exclus par défaut) |

Un connecteur peut avoir des filtres à lui en plus (OA : `scope`, `days`, `checked`).

### 4.3 Rendez-vous au patient incertain

Plus de type à part (DUL 0.5.0) : c'est un `appointment` sans `patient`, avec
`patient_candidates` (et la raison, `homonyms` ou `unknown`, dans `extra.reason` chez OA).
Ces rdv alimentent les Problèmes de CaBO. Le choix d'un Admin repart vers le connecteur par
l'action `appointment.resolve_patient`.

---|---|---|---|
| `key` | text* | | `get_user_rdv_records_checked` |
| `datetime` | datetime* | | idem |
| `slot_type`, `appointment_type` | ref | | idem |
| `candidates` | list<ref<patient>> | | idem |
| `reason` | enum{homonyms, unknown}* | | idem |

Ces rdv alimentent les Problèmes de CaBO. Le choix d'un Admin repart vers le connecteur
par l'action `appointment.resolve_patient`.

---

## 5. Tâches et actes

Depuis DUL 0.7.0, un acte prothésiste est un type à part, `lab_act` (§ 5.3) : ses champs
sont connus de CaBO, plus un dictionnaire libre d'une tâche.

### 5.1 `task_kind`, les genres de tâches (nommés par le connecteur)

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `label` | text* | « Tâche », « Acte prothésiste » : affiché tel quel | — (en dur dans CaBO) |
| `tags` | tags | `task`, `lab_act`, … | — |
| `fields` | list<field_def> | Champs propres à ce genre (voir 5.3), déclarés comme ceux d'un type | — |
| `actions` | list<text> | Actions permises : créer, clore, replanifier, modifier tel champ | — |
| `color` | color | | — |

Une `field_def` contient : `key`, `label`, `type`, `required`, `pii`.

### 5.2 `task`

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `kind` | ref<task_kind>* | | — |
| `patient` | ref<patient> | Vide pour une tâche sans patient | `patient_path` |
| `title` | text | | ? (`add_task` title) |
| `text` | text (pii) | | `note` |
| `category` | ref<task_category> | | `category` |
| `assigned_to` | ref<person> \| ref<staff_group> | Prothésiste pour un acte | `assigned_to` (traduit) |
| `due_date` | date | | `action_date` |
| `done`, `done_at` | bool, datetime | | `done` / `action_is_done` |
| `priority` | enum{low, normal, high} | | `priority` |
| `is_major` | bool | | `is_major` |
| `color` | color | | `color` |
| `appointment` | ref<appointment> | Rdv lié (la pose pour un acte) | `rdv_abspath` |
| `url` | url | | `url` |
| `created_at`, `author` | datetime, ref<person> | | `ctime` |

### 5.3 `lab_act`, les actes prothésistes

Le patient n'y est que par son id (le nom est dans `patient`).

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `patient` | ref<patient> | | tiré de `patient_url` |
| `act_type` | ref<act_type> | | retrouvé par `procedure` |
| `label` | text | Nom de l'acte affiché | `procedure` / `acte_prothesiste` |
| `prosthetist` | ref<person> | | retrouvé par le nom `prosthetist` |
| `appointment`, `appointment_at` | ref<appointment>, datetime | Rdv lié (la pose) | `appointment_date` |
| `impression_at` | datetime | | `impression_date` |
| `send_date`, `receive_date` | date | | `send_date`, `receive_date` / `receipt_date` |
| `lab_duration` | entier (jours) | | `duration` |
| `comment` | text (pii) | | `comments` |
| `done` | bool | | — (la liste d'OA ne donne que les actes ouverts) |
| `url` | url | | `url` |

Filtres : `id`, `patient`, `prosthetist`, `from` / `to` (date d'envoi), `open`.

### 5.4 `task_category`, `task_list`, `act_type`

| Type | Champs | OA aujourd'hui |
|---|---|---|
| `task_category` | `label`*, `color`, `tags` | task_categories |
| `task_list` | `label`*, `owner` ref<person>, `open_count` int | users_with_tasks |
| `act_type` | `label`*, `default_prosthetist` ref<person>, `active` | proth_act_ids |

### 5.5 `patient_note`, les notes du dossier

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `patient` | ref<patient>* | | |
| `date` | date | | `note_date` |
| `text` | text* (pii) | | `note` |
| `note_type` | text | « secrétariat » | `note_type` |
| `author` | ref<person> | | ? |

### 5.6 `billed_act`, les actes facturés (CCAM, NGAP)

Facultatif. Utile pour les statistiques si Logosw les fournit.

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `patient` | ref<patient>* | | |
| `date` | date* | | ? |
| `code`, `label` | text | | ? |
| `amount` | money | | ? |
| `practitioner` | ref<person> | | ? |

---

## 6. Finances

| Type | Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|---|
| **`daily_income`** (recettes journalières) | `date` | date* | | recette_jour |
| | `amount` | money* | Total encaissé du jour | `amount` |
| | `by_method` | list<{method, amount}> | Par mode de paiement | ? |
| | `by_practitioner` | list<{person, amount}> | | ? |
| **`payment`** (règlement détaillé) | `date`, `amount` | date*, money* | | ? |
| | `patient`, `payer` | ref<patient>, ref<patient_contact> | | ? |
| | `method` | text | | ? |
| | `installments` | list<ref<installment>> | Échéances soldées | ? |
| **`installment`** (échéance prévue) | `patient` | ref<patient> | | echeances `patient_id` |
| | `due_date` | date* | | `date` |
| | `amount` | money | Montant initial | ? |
| | `amount_remaining` | money* | Reste dû | `amount_due` |
| | `label` | text | « 1/2 semestre Métal (S1 (1)) » | `procedure` |
| | `number` | text | « 1/2 » | fee_note `number` |
| | `tags` | tags | `semester`, `retention`… | — (« semestre » en dur) |
| | `treatment` | ref<treatment> | | — |
| | `payer` | ref<patient_contact> | | ? |
| | `status` | enum{due, partial, paid, cancelled} | | déduit |
| **`receivable_snapshot`** (impayés) | `date`, `from`, `to` | date | Fenêtre, ex. 3 mois | calculé par CaBO |
| | `total` | money | | |
| **`fee_note`** (note d'honoraires) | `patient`, `installments`, `recipient` | refs | | fee_note form |
| | `date`, `url` | date, url | | ? |
| | `delivery` | enum{hand, mail, post} | | `delivery_types` |
| **`fee_rate`** (tarifs) | `label`, `amount`, `valid_from` | text, money, date | Tarif d'un acte ou d'un semestre | — (en dur dans `prevision_ca_services`) |

**Les impayés** sont les échéances passées dont `amount_remaining` > 0. Ce sont donc des
`installment`, et le total est calculé par CaBO. À confirmer : est-ce bien ce que tu
appelles « indus » ?

---

## 7. Communication

| Type | Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|---|
| **`message`** | `channel` | enum{sms, email, letter, phone}* | | |
| | `direction` | enum{out, in}* | | |
| | `patient`, `contact` | ref | | |
| | `to`, `from` | text (pii) | Numéro ou adresse | |
| | `subject`, `body` | text (pii) | | |
| | `status` | enum{queued, sent, delivered, failed, received} | | `send_sms` (« en attente ») |
| | `sent_at` | datetime | | |
| | `attachments` | list<{name, url, size}> | | |
| | `thread` | text | Fil de messages (mails) | — |
| | `folder` | text | Dossier IMAP | — |
| **`message_template`** | `label`, `channel`, `body` | text | Modèle du logiciel ou du service | ? |

Ces messages viennent des connecteurs `sms` et `mail` (SMTP pour envoyer, IMAP pour lire)
ou du logiciel métier (SMS par OA aujourd'hui). Les SMS de relance envoyés par CaBO
restent tracés dans la base de CaBO (`FeeReminderAction`).

---

## 8. Images et documents

| Type | Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|---|
| **`photo_series`** (modèle de galerie) | `label`*, `labels` | text, list<ref<photo_label>> | Photos à prendre, dans l'ordre | photo_series |
| **`photo_label`** | `label`*, `guide_image` | text, url | Image guide (CABO-20) | PhotosLibelles |
| **`gallery`** (ensemble daté de photos d'un patient : galerie OA, consultation OralData) | `patient`*, `title`, `date`, `url`, `created` (datetime), `photo_count` | | `date` = le jour auquel il appartient (« la galerie du jour ») ; l'id est opaque, le connecteur retrouve ses numéros internes | gallery_create |
| | `series` | ref<photo_series> | | |
| **`photo`** | `gallery`*, `label`, `taken_at`, `file_name`, `url` | | | (envoi : `photo.file`) |
| **`media_file`** (fichier brut d'un appareil) | `source`* | ref<device> | Appareil ou dossier d'origine | — (`camera_services`, dans CaBO) |
| | `name`*, `path` | text | | |
| | `taken_at` | datetime | | |
| | `size` | int | | |
| | `media_kind` | enum{image, video, raw} | | |
| | `has_thumbnail`, `copied` | bool | | |
| | `patient` | text | Patient, si la source le connaît (id du connecteur métier) | — |
| | `url` | url | Lien pour retrouver le fichier | — |
| **`radiograph`** | `patient`*, `date`*, `url`, `viewer_url` | | | — |
| | `rx_kind` | enum{panoramic, cephalometric, intraoral, cbct, other} | | — |
| **`scan_3d`** | `patient`*, `date`*, `url`, `scan_kind` | | Empreinte optique (OralData ?) | — |
| **`document`** | `patient`, `date`, `title`*, `url` | | | ? |
| | `doc_kind` | enum{letter, consent, quote, prescription, report, other} | | ? |

---

## 9. Équipements (connecteur local)

| Type | Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|---|
| **`device`** | `label`* | text | | — |
| | `device_kind` | enum{camera, sterilizer, xray, scanner, sensor, printer, other}* | | — |
| | `status` | enum{online, offline, error}* | « carte hors ligne » | — (`camera_services`) |
| | `last_seen` | datetime | | — |
| | `config_summary` | text | ex. « 192.168.240.50 » | — |
| **`sterilization_cycle`** | `device`* | ref<device> | | — |
| | `number` | text | | — |
| | `start`, `end` | datetime | | — |
| | `program` | text | | — |
| | `result` | enum{ok, failed, aborted} | | — |
| | `max_temperature`, `max_pressure` | decimal | | — |
| | `operator` | ref<person> | | — |
| | `report_url` | url | | — |
| **`measurement`** (capteurs) | `device`* | ref<device> | | — |
| | `at`* | datetime | | — |
| | `metric`* | text | ex. température du frigo | — |
| | `value`* | decimal | | — |
| | `unit` | text | | — |

---

## 10. Statistiques

Les connecteurs fournissent les données brutes et les statistiques natives du logiciel.
Les indicateurs sont calculés par les modules génériques de CaBO, à partir des types
ci-dessus. Ils sont donc les mêmes pour tous les cabinets.

### 10.1 `patient_stage_count`, les patients par étape du traitement

Remplace `native_stat` (DUL 0.6.0). Un nombre de patients, un mois, une étape.

| Champ | Type | Description | OA aujourd'hui |
|---|---|---|---|
| `month` | date* | Premier jour du mois | stat_periodes (colonne) |
| `stage` | enum{treatment, retention, monitoring}* | Étape | ligne |
| `step` | entier ≥ 1 | Semestre de traitement (vide : au-delà), phase de contention (1, 2) | « Semestre n », « Contention n » |
| `count` | entier ≥ 0* | Nombre de patients | cellule |

Seul OrthoAdvance le fournit aujourd'hui ; CaBO pourra le calculer plus tard à partir de
l'historique des rendez-vous.

### 10.2 Indicateurs de CaBO et types dont ils ont besoin

| Indicateur (page actuelle) | Types nécessaires |
|---|---|
| Recettes jour / mois / année / comparaisons | `daily_income` |
| Impayés sur 3 mois + courbe | `installment` (`amount_remaining`) |
| Prévision CA | `installment`, `patient_stage_count`, `patient.stats_group`, `fee_rate` |
| Durées de traitement, conversion bilan → traitement, entonnoir | `appointment` (historique) + étiquettes des types, `patient` |
| CS / bilans à venir | `appointment` (futur) + étiquettes |
| Stocks hebdomadaires de patients par groupe | `patient.stats_group` + `patient_group.tags` |
| Capacité (temps Dr) | `appointment.phases` / `slot_type.phases`, `day_template` + heures des praticiens (config CaBO) |
| Planning (journées types vs réel) | `day_template`, `calendar_day`, `appointment` |
| Divergences du calendrier | `calendar_day` vs calendrier CaBO |
| Débuts de traitement | `appointment` + catégories de rendez-vous, `lab_act` |
| Relances | `installment` (étiquettes), `patient_contact`, actions SMS / note / tâche / note d'honoraires |

Les instantanés hebdomadaires de stocks et d'impayés restent stockés par CaBO. On ne peut
pas les recalculer après coup.

---

## 11. Données qui restent propres à CaBO

Ces données ne viennent d'aucun connecteur ; elles sont gardées à la migration.

| Groupe | Contenu |
|---|---|
| Personnel CaBO | `StaffMember` (connexion, PIN, avatar, Admin), relié à `person` |
| Calendrier annuel | Jours fermés, vacances, pas de Dr, présences, commentaires de semaine |
| Communication interne | Annonces, messages privés, chat du cabinet |
| Modules | Commentaires du planning du jour, état des relances et historique des envois, Groupes d'actes, réglages Actes Dr, tâches auto déjà créées, couleurs, praticiens (heures), MnemosCab, Problèmes |
| Réglages | Tuiles, droits, choix des étiquettes (§ 3.4), configuration des modules |
| Liens entre sources | `Patient` CaBO ↔ `PatientLink(connecteur, id)` |
| Historiques non recalculables | Stocks hebdomadaires, impayés journaliers |

---

## 12. Écritures (actions)

Règles communes à toutes les actions :
- **Une écriture n'est réussie que si la source le confirme.**
- **Le résultat dit si l'écriture est partie** : `done`, `not_sent` (rien n'est parti, on
  peut renvoyer) ou `unknown` (ne jamais renvoyer sans vérifier). C'est la règle d'orthoaget
  v1.0.1, généralisée.
- **Contrôle d'état optionnel** : quand l'action porte un `snapshot`, elle est refusée si
  l'enregistrement a changé depuis sa lecture.

| Action | Paramètres | Connecteur aujourd'hui | Autres sources possibles |
|---|---|---|---|
| `message.send_sms` | patient, contact ou numéro, texte, titre | OA `send_sms` | fournisseur SMS |
| `message.send_email` | destinataires, objet, texte, pièces jointes | — | SMTP |
| `patient_note.add` | patient, texte, date, type | OA `add_note` | — |
| `task.create` | genre, patient, titre, texte, date, catégorie, assigné | OA `add_task` | OralData ? |
| `task.complete` | tâche, réponse | OA `mark_task_done`, `mark_list_task_done` | |
| `task.reschedule` | tâche, nouvelle date | OA `reschedule_task`, `reschedule_list_task` | |
| `lab_act.create` | patient, type d'acte, prothésiste, dates d'envoi et de retour, rdv, commentaire | OA `create_proth_act` | |
| `lab_act.update` | acte, patient, date de retour | OA `update_proth_act_receipt` | |
| `lab_act.complete` | acte, commentaire ajouté ; `RecordChanged` si l'acte a changé | OA `fetch_act` + `confirm_act_done` | |
| `photo.file` | patient, image, nom, jour ; option : libellé (id et nom), titre, galerie ; rend un `PhotoFiled` | OA (galerie donnée, sinon celle du jour, créée et titrée si besoin ; libellé posé) | OralData (acte donné, sinon consultation du jour, sinon racine du dossier ; libellé dans le nom du fichier) |
| `gallery.apply_series` | galerie, modèle | OA | |
| `fee_note.generate` | patient, échéances, destinataire, modèle, remise (dont envoi par mail) | OA `generate_fee_note` | — |
| `appointment.resolve_patient` | clé, patient | OA `set_rdv_patient` | |
| `media_file.read` | fichier, miniature ou fichier entier | — (`camera_services`) | connecteur local |
| `media_file.delete` / `device.clear` | fichier / appareil | — (`camera_services`) | connecteur local |
| `media_file.copy_to` | fichier, dossier de copie | — (`camera_services`) | connecteur local |
| `document.print` | imprimante, fichier ou contenu, nombre de copies | — | CaBOme (imprimante locale ou réseau) |
| `app.launch` | application, paramètres (ex. ouvrir un patient dans le logiciel radio) | — | CaBOme |

`sort_html_table_items` (tri des listes OA) est un outil d'administration d'OA, pas une
action de CaBO.

---

## 13. Manifeste et configuration des connecteurs

C'est par le manifeste que CaBO connaît les capacités sans ambiguïté. Chaque connecteur
répond à `manifest()` :

| Champ | Type | Description |
|---|---|---|
| `connector_id` | text* | Stable, ex. `orthoadvance`, `local`, `sms-ovh` |
| `label` | text* | Nom affiché |
| `category` | enum{business_software, local, messaging, mail, other}* | |
| `version` | text* | Version du connecteur |
| `dul_version` | text* | Version de DUL qu'il respecte |
| `machine` | text | Nom du PC où il tourne (un CaBOme par PC, plus tard) |
| `provides` | dict type → {`fields`, `filters`, `freshness`, `match_keys`} | Types fournis, champs remplis (principe 3), fraîcheur : `live` (lu à la demande) ou `nightly` (copié la nuit), et clés de rapprochement (voir ci-dessous) |
| `actions` | list<{name, params, idempotent}> | Écritures permises (§ 12) |
| `task_kinds` | list<task_kind> | Genres de tâches nommés par le connecteur |
| `config_schema` | list<config_field> | Réglages à afficher dans CaBO |
| `deep_links` | bool par type | Le connecteur sait-il donner des `url` |
| `health` | {status, message} | Connecté, identifiants refusés, appareil hors ligne… |

**Clés de rapprochement (`match_keys`)**, DUL 0.3 : comment CaBO reconnaît qu'un
enregistrement de ce connecteur et un d'un autre désignent la même chose, pour les
fusionner. Liste essayée dans l'ordre ; chaque élément est un groupe de champs qui
doivent tous être remplis et égaux ; un champ peut viser une clé d'un dictionnaire.
Exemple pour `patient` chez OralData : `[["external_ids.logos"], ["last_name",
"first_name", "birth_date"]]`. Vide : jamais fusionné.

**Ce que sait faire un connecteur** est dit par les actions qu'il liste, jamais par un
drapeau : seul un connecteur qui sait envoyer une photo liste `photo.file`.

`config_field` : `key`, `label` (en français), `type` (text, url, host, folder, secret,
int, bool, choice, multi_choice), `required`, `default`, `help`, `choices` (statiques, ou
lus auprès du connecteur).

Déroulé de la configuration :
1. CaBO affiche le formulaire décrit par `config_schema`.
2. CaBO envoie les valeurs par `configure(values)`.
3. Le connecteur les vérifie avec `test()`, qui répond ok ou un message d'erreur en
   français.
4. Le connecteur garde ses réglages lui-même ; les secrets vont dans le trousseau Windows.

**CaBO ne garde aucun réglage local de connecteur.**

Exemple pour le connecteur local, avec l'appareil photo d'aujourd'hui :

```
connector_id: local
provides:   device, media_file
actions:    media_file.read, media_file.delete, media_file.copy_to, device.clear
config_schema:
  - photo_source  (choice: "Carte Wi-Fi (adresse)" | "Dossier local ou réseau")
  - photo_address (host, si carte ; défaut 192.168.240.50)
  - photo_folder  (folder, si dossier)
  - copy_folder   (folder ; défaut N:\Photos)
```

---

## 14. Décisions et points ouverts

Décisions du 2026-11-29 :
- « Indus » = échéances passées non réglées (`installment.amount_remaining` > 0).
- Les connecteurs de logiciel métier (OrthoAParse, plus tard LogosParse si accessible à
  distance) tournent avec CaBO, là où CaBO tourne (local aujourd'hui, peut-être distant
  demain).
- Le connecteur local est un programme séparé, au cabinet, en parallèle d'OrthoAParse : il
  ne parle qu'au PC et au réseau local (appareil photo, dossiers, stérilisateur, radio…),
  jamais à OrthoAParse. Nom : **CaBOme** (« Cab'Home »).
- CaBOme est conçu grand : des briques pour lire (appareils, dossiers, stérilisateur,
  radio…) et pour agir en local (imprimer, lancer une application…).
- Pour l'instant, un seul CaBOme, sur la machine du cabinet qui fait tourner CaBO (serveur
  ou simple PC). Plus tard, un CaBOme par PC qui en a besoin (lancer une application sur ce
  PC), chacun se présentant avec le nom de son PC.
- Modèle déporté futur : CaBO sur un serveur européen certifié HDS, connexions chiffrées
  (TLS), sans Tailscale. Rien dans la conception ne doit donc dépendre de Tailscale (ex.
  reconnaître un PC). Dans ce modèle, c'est CaBOme qui ouvre la connexion vers CaBO
  (le serveur ne peut pas joindre le cabinet).
- LogosParse tournera aussi au cabinet (base Logosw locale).
- Les champs marqués `?` seront vérifiés sur test-app par l'utilisateur (extraits expurgés).

Points ouverts :
1. Copies de nuit ou lecture à la demande, type par type (aujourd'hui : rdv et stats la
   nuit ; planning du jour, échéances des relances, débuts de traitement à la demande).
2. Logosw / OralData : quels types chacun fournit, lequel fait foi pour patients et rdv.
