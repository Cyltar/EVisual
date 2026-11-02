CREATE OR REPLACE VIEW izev.monthly AS
SELECT date_trunc('month', request_date)::date AS month_start,
       province, make, model, length(make)::text || ':' || make || model AS vehicle_key,
       powertrain, count(*) AS request_count
FROM izev.fact_request
GROUP BY 1,2,3,4,5,6;
