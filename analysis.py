"""Online Retail sales analysis - personal portfolio project.
Dataset: UCI ML Repository, "Online Retail" (ID 352), real UK online retailer
transactions, 1 Dec 2010 - 9 Dec 2011.
Pipeline: pandas for cleaning, SQLite for SQL analysis, matplotlib for charts,
openpyxl for the Excel workbook.

Covers: revenue trend, top products, export markets, customer RFM segmentation,
product pairing (market basket), day-of-week / hour patterns, country deep dive,
and the cancellation rate.
"""
import os
import sqlite3
from collections import Counter
from itertools import combinations

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

OUT = os.path.dirname(os.path.abspath(__file__))
os.makedirs(OUT, exist_ok=True)

NAVY, TEAL, LIGHT = "#0a2540", "#12a5c8", "#7ed6f7"
plt.rcParams.update({"figure.facecolor": "white", "axes.spines.top": False,
                     "axes.spines.right": False, "font.size": 11})

# ---------------------------------------------------------------- load + clean
raw = pd.read_excel("Online Retail.xlsx")
raw["InvoiceNo"] = raw["InvoiceNo"].astype(str)
print("raw rows:", len(raw))

# cancellations, measured BEFORE cleaning
canc = raw[raw["InvoiceNo"].str.startswith("C")]
n_canc_invoices = canc["InvoiceNo"].nunique()
n_all_invoices = raw["InvoiceNo"].nunique()
canc_value = (canc["Quantity"] * canc["UnitPrice"]).abs().sum()
canc_rate = n_canc_invoices / n_all_invoices

df = raw.dropna(subset=["Description"]).copy()
df = df[~df["InvoiceNo"].str.startswith("C")]          # drop cancellations
df = df[(df["Quantity"] > 0) & (df["UnitPrice"] > 0)]  # keep real sales
df = df.drop_duplicates()
df["Revenue"] = df["Quantity"] * df["UnitPrice"]
df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
df["Month"] = df["InvoiceDate"].dt.to_period("M").astype(str)
df["Weekday"] = df["InvoiceDate"].dt.day_name()
df["Hour"] = df["InvoiceDate"].dt.hour
print("clean rows:", len(df), "| revenue total: GBP", round(df["Revenue"].sum(), 2))

SERVICE_CODES = ("'POST','DOT','M','BANK CHARGES','PADS','AMAZONFEE','C2','CRUK'")

# ---------------------------------------------------------------- SQL analysis
con = sqlite3.connect(os.path.join(OUT, "online_retail.db"))
df.to_sql("sales", con, if_exists="replace", index=False)

monthly = pd.read_sql("""
  SELECT Month, ROUND(SUM(Revenue),2) AS Revenue, COUNT(DISTINCT InvoiceNo) AS Orders
  FROM sales GROUP BY Month ORDER BY Month
""", con)

top_products = pd.read_sql(f"""
  SELECT Description, ROUND(SUM(Revenue),2) AS Revenue, SUM(Quantity) AS Units
  FROM sales WHERE StockCode NOT IN ({SERVICE_CODES})
  GROUP BY Description ORDER BY Revenue DESC LIMIT 10
""", con)

countries = pd.read_sql("""
  SELECT Country, ROUND(SUM(Revenue),2) AS Revenue, COUNT(DISTINCT CustomerID) AS Customers,
         ROUND(SUM(Revenue)*1.0/COUNT(DISTINCT InvoiceNo),2) AS AOV
  FROM sales WHERE Country != 'United Kingdom' AND CustomerID IS NOT NULL
  GROUP BY Country ORDER BY Revenue DESC LIMIT 10
""", con)

uk = pd.read_sql("""
  SELECT ROUND(SUM(Revenue),2) AS Revenue, COUNT(DISTINCT CustomerID) AS Customers,
         ROUND(SUM(Revenue)*1.0/COUNT(DISTINCT InvoiceNo),2) AS AOV
  FROM sales WHERE Country = 'United Kingdom'
""", con)

weekday = pd.read_sql("""
  SELECT Weekday, COUNT(DISTINCT InvoiceNo) AS Orders, ROUND(SUM(Revenue),2) AS Revenue
  FROM sales GROUP BY Weekday
""", con)
weekday["Weekday"] = pd.Categorical(
    weekday["Weekday"],
    ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
    ordered=True)
weekday = weekday.sort_values("Weekday")

hourly = pd.read_sql("""
  SELECT Hour, COUNT(DISTINCT InvoiceNo) AS Orders, ROUND(SUM(Revenue),2) AS Revenue
  FROM sales GROUP BY Hour ORDER BY Hour
""", con)

