"""Store operations dashboard. Runs in Snowflake, or locally on the DuckDB test database."""
import os
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

BLUE = "#257de0"
GREY = "#808080"

st.set_page_config(page_title="Quick-commerce operations", layout="wide")


@st.cache_data(ttl=600)
def load(table):
    try:
        from snowflake.snowpark.context import get_active_session
        frame = get_active_session().table(f"QUICK_COMMERCE.ANALYTICS_MARTS.{table.upper()}").to_pandas()
    except ImportError:
        import duckdb
        path = os.environ.get("LOCAL_DUCKDB", Path(__file__).parents[1] / "local.duckdb")
        with duckdb.connect(str(path), read_only=True) as con:
            frame = con.sql(f"select * from analytics_marts.{table}").df()
    frame.columns = [c.lower() for c in frame.columns]
    frame["order_date"] = pd.to_datetime(frame["order_date"])
    numbers = [c for c in frame.columns if c.endswith(("orders", "seconds", "sold", "sales")) or c == "revenue"]
    frame[numbers] = frame[numbers].astype("float64")
    return frame


def rupiah(value):
    for size, unit in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(value) >= size:
            return f"Rp {value / size:,.1f}{unit}"
    return f"Rp {value:,.0f}"


def bars(frame, name, value, title, number_format, tooltip):
    """Horizontal bars, largest first, with the value at the tip."""
    base = alt.Chart(frame).encode(
        y=alt.Y(f"{name}:N", sort="-x", title=None, axis=alt.Axis(labelLimit=220, ticks=False, domain=False)),
        x=alt.X(f"{value}:Q", title=None, axis=None, scale=alt.Scale(domain=[0, max(frame[value].max() * 1.15, 1)])),
        tooltip=tooltip)
    marks = base.mark_bar(color=BLUE, size=16, cornerRadiusEnd=4)
    labels = base.mark_text(align="left", dx=5, color=GREY).encode(text=alt.Text(f"{value}:Q", format=number_format))
    st.subheader(title)
    st.altair_chart((marks + labels).properties(height=alt.Step(28)), use_container_width=True)


stores = load("mart_store_daily")
products = load("mart_peak_products_daily")

st.title("Quick-commerce operations")
st.caption("Synthetic data. Revenue counts delivered orders after discount, without delivery fee.")

first, last = stores["order_date"].min().date(), stores["order_date"].max().date()
left, right = st.columns(2)
period = left.date_input("Order date", (first, last), min_value=first, max_value=last)
cities = right.multiselect("City", sorted(stores["city"].unique()), placeholder="All cities")
if len(period) != 2:
    st.info("Choose an end date.")
    st.stop()


def selected(frame):
    keep = frame["order_date"].between(pd.Timestamp(period[0]), pd.Timestamp(period[1]))
    return frame[keep & frame["city"].isin(cities)] if cities else frame[keep]


stores, products = selected(stores), selected(products)
delivered = stores["delivered_orders"].sum()
if not delivered:
    st.info("No delivered orders for this selection.")
    st.stop()

tiles = st.columns(4)
tiles[0].metric("Revenue", rupiah(stores["revenue"].sum()))
tiles[1].metric("Delivered orders", f"{delivered:,.0f}")
tiles[2].metric("Late deliveries", f"{100 * stores['late_orders'].sum() / delivered:.1f}%")
tiles[3].metric("Average delivery time", f"{stores['delivery_seconds'].sum() / delivered / 60:.1f} min")

daily = stores.groupby("order_date", as_index=False)[["revenue", "delivered_orders"]].sum()
daily["revenue_m"] = daily["revenue"] / 1e6
st.subheader("Daily revenue (Rp million)")
hover = alt.selection_point(fields=["order_date"], nearest=True, on="mouseover", empty=False)
line = alt.Chart(daily).encode(
    x=alt.X("order_date:T", title=None, axis=alt.Axis(format="%d %b", grid=False, tickCount=8, labelOverlap=True)),
    y=alt.Y("revenue_m:Q", title=None, axis=alt.Axis(format=",.0f", tickCount=5, domain=False, ticks=False)))
points = line.mark_circle(size=80, color=BLUE).encode(
    opacity=alt.condition(hover, alt.value(1), alt.value(0)),
    tooltip=[alt.Tooltip("order_date:T", title="Date", format="%a %d %b %Y"),
             alt.Tooltip("revenue_m:Q", title="Revenue (Rp million)", format=",.1f"),
             alt.Tooltip("delivered_orders:Q", title="Delivered orders", format=",.0f")]).add_params(hover)
peak = daily.nlargest(1, "revenue_m").assign(label=lambda d: d["order_date"].dt.strftime("Peak: %d %b"))
peak_label = alt.Chart(peak).mark_text(dy=-10, color=GREY).encode(x="order_date:T", y="revenue_m:Q", text="label")
st.altair_chart((line.mark_line(color=BLUE, strokeWidth=2) + points + peak_label).properties(height=280),
                use_container_width=True)

by_store = stores.groupby("store_name", as_index=False)[["delivered_orders", "late_orders", "delivery_seconds"]].sum()
by_store = by_store[by_store["delivered_orders"] > 0]
by_store["late_pct"] = 100 * by_store["late_orders"] / by_store["delivered_orders"]
by_store["avg_minutes"] = by_store["delivery_seconds"] / by_store["delivered_orders"] / 60
by_product = products.groupby(["product_name", "category"], as_index=False)[["units_sold", "gross_sales"]].sum()

left, right = st.columns(2)
with left:
    bars(by_store, "store_name", "late_pct", "Late deliveries by store (%)", ".1f", [
        alt.Tooltip("store_name:N", title="Store"), alt.Tooltip("late_pct:Q", title="Late (%)", format=".1f"),
        alt.Tooltip("avg_minutes:Q", title="Average minutes", format=".1f"),
        alt.Tooltip("delivered_orders:Q", title="Delivered orders", format=",.0f")])
with right:
    if by_product.empty:
        st.info("No evening orders for this selection.")
    else:
        bars(by_product.nlargest(12, "units_sold"), "product_name", "units_sold",
             "Top products, 18:00 to 22:00 (units)", ",.0f", [
                 alt.Tooltip("product_name:N", title="Product"), alt.Tooltip("category:N", title="Category"),
                 alt.Tooltip("units_sold:Q", title="Units", format=",.0f")])

with st.expander("Show the numbers"):
    st.dataframe(by_store.sort_values("late_pct", ascending=False).round(1), hide_index=True)
    st.dataframe(by_product.sort_values("units_sold", ascending=False), hide_index=True)
    st.dataframe(daily[["order_date", "revenue", "delivered_orders"]], hide_index=True)
