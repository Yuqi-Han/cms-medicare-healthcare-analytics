-- One residence-year-age per row. Never sum All with the age strata.
CREATE VIEW dim_area AS SELECT DISTINCT area FROM panel;
CREATE VIEW dim_year AS SELECT DISTINCT year FROM panel;
CREATE VIEW dim_service AS SELECT DISTINCT service FROM services;
CREATE VIEW dim_age AS SELECT DISTINCT age FROM panel;
CREATE VIEW dim_facility AS SELECT ccn,state,hospital FROM hospitals;
CREATE VIEW fact_ipps AS SELECT ccn,2024 AS year,medicare,discharges FROM hospitals;
CREATE VIEW fact_rating AS SELECT ccn,'2026-11-12' AS directory_release,stars,link FROM hospitals;
CREATE VIEW fact_residence AS SELECT * FROM panel;
CREATE VIEW fact_service AS SELECT * FROM services;
CREATE VIEW portfolio AS
WITH series AS (
 SELECT p.area,p.year,p.standard_pc,p.original,p.er_1k,p.readmit_pct,
 u.standard_pc national_pc,round(p.standard_pc-u.standard_pc,2) gap,
 dense_rank() over(partition by p.year order by p.standard_pc desc) dense_position,
 lag(p.standard_pc) over(partition by p.area order by p.year) prior_pc,
 avg(p.standard_pc) over(partition by p.area order by p.year rows between 2 preceding and current row) trailing_mean
 FROM panel p JOIN panel u ON p.year=u.year AND u.area='US' AND u.age=p.age
 WHERE p.age='All' AND p.area<>'US'
)
SELECT *,round(100*(standard_pc/prior_pc-1),3) growth_pct FROM series;
CREATE VIEW coverage_audit AS
 SELECT f.state,count(*) facilities,count(r.stars) rated,
 sum(case when r.stars is not null then p.discharges else 0 end) rated_volume,
 sum(p.discharges) volume,sum(p.medicare) paid
 FROM fact_ipps p JOIN dim_facility f USING(ccn) LEFT JOIN fact_rating r USING(ccn)
 GROUP BY f.state;
CREATE VIEW incomplete AS SELECT ccn FROM fact_ipps EXCEPT SELECT ccn FROM fact_rating WHERE stars IS NOT NULL;
CREATE VIEW mix AS
 SELECT p.year,p.area,sum(p.standard_pc*u.original)/sum(u.original) adjusted
 FROM panel p JOIN panel u ON u.area='US' AND p.year=u.year AND p.age=u.age
 WHERE p.age<>'All' AND p.area<>'US' GROUP BY p.year,p.area;
CREATE VIEW financial_bridge AS
 SELECT c.year,c.area,c.standard_total-b.standard_total delta,
 (c.original-b.original)*b.standard_pc volume,c.original*(c.standard_pc-b.standard_pc) intensity
 FROM bi c JOIN bi b ON b.year+1=c.year AND b.area=c.area;
