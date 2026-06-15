"""
收支统计页面
功能：月度汇总卡片 + 饼图（支出分类占比）+ 柱状图（收支分类对比）
"""

import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from datetime import date
from database import get_monthly_stats, get_monthly_summary, init_db

st.set_page_config(page_title="收支统计 - 记账助手", page_icon="📊")

init_db()

st.title("📊 收支统计")

# ======== 月份选择 ========
today = date.today()

col1, col2 = st.columns([1, 4])
with col1:
    year = st.selectbox("年份", range(today.year, today.year - 5, -1),
                        index=0, key="stat_year")
with col1:
    month = st.selectbox("月份", range(1, 13),
                         index=today.month - 1, key="stat_month")

# ======== 查询统计数据 ========
stats = get_monthly_stats(year, month)
summary = get_monthly_summary(year, month)

total_income = summary["total_income"]
total_expense = summary["total_expense"]
balance = summary["balance"]

# ======== 汇总卡片 ========
st.subheader(f"📅 {year}年{month}月 收支概览")

col_a, col_b, col_c = st.columns(3)
col_a.metric("💰 总收入", f"¥{total_income:,.2f}")
col_b.metric("💸 总支出", f"¥{total_expense:,.2f}")
col_c.metric(
    "📊 结余", f"¥{balance:,.2f}",
    delta=f"¥{balance:,.2f}" if balance != 0 else None,
)

# ======== 无数据提示 ========
if not stats:
    st.info(f"{year}年{month}月暂无记录，去添加一笔吧 ➕")
    st.stop()

# ======== 图表区 ========
st.divider()

# 转为 DataFrame
df = pd.DataFrame([dict(s) for s in stats])

# 分离收支
df_income = df[df["type"] == "income"].copy()
df_expense = df[df["type"] == "expense"].copy()

# 两列布局：饼图
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("🍩 支出分类占比")
    if df_expense.empty:
        st.info("本月无支出记录")
    else:
        fig_pie = px.pie(
            df_expense,
            values="total_amount",
            names="category_name",
            hole=0.4,
        )
        fig_pie.update_traces(textinfo="percent+label")
        fig_pie.update_layout(height=400)
        st.plotly_chart(fig_pie, use_container_width=True)

with col_right:
    st.subheader("🍩 收入来源占比")
    if df_income.empty:
        st.info("本月无收入记录")
    else:
        fig_pie_income = px.pie(
            df_income,
            values="total_amount",
            names="category_name",
            hole=0.4,
        )
        fig_pie_income.update_traces(textinfo="percent+label")
        fig_pie_income.update_layout(height=400)
        st.plotly_chart(fig_pie_income, use_container_width=True)

# 柱状图：收支分类对比
st.subheader("📊 收支分类对比")
fig_bar = go.Figure()

if not df_expense.empty:
    fig_bar.add_trace(go.Bar(
        name="支出",
        x=df_expense["category_name"],
        y=df_expense["total_amount"],
        marker_color="#EF553B",
        text=[f"¥{v:,.0f}" for v in df_expense["total_amount"]],
        textposition="outside",
    ))

if not df_income.empty:
    fig_bar.add_trace(go.Bar(
        name="收入",
        x=df_income["category_name"],
        y=df_income["total_amount"],
        marker_color="#00CC96",
        text=[f"¥{v:,.0f}" for v in df_income["total_amount"]],
        textposition="outside",
    ))

fig_bar.update_layout(
    height=400,
    yaxis_title="金额 (元)",
    bargap=0.3,
    legend=dict(orientation="h", yanchor="bottom", y=1.02),
)
st.plotly_chart(fig_bar, use_container_width=True)

# ======== 明细表 ========
st.divider()
st.subheader("📋 分类明细")
detail_df = df[["category_name", "type", "total_amount"]].copy()
detail_df["type"] = detail_df["type"].map({"income": "收入", "expense": "支出"})
detail_df["total_amount"] = detail_df["total_amount"].apply(lambda x: f"¥{x:,.2f}")
detail_df.columns = ["分类", "类型", "合计金额"]

st.dataframe(detail_df, use_container_width=True, hide_index=True)
