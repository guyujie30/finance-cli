"""
记账助手 — 轻量化本地 Web 记账工具
技术栈: Python3 + Streamlit + SQLite3
"""

import streamlit as st
from database import init_db

# ---- 页面配置 ----
st.set_page_config(
    page_title="记账助手",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---- 初始化数据库 ----
init_db()

# ---- 侧边栏 ----
st.sidebar.title("💰 记账助手")
st.sidebar.markdown("轻量化本地记账，数据安全可控")

# Streamlit 会自动扫描 pages/ 目录生成导航
# 这里放一个简洁的欢迎页

# ---- 欢迎页 ----
st.title("💰 记账助手")
st.markdown("### 欢迎使用记账助手")

col1, col2, col3 = st.columns(3)

with col1:
    st.info("#### ➕ 添加账单", icon="📝")
    st.write("录入收支记录，选择分类、填写金额和备注")

with col2:
    st.info("#### 📋 账单列表", icon="📋")
    st.write("按时间/分类筛选账单，支持修改和删除")

with col3:
    st.info("#### 📊 收支统计", icon="📊")
    st.write("饼图、柱状图展示月度收支，一目了然")

st.markdown("---")
st.caption("👉 点击左侧导航栏切换到不同功能页面")
st.caption("💾 所有数据存储在本地 `finance.db` 文件中")