# ---------------------------------------------------------------- RFM segments
ref_date = df["InvoiceDate"].max() + pd.Timedelta(days=1)
cust = df.dropna(subset=["CustomerID"]).groupby("CustomerID").agg(
    last=("InvoiceDate", "max"),
    freq=("InvoiceNo", "nunique"),
    monetary=("Revenue", "sum")).reset_index()
cust["recency"] = (ref_date - cust["last"]).dt.days

# quintile scores 1-5 (5 = best)
cust["R"] = pd.qcut(cust["recency"], 5, labels=[5, 4, 3, 2, 1]).astype(int)
cust["F"] = pd.qcut(cust["freq"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
cust["M"] = pd.qcut(cust["monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)


def segment(row):
    r, f, m = row["R"], row["F"], row["M"]
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if f >= 4:
        return "Loyal customers"
    if m >= 4:
        return "Big spenders"
    if r >= 4 and f <= 2:
        return "New / recent"
    if r <= 2 and f >= 3:
        return "At risk"
    if r <= 2 and f <= 2:
        return "Hibernating"
    return "Regular"


cust["Segment"] = cust.apply(segment, axis=1)
cust.to_sql("rfm", con, if_exists="replace", index=False)

seg = (cust.groupby("Segment")
           .agg(Customers=("CustomerID", "count"), Revenue=("monetary", "sum"))
           .reset_index())
seg["RevenueShare"] = (100 * seg["Revenue"] / seg["Revenue"].sum()).round(1)
seg["Revenue"] = seg["Revenue"].round(0)
seg = seg.sort_values("Revenue", ascending=False)
print(seg.to_string(index=False))

# ------------------------------------------------------- product pairs (basket)
svc = {"POST", "DOT", "M", "BANK CHARGES", "PADS", "AMAZONFEE", "C2", "CRUK"}
top60 = set(top_products["Description"].head(60)) | set(
    df[~df["StockCode"].isin(svc)]
      .groupby("Description")["Revenue"].sum().nlargest(60).index)
baskets = (df[df["Description"].isin(top60)]
           .groupby("InvoiceNo")["Description"].unique())
pairs = Counter()
for items in baskets:
    if 2 <= len(items) <= 15:
        for a, b in combinations(sorted(set(items)), 2):
            pairs[(a, b)] += 1
top_pairs = pd.DataFrame(
    [(a, b, n) for (a, b), n in pairs.most_common(10)],
    columns=["ProductA", "ProductB", "SharedOrders"])
print(top_pairs.to_string(index=False))

con.close()

# ---------------------------------------------------------------- charts
def kfmt(v, p):
    return f"{v/1000:,.0f}k"


fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(monthly["Month"], monthly["Revenue"], marker="o", color=TEAL, lw=2.5)
ax.fill_between(monthly["Month"], monthly["Revenue"], alpha=0.15, color=TEAL)
ax.set_title("Monthly revenue, Dec 2010 - Dec 2011", fontsize=14, color=NAVY, weight="bold")
ax.set_ylabel("Revenue (GBP)")
ax.yaxis.set_major_formatter(mtick.FuncFormatter(kfmt))
ax.annotate("Dec 2011: partial month\n(data ends 9 Dec)", xy=(12, 637790),
            xytext=(9.5, 400000), fontsize=9, color="#666",
            arrowprops=dict(arrowstyle="->", color="#999"))
plt.xticks(rotation=45, ha="right")
plt.tight_layout(); plt.savefig(f"{OUT}/chart_monthly_revenue.png", dpi=150); plt.close()

fig, ax = plt.subplots(figsize=(10, 5.5))
tp = top_products.iloc[::-1]
ax.barh(tp["Description"].str.title().str[:38], tp["Revenue"], color=TEAL)
ax.set_title("Top 10 products by revenue (excl. postage & adjustments)",
             fontsize=13, color=NAVY, weight="bold")
ax.set_xlabel("Revenue (GBP)")
ax.xaxis.set_major_formatter(mtick.FuncFormatter(kfmt))
plt.tight_layout(); plt.savefig(f"{OUT}/chart_top_products.png", dpi=150); plt.close()

fig, ax = plt.subplots(figsize=(10, 5))
c5 = countries.head(10)
ax.bar(c5["Country"], c5["Revenue"], color=NAVY)
ax.set_title("Top 10 export markets (ex-UK) by revenue", fontsize=14, color=NAVY, weight="bold")
ax.set_ylabel("Revenue (GBP)")
ax.yaxis.set_major_formatter(mtick.FuncFormatter(kfmt))
for i, (_, row) in enumerate(c5.iterrows()):
    ax.text(i, row["Revenue"] + 4000, f"AOV\n{row['AOV']:,.0f}", ha="center", fontsize=8, color="#444")
plt.xticks(rotation=45, ha="right")
plt.tight_layout(); plt.savefig(f"{OUT}/chart_top_countries.png", dpi=150); plt.close()

fig, ax = plt.subplots(figsize=(10, 5.5))
s = seg.iloc[::-1]
bars = ax.barh(s["Segment"], s["Revenue"], color=TEAL)
ax.set_title("Customer segments by revenue (RFM)", fontsize=14, color=NAVY, weight="bold")
ax.set_xlabel("Revenue (GBP)")
ax.xaxis.set_major_formatter(mtick.FuncFormatter(kfmt))
for bar, (_, row) in zip(bars, s.iterrows()):
    ax.text(bar.get_width() + 15000, bar.get_y() + bar.get_height() / 2,
            f"{row['Customers']:,} customers - {row['RevenueShare']}%",
            va="center", fontsize=9, color="#333")
ax.set_xlim(0, seg["Revenue"].max() * 1.45)
plt.tight_layout(); plt.savefig(f"{OUT}/chart_rfm_segments.png", dpi=150); plt.close()

fig, ax = plt.subplots(figsize=(10, 5.5))
samp = cust[cust["monetary"] < cust["monetary"].quantile(0.99)]
sc = ax.scatter(samp["freq"], samp["monetary"], c=samp["recency"],
                cmap="viridis_r", alpha=0.5, s=18)
ax.set_title("Customer frequency vs spend (colour = days since last purchase)",
             fontsize=13, color=NAVY, weight="bold")
ax.set_xlabel("Number of orders (frequency)")
ax.set_ylabel("Total spend, GBP (monetary)")
plt.colorbar(sc, label="Recency (days)")
plt.tight_layout(); plt.savefig(f"{OUT}/chart_rfm.png", dpi=150); plt.close()

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 4.8))
ax1.bar(weekday["Weekday"].astype(str), weekday["Orders"], color=TEAL)
ax1.set_title("Orders by day of week", fontsize=13, color=NAVY, weight="bold")
ax1.set_ylabel("Orders")
ax1.tick_params(axis="x", rotation=45)
for lbl in ax1.get_xticklabels():
    lbl.set_ha("right")
ax2.bar(hourly["Hour"].astype(str), hourly["Revenue"], color=NAVY)
ax2.set_title("Revenue by hour of day", fontsize=13, color=NAVY, weight="bold")
ax2.set_ylabel("Revenue (GBP)")
ax2.yaxis.set_major_formatter(mtick.FuncFormatter(kfmt))
ax2.tick_params(axis="x", rotation=45)
plt.tight_layout(); plt.savefig(f"{OUT}/chart_weekday_hour.png", dpi=150); plt.close()

fig, ax = plt.subplots(figsize=(10, 5.5))
tp2 = top_pairs.iloc[::-1].copy()
tp2["label"] = (tp2["ProductA"].str.title().str[:24] + "  +  "
                + tp2["ProductB"].str.title().str[:24])
ax.barh(tp2["label"], tp2["SharedOrders"], color=LIGHT, edgecolor=TEAL)
ax.set_title("Most frequent product pairs (shared orders)", fontsize=13, color=NAVY, weight="bold")
ax.set_xlabel("Orders containing both products")
plt.tight_layout(); plt.savefig(f"{OUT}/chart_product_pairs.png", dpi=150); plt.close()

# ---------------------------------------------------------------- Excel export
with pd.ExcelWriter(f"{OUT}/online_retail_analysis.xlsx", engine="openpyxl") as xw:
    monthly.to_excel(xw, sheet_name="Monthly Revenue", index=False)
    top_products.to_excel(xw, sheet_name="Top Products", index=False)
    countries.to_excel(xw, sheet_name="Countries ex-UK", index=False)
    uk.to_excel(xw, sheet_name="UK Summary", index=False)
    weekday.to_excel(xw, sheet_name="By Weekday", index=False)
    hourly.to_excel(xw, sheet_name="By Hour", index=False)
    seg.to_excel(xw, sheet_name="RFM Segments", index=False)
    cust[["CustomerID", "recency", "freq", "monetary", "R", "F", "M", "Segment"]].round(2).to_excel(
        xw, sheet_name="Customer RFM", index=False)
    top_pairs.to_excel(xw, sheet_name="Product Pairs", index=False)
    pd.DataFrame({
        "metric": ["cancellation_invoices", "all_invoices", "cancellation_rate",
                   "cancelled_value_gbp"],
        "value": [n_canc_invoices, n_all_invoices, round(canc_rate, 4),
                  round(canc_value, 2)],
    }).to_excel(xw, sheet_name="Cancellations", index=False)

# ---------------------------------------------------------------- console recap
print("\n--- recap ---")
print(f"cancellation rate: {canc_rate:.2%} ({n_canc_invoices} of {n_all_invoices} invoices, "
      f"GBP {canc_value:,.0f} cancelled value)")
print("done")
