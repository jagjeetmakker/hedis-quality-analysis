-- HEDIS Quality Measure Analysis
-- Data comes from the 2025 CMS Medicare Advantage Star Ratings
--
-- We are using a table called hedis_long
-- Each row in this table = one plan + one HEDIS measure
--
-- Columns in the table:
--   contract_id   = unique ID for the plan (like H1234)
--   contract_name = full name of the plan
--   parent_org    = the company that owns the plan
--   org_type      = type of organization
--   measure_code  = short code for the measure (like C01, C02...)
--   measure_name  = full name of the measure
--   raw_value     = the original text value from the CMS file
--   score         = the number version (0 to 100), NULL if no data
-- ============================================================


-- QUERY 1: Basic counts
-- Just checking how many plans and measures we have in the data
SELECT
    COUNT(DISTINCT contract_id)   AS total_plans,
    COUNT(DISTINCT measure_code)  AS total_hedis_measures
FROM hedis_long;


-- QUERY 2: How is each HEDIS measure doing nationally?
-- We average the score for each measure across all plans that reported it
-- Sorted so the worst performing measures show up first
SELECT
    measure_code,
    measure_name,
    ROUND(AVG(score), 1)  AS avg_score,        -- average score across all plans
    COUNT(score)          AS plans_reporting    -- how many plans had data for this
FROM hedis_long
WHERE score IS NOT NULL   -- skip rows where the plan didn't report anything
GROUP BY measure_code, measure_name
ORDER BY avg_score ASC;   -- lowest scores first (worst measures at the top)


-- QUERY 3: How is each plan doing overall?
-- We average all the measure scores together for each plan
-- Only including plans that reported at least 5 measures (otherwise the average isn't reliable)
SELECT
    contract_id,
    contract_name,
    parent_org,
    ROUND(AVG(score), 1)  AS avg_hedis_score,   -- plan's overall average
    COUNT(score)          AS measures_reported   -- how many measures they had data for
FROM hedis_long
WHERE score IS NOT NULL
GROUP BY contract_id, contract_name, parent_org
HAVING COUNT(score) >= 5      -- must have at least 5 measures to be included
ORDER BY avg_hedis_score ASC; -- worst plans show up first


-- QUERY 4: Flag the bad plans (bottom 25%)
-- First we calculate each plan's average score (in the CTE called plan_scores)
-- Then we compare each plan to the 25th percentile cutoff
-- Plans at or below the cutoff get flagged as "Underperforming"

WITH plan_scores AS (
    -- step 1: get each plan's average score
    SELECT
        contract_id,
        contract_name,
        ROUND(AVG(score), 1)  AS avg_hedis_score,
        COUNT(score)          AS measures_reported
    FROM hedis_long
    WHERE score IS NOT NULL
    GROUP BY contract_id, contract_name
    HAVING COUNT(score) >= 5
)
-- step 2: compare each plan to the 25th percentile
SELECT
    contract_id,
    contract_name,
    avg_hedis_score,
    measures_reported,
    CASE
        WHEN avg_hedis_score <= (
            -- this calculates the 25th percentile cutoff score across all plans
            SELECT PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY avg_hedis_score)
            FROM plan_scores
        )
        THEN 'Underperforming'
        ELSE 'OK'
    END AS performance_flag
FROM plan_scores
ORDER BY avg_hedis_score ASC; -- worst plans at the top


-- QUERY 5: Which parent companies have the most struggling plans?
-- Some big companies own many plans - this checks if one company is responsible
-- for a lot of the bad scores
-- We use 63 as a rough cutoff for "struggling" (you can adjust this)

WITH plan_scores AS (
    -- step 1: get average score per plan (same as before)
    SELECT
        contract_id,
        parent_org,
        AVG(score) AS avg_hedis_score
    FROM hedis_long
    WHERE score IS NOT NULL
    GROUP BY contract_id, parent_org
    HAVING COUNT(score) >= 5
)
-- step 2: roll up to the parent company level
SELECT
    parent_org,
    COUNT(*)                        AS total_plans,          -- how many plans this company has
    ROUND(AVG(avg_hedis_score), 1)  AS parent_avg_score,     -- company-wide average
    SUM(
        CASE WHEN avg_hedis_score < 63 THEN 1 ELSE 0 END
    )                               AS plans_below_63        -- how many of their plans score under 63
FROM plan_scores
GROUP BY parent_org
HAVING COUNT(*) >= 3       -- only show companies that have at least 3 plans
ORDER BY parent_avg_score ASC; -- worst companies at the top
