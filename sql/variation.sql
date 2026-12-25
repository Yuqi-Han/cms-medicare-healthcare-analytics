WITH ranked AS (
 SELECT year,area,paid_pc,standard_pc,
 RANK() OVER (PARTITION BY year ORDER BY paid_pc DESC) AS actual_rank,
 RANK() OVER (PARTITION BY year ORDER BY standard_pc DESC) AS standard_rank
 FROM bi WHERE area <> 'US'
)
SELECT year,area,actual_rank,standard_rank FROM ranked ORDER BY year,area
