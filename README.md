# Online Retail Sales Analysis

Personal data-analysis project on a public dataset. Built with SQL (SQLite), Python (pandas, matplotlib) and Excel.

## Dataset

[Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail) from the UCI Machine Learning Repository: real transactions from a UK-based online gift retailer, 1 Dec 2010 - 9 Dec 2011. The original workbook is included in this repo as `Online Retail.xlsx` (23 MB, unchanged from the UCI download).

- 541,909 raw rows, 524,878 after cleaning
- Cleaning: removed cancellations (invoices starting with "C"), non-positive quantities/prices, duplicates, and rows without a product description
- Postage and manual adjustment lines (`POST`, `DOT`, `M`, `BANK CHARGES`, etc.) excluded from product rankings but kept in overall revenue
- December 2011 is a partial month (data ends 9 Dec), which explains the drop at the end of the trend chart

## Headline numbers

- **Total revenue:** GBP 10.64M over 12 months, 19,960 orders, 3,922 distinct products
- **Average order value:** GBP 533 (279 items per order on average - a wholesale-leaning business)
- **Customer base:** 4,338 identified customers; 65.6% bought more than once
- **Cancellation rate:** 14.8% of all invoices (3,836 of 25,900), GBP 897k in cancelled value

## Findings

### 1. Seasonality
Revenue runs at ~GBP 700k/month from January to August, then climbs steeply to a November peak of GBP 1.50M - 2.2x the Jan-Aug average - consistent with holiday-season gift buying. December 2011 shows GBP 638k but only covers 9 days.

### 2. Customer concentration (RFM segmentation)
Customers scored on recency, frequency and monetary value (quintiles), then segmented:

| Segment | Customers | Revenue | Share |
|---|---|---|---|
| Champions | 957 | GBP 5.79M | 65.2% |
| Loyal customers | 778 | GBP 1.33M | 14.9% |
| Big spenders | 375 | GBP 0.97M | 10.9% |
| Hibernating | 987 | GBP 0.30M | 3.3% |
| Regular | 676 | GBP 0.28M | 3.2% |
| At risk | 277 | GBP 0.13M | 1.5% |
| New / recent | 288 | GBP 0.09M | 1.0% |

The top 10% of customers alone account for 61.4% of revenue. The single largest account spent GBP 280k across 73 orders.

### 3. Product pairing (market basket)
The strongest co-purchase patterns are product families bought in matching sets: Jumbo Bag Pink Polkadot + Jumbo Bag Red Retrospot appear together in 715 orders; Alarm Clock Bakelike Green + Red in 572; Paper Chain Kit 50's Christmas + Vintage Christmas in 456. Cross-sell candidates are obvious and measurable.

### 4. When the shop trades
- **Day of week:** Thursday is the peak (4,246 orders). There are **no Saturday orders at all** in the data - the retailer appears not to trade Saturdays - and Sunday is the weakest day (2,204 orders, GBP 807k).
- **Hour of day:** business hours dominate; revenue peaks 10:00-12:00 (GBP 1.44M and 1.44M) with a second wind at 15:00 (GBP 1.35M). Almost nothing happens before 08:00 or after 18:00.

### 5. Geography
The UK is 84.6% of revenue (GBP 9.0M, 3,920 customers, AOV GBP 500). Outside the UK:
- **Netherlands** (GBP 285k) and **EIRE** (GBP 265k) lead, but from only 9 and 3 customers respectively - wholesale accounts with AOVs of GBP 3,037 and GBP 1,020
- **Germany** (GBP 229k, 94 customers) and **France** (GBP 209k, 87 customers) are broad retail customer bases at ~GBP 500 AOV
- **Australia** (GBP 138k) is again a handful of wholesale buyers (9 customers, AOV GBP 2,429)

## Business recommendations

1. **Protect the Champions.** 957 customers (22% of the base) generate 65.2% of revenue. A churned Champion costs far more than a campaign to keep one: priority support, early access to seasonal stock, and account management for the top wholesale buyers.
2. **Win back the At-risk and Hibernating before the season.** 1,264 lapsed customers (At risk + Hibernating) already know the shop. A reactivation offer timed for the August-October ramp costs little against the November peak, when revenue runs at 2.2x the spring average.
3. **Bundle the natural pairs.** The top co-purchased items are matching sets sold separately (Jumbo bags, Bakelike clocks, wicker hearts). Selling them as bundles or "frequently bought together" prompts should raise attach rate on the 429-715 shared orders each pair already gets.

## Charts

| | |
|---|---|
| Monthly revenue trend | `chart_monthly_revenue.png` |
| Top 10 products by revenue | `chart_top_products.png` |
| Top 10 export markets ex-UK (with AOV) | `chart_top_countries.png` |
| RFM segments by revenue | `chart_rfm_segments.png` |
| Customer frequency vs spend | `chart_rfm.png` |
| Orders by weekday / revenue by hour | `chart_weekday_hour.png` |
| Most frequent product pairs | `chart_product_pairs.png` |

## Files

- `analysis.py` - full pipeline: cleaning, SQLite load, all analyses, charts, Excel export
- `queries.sql` - the core SQL queries on their own
- `online_retail.db` - cleaned data as a SQLite database (`sales` and `rfm` tables)
- `online_retail_analysis.xlsx` - summary workbook (10 sheets: monthly revenue, top products, countries, UK summary, weekday, hour, RFM segments, customer RFM, product pairs, cancellations)
- `chart_*.png` - the charts above

## How to run

```bash
pip install pandas matplotlib openpyxl
python3 analysis.py   # expects the dataset at "Online Retail.xlsx"
```

*Dataset citation: D. Chen, S.L. Sain, K. Guo, "Data mining for the online retail industry", 2012, via the UCI Machine Learning Repository.*
