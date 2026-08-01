# E-Commerce Data Engineering Pipeline (Microsoft Fabric & Medallion Architecture)

This repository contains a complete Data Engineering portfolio project using **Microsoft Fabric**. The goal of this project is to build an end-to-end ETL pipeline that processes raw e-commerce data and turns it into a ready-to-use Power BI dashboard.

The pipeline is built on the **Medallion Architecture** (Bronze, Silver, Gold) to ensure data quality and reliability.

## Tech Stack
* **Platform:** Microsoft Fabric (OneLake, Lakehouse)
* **Processing:** PySpark (Notebooks)
* **Storage:** Delta Lake
* **Visualization:** Power BI (Direct Lake)

## Architecture

The data flows from manual CSV uploads all the way to a semantic model connected to Power BI. 

![Project Architecture](screenshots/1.architecture.png)

---

## Step-by-Step Implementation

### 1. Ingestion (Bronze Layer)
The raw data consists of three CSV files: `orders_raw.csv`, `products.csv`, and `dark_stores.csv`. I loaded these files directly into the Fabric Lakehouse and saved them as Delta tables exactly as they are.

![Read Data](screenshots/2.read_data.png)

Before cleaning, I ran a quick data profiling to see what needed to be fixed. I found duplicate orders, missing delivery timestamps, and messy text formats.

![Data Profiling](screenshots/3.check_data.png)

### 2. Transformation (Silver Layer)
Using PySpark, I cleaned the raw data to create a single, trustworthy source of truth. The cleaning process includes:
* Removing duplicate orders.
* Dropping cancelled orders (rows without delivery times).
* Standardizing the `payment_method` text format.
* Calculating `delivery_minutes` and creating an `is_late` flag.
* Joining the orders table with the products and stores tables for full context.

![Clean Data](screenshots/4.clean_data.png)

### 3. Business Aggregation (Gold Layer)
The clean Silver data was then aggregated into smaller tables to answer specific business questions. These tables are optimized for reporting.

**Q1: Which store earns the most?**  
Calculated total revenue and orders per store.

![Store Revenue](screenshots/5.gold_a.png)

**Q2: How fast are we delivering?**  
Tracked average delivery minutes and late order percentages.

![Delivery Performance](screenshots/6.gold_b.png)

**Q3: What sells the most during evening peak hours?**  
Filtered orders between 6 PM - 10 PM to find top-selling products.

![Top Products](screenshots/7.gold_c.png)

---

## Final Output

To verify the data, I queried the Gold tables using the SQL endpoint in Microsoft Fabric. Everything was structured correctly and ready for consumption.

![SQL Query Result](screenshots/8.data_result.png)

Finally, I connected the Gold tables to a **Power BI** semantic model using Direct Lake mode. Here is the final dashboard showing store performance and delivery efficiency:

![Power BI Dashboard](screenshots/9.data_vis.png)

---
**Author:** Rifky Ramdhani  
Data Engineer