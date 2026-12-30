-- Un prix marqué valide est entre 0 et 1000 $ et n'est pas annulé
SELECT id_course, prix_hors_pourboire
FROM {{ ref('fct_courses') }}
WHERE prix_valide
  AND (prix_hors_pourboire <= 0 OR prix_hors_pourboire > 1000 OR est_annulee)
