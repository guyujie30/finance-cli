"""
账单列表页面
功能：时间/类型/分类筛选 + 分页展示 + 修改/删除
"""

import streamlit as st
import pandas as pd
from datetime import date
from database import (
    get_categories, get_records, get_record_by_id,
    update_record, delete_record, init_db,
)

st.set_page_config(page_title="账单列表 - 记账助手", page_icon="📋")

init_db()

st.title("📋 账单列表")

# ======== 筛选区 ========
st.subheader("🔍 筛选条件")

categories = get_categories()

col1, col2, col3, col4 = st.columns(4)

with col1:
    start_date = st.date_input("开始日期", value=None, key="start_date")
with col2:
    end_date = st.date_input("结束日期", value=None, key="end_date")

with col3:
    type_filter = st.selectbox(
        "类型", ["全部", "支出", "收入"],
        key="type_filter"
    )
with col4:
    cat_map = {row["name"]: row["id"] for row in categories}
    cat_map_inv = {v: k for k, v in cat_map.items()}
    cat_filter_name = st.selectbox("分类", ["全部"] + list(cat_map.keys()), key="cat_filter")

# 转换为查询参数
db_type = None
if type_filter == "支出":
    db_type = "expense"
elif type_filter == "收入":
    db_type = "income"

db_cat = cat_map.get(cat_filter_name) if cat_filter_name != "全部" else None

db_start = str(start_date) if start_date else None
db_end = str(end_date) if end_date else None

# ======== 分页参数 ========
PAGE_SIZE = 20
if "list_page" not in st.session_state:
    st.session_state["list_page"] = 1

page = st.session_state["list_page"]

# ======== 查询数据 ========
records, total = get_records(
    start_date=db_start, end_date=db_end,
    rec_type=db_type, category_id=db_cat,
    page=page, page_size=PAGE_SIZE,
)
total_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)

# ======== 汇总信息 ========
income_sum = sum(r["amount"] for r in records if r["type"] == "income")
expense_sum = sum(r["amount"] for r in records if r["type"] == "expense")

col_i, col_e, col_b = st.columns(3)
col_i.metric("💰 收入合计", f"¥{income_sum:.2f}")
col_e.metric("💸 支出合计", f"¥{expense_sum:.2f}")
col_b.metric("📊 小计", f"¥{income_sum - expense_sum:.2f}")

st.caption(f"共 {total} 条记录，第 {page}/{total_pages} 页")

# ======== 分页控件 ========
col_prev, col_page, col_next = st.columns([1, 3, 1])
with col_prev:
    if st.button("⬅️ 上一页", disabled=(page <= 1)):
        st.session_state["list_page"] -= 1
        st.rerun()
with col_next:
    if st.button("➡️ 下一页", disabled=(page >= total_pages)):
        st.session_state["list_page"] += 1
        st.rerun()

# ======== 账单表格 ========
st.divider()

if not records:
    st.info("暂无记录，去添加一笔吧 ➕")
else:
    for r in records:
        rec_id = r["id"]
        type_label = "🟢 收入" if r["type"] == "income" else "🔴 支出"
        amount_color = "green" if r["type"] == "income" else "red"

        # 每条记录一行
        with st.container():
            c1, c2, c3, c4, c5, c6 = st.columns([1, 1, 1.5, 2, 2, 1])

            c1.write(r["date"])
            c2.markdown(f":{amount_color}[¥{r['amount']:.2f}]")
            c3.write(type_label)
            c4.write(r["category_name"] or "—")
            c5.write(r["note"] if r["note"] else "—")

            # ---- 操作按钮 ----
            with c6:
                col_del, col_edit = st.columns(2)
                with col_edit:
                    edit_key = f"edit_{rec_id}"
                    if st.button("✏️", key=edit_key, help="修改"):
                        st.session_state["editing_id"] = rec_id
                        st.rerun()
                with col_del:
                    del_key = f"del_{rec_id}"
                    if st.button("🗑️", key=del_key, help="删除"):
                        st.session_state["delete_confirm"] = rec_id
                        st.rerun()

        # ---- 删除确认 ----
        if st.session_state.get("delete_confirm") == rec_id:
            st.warning(f"确定要删除 {r['date']} 的这条记录吗？")
            cf1, cf2 = st.columns(2)
            with cf1:
                if st.button("✅ 确认删除", key=f"confirm_del_{rec_id}"):
                    delete_record(rec_id)
                    st.session_state.pop("delete_confirm")
                    st.success("已删除")
                    st.rerun()
            with cf2:
                if st.button("❌ 取消", key=f"cancel_del_{rec_id}"):
                    st.session_state.pop("delete_confirm")
                    st.rerun()

        # ---- 行内编辑 ----
        if st.session_state.get("editing_id") == rec_id:
            rec_data = get_record_by_id(rec_id)
            if rec_data:
                with st.expander(f"✏️ 修改记录 #{rec_id}", expanded=True):
                    edit_type = st.radio(
                        "类型", ["支出", "收入"],
                        index=0 if rec_data["type"] == "expense" else 1,
                        key=f"edit_type_{rec_id}",
                        horizontal=True,
                    )
                    edit_amount = st.number_input(
                        "金额", min_value=0.01, value=float(rec_data["amount"]),
                        format="%.2f", key=f"edit_amount_{rec_id}",
                    )

                    edit_cat_type = "income" if edit_type == "收入" else "expense"
                    edit_cats = get_categories(edit_cat_type)
                    edit_cat_map = {row["name"]: row["id"] for row in edit_cats}
                    current_cat = rec_data["category_id"]
                    # 找到当前分类名
                    current_cat_name = None
                    for name, cid in edit_cat_map.items():
                        if cid == current_cat:
                            current_cat_name = name
                            break
                    if not current_cat_name and edit_cat_map:
                        current_cat_name = list(edit_cat_map.keys())[0]

                    edit_category = st.selectbox(
                        "分类", list(edit_cat_map.keys()),
                        index=list(edit_cat_map.keys()).index(current_cat_name) if current_cat_name in edit_cat_map else 0,
                        key=f"edit_cat_{rec_id}",
                    )

                    from datetime import date as dt_date
                    parts = rec_data["date"].split("-")
                    default_date = dt_date(int(parts[0]), int(parts[1]), int(parts[2]))
                    edit_date = st.date_input(
                        "日期", value=default_date, key=f"edit_date_{rec_id}",
                    )
                    edit_note = st.text_input(
                        "备注", value=rec_data["note"] or "",
                        key=f"edit_note_{rec_id}",
                    )

                    ec1, ec2 = st.columns(2)
                    with ec1:
                        if st.button("✅ 保存修改", key=f"save_{rec_id}", use_container_width=True):
                            db_type = "expense" if edit_type == "支出" else "income"
                            update_record(
                                rec_id,
                                type=db_type,
                                amount=edit_amount,
                                category_id=edit_cat_map[edit_category],
                                note=edit_note,
                                date=str(edit_date),
                            )
                            st.session_state.pop("editing_id")
                            st.success("已更新")
                            st.rerun()
                    with ec2:
                        if st.button("❌ 取消", key=f"cancel_edit_{rec_id}", use_container_width=True):
                            st.session_state.pop("editing_id")
                            st.rerun()

            st.divider()
