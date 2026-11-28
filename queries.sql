-- Online Retail analysis: core SQL queries (SQLite)
-- Tables:
--   sales(InvoiceNo, StockCode, Description, Quantity, InvoiceDate, UnitPrice,
--         CustomerID, Country, Revenue, Month, Weekday, Hour)
--   rfm(CustomerID, last, freq, monetary, recency, R, F, M, Segment)

-- 1. Monthly revenue and order volume
SELECT Month,
       ROUND(SUM(Revenue), 2)    AS Revenue,
       COUNT(DISTINCT InvoiceNo) AS Orders
FROM sales
GROUP BY Month
ORDER BY Month;

-- 2. Top 10 products by revenue (excluding postage and manual adjustments)
SELECT Description,
       ROUND(SUM(Revenue), 2) AS Revenue,
       SUM(Quantity)          AS Units
FROM sales
WHERE StockCode NOT IN ('POST', 'DOT', 'M', 'BANK CHARGES', 'PADS',
                        'AMAZONFEE', 'C2', 'CRUK')
GROUP BY Description
ORDER BY Revenue DESC
LIMIT 10;

-- 3. Export markets deep dive: revenue, customers, average order value
SELECT Country,
       ROUND(SUM(Revenue), 2)                        AS Revenue,
       COUNT(DISTINCT CustomerID)                    AS Customers,
       ROUND(SUM(Revenue) * 1.0 / COUNT(DISTINCT InvoiceNo), 2) AS AOV
FROM sales
WHERE Country != 'United Kingdom'
  AND CustomerID IS NOT NULL
GROUP BY Country
ORDER BY Revenue DESC
LIMIT 10;

-- 4. Orders and revenue by day of week
SELECT Weekday,
       COUNT(DISTINCT InvoiceNo) AS Orders,
       ROUND(SUM(Revenue), 2)    AS Revenue
FROM sales
GROUP BY Weekday;

-- 5. Revenue by hour of day
SELECT Hour,
       COUNT(DISTINCT InvoiceNo) AS Orders,
       ROUND(SUM(Revenue), 2)    AS Revenue
FROM sales
GROUP BY Hour
ORDER BY Hour;

-- 6. Repeat-customer rate
SELECT COUNT(*) AS repeat_buyers
FROM (
  SELECT CustomerID
  FROM sales
  WHERE CustomerID IS NOT NULL
  GROUP BY CustomerID
  HAVING COUNT(DISTINCT InvoiceNo) > 1
);

-- 7. RFM segment summary (segments assigned in analysis.py)
SELECT Segment,
       COUNT(*)               AS Customers,
       ROUND(SUM(monetary),0) AS Revenue,
       ROUND(100.0 * SUM(monetary) / (SELECT SUM(monetary) FROM rfm), 1) AS RevenueShare
FROM rfm
GROUP BY Segment
ORDER BY Revenue DESC;

-- 8. Average order value
SELECT ROUND(SUM(Revenue) * 1.0 / COUNT(DISTINCT InvoiceNo), 2) AS AOV
FROM sales;

-- 9. Cancellation rate (run on the RAW table before cleaning)
-- SELECT ROUND(100.0 * COUNT(DISTINCT CASE WHEN InvoiceNo LIKE 'C%' THEN InvoiceNo END)
--              / COUNT(DISTINCT InvoiceNo), 1) AS cancellation_pct
-- FROM raw_sales;
