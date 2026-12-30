-- fct_courses + quarantaine = int_courses = fichiers bruts
WITH comptes AS (
    SELECT
        (SELECT count(*) FROM {{ ref('stg_yellow') }})
      + (SELECT count(*) FROM {{ ref('stg_hvfhv') }})   AS brut,
        (SELECT count(*) FROM {{ ref('int_courses') }}) AS fusion,
        (SELECT count(*) FROM {{ ref('fct_courses') }})
      + (SELECT count(*) FROM {{ ref('quarantaine') }}) AS final
)
SELECT * FROM comptes
WHERE brut <> fusion OR fusion <> final
