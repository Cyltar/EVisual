-- Expect zero differences between purchase records and monthly report groups.
WITH raw AS (
    SELECT date_trunc('month', request_date)::date AS month_start,
           province, make, model, powertrain, count(*) AS purchases
    FROM izev.fact_request GROUP BY 1,2,3,4,5
)
SELECT * FROM raw FULL JOIN izev.monthly
USING (month_start, province, make, model, powertrain)
WHERE purchases IS DISTINCT FROM request_count;

SELECT extract(year FROM month_start) AS year, count(DISTINCT month_start) AS months,
       sum(request_count) AS purchases
FROM izev.monthly GROUP BY 1 ORDER BY 1;
