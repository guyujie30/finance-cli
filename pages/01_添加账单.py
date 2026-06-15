"""
添加账单页面
功能：新增收支记录 + 自定义分类
"""

import streamlit as st
from datetime import date
from database import get_categories, add_category, add_record, init_db

st.set_page_config(page_title="添加账单 - 记账助手", page_icon="➕")

init_db()

st.title("➕ 添加账单")

# ---- 加载分类 ----
income_cats = get_categories("income")
expense_cats = get_categories("expense")

# ---- 类型选择（放在表单外，确保切换时下拉框立即刷新） ----
rec_type = st.radio("类型", ["支出", "收入"], horizontal=True)

# 根据类型构建分类选项
if rec_type == "收入":
    cat_options = {row["name"]: row["id"] for row in income_cats}
else:
    cat_options = {row["name"]: row["id"] for row in expense_cats}

# ======== 账目录入表单 ========
with st.form("add_form", clear_on_submit=True):
    st.subheader("📝 录入新账单")

    col1, col2 = st.columns(2)

    with col1:
        amount = st.number_input("金额 (元)", min_value=0.01, value=0.01, format="%.2f")

    with col2:
        rec_date = st.date_input("日期", value=date.today())

    col3, col4 = st.columns([3, 1])
    with col3:
        category = st.selectbox("分类", list(cat_options.keys()))

    note = st.text_input("备注 (选填)", placeholder="如：午饭、地铁充值...")

    submitted = st.form_submit_button("✅ 提交记录", use_container_width=True)

    if submitted:
        cat_id = cat_options[category]
        db_type = "expense" if rec_type == "支出" else "income"
        add_record(db_type, amount, cat_id, note, str(rec_date))
        st.success(f"✅ 已记录：{rec_type} ¥{amount:.2f} — {category}")
        st.rerun()

# ======== 自定义分类 ========
st.divider()
st.subheader("🏷️ 新增自定义分类")

col_a, col_b, col_c = st.columns([3, 2, 1])
with col_a:
    new_cat_name = st.text_input("分类名称", key="new_cat_name", placeholder="如：宠物、理财")
with col_b:
    new_cat_type = st.selectbox("收支类型", ["支出", "收入"], key="new_cat_type")

with col_c:
    st.write("")
    add_cat_btn = st.button("➕ 添加分类", use_container_width=True)

if add_cat_btn:
    if not new_cat_name.strip():
        st.warning("请输入分类名称")
    else:
        db_type = "expense" if new_cat_type == "支出" else "income"
        ok, msg = add_category(new_cat_name.strip(), db_type)
        if ok:
            st.success(msg)
            st.rerun()
        else:
            st.error(msg)
