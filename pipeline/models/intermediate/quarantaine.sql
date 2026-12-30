SELECT *
FROM {{ ref('int_courses') }}
WHERE motif_exclusion IS NOT NULL