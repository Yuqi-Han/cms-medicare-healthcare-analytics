SELECT state, COUNT(*) AS facilities, SUM(discharges) AS discharges,
       SUM(medicare) AS medicare, COUNT(stars) AS rated
FROM hospitals
GROUP BY state ORDER BY state
