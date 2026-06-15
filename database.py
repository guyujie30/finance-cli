"""
数据库模块 — SQLite3 操作封装
负责建表、预设分类、账单的增删改查、统计查询
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "finance.db")

# ---------- 预设分类 ----------
PRESET_CATEGORIES = [
    # 支出分类
    ("餐饮", "expense", 1),
    ("交通", "expense", 1),
    ("住房", "expense", 1),
    ("娱乐", "expense", 1),
    # 收入分类
    ("工资", "income", 1),
    ("副业", "income", 1),
]


def get_conn():
    """获取数据库连接（启用 WAL 模式，支持并发读）"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """初始化数据库：建表 + 插入预设分类（幂等，可重复调用）"""
    conn = get_conn()
    cur = conn.cursor()

    # 分类表：UNIQUE(name, type) — 收支可有同名分类
    cur.execute("""
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
            is_preset INTEGER DEFAULT 0,
            UNIQUE(name, type)
        )
    """)

    # 账单记录表
    cur.execute("""
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
            amount REAL NOT NULL CHECK(amount > 0),
            category_id INTEGER NOT NULL,
            note TEXT DEFAULT '',
            date TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now', 'localtime')),
            FOREIGN KEY (category_id) REFERENCES categories(id)
        )
    """)

    # 插入预设分类（IGNORE 保证幂等）
    cur.executemany(
        "INSERT OR IGNORE INTO categories (name, type, is_preset) VALUES (?, ?, ?)",
        PRESET_CATEGORIES,
    )

    conn.commit()
    conn.close()


# ==================== 分类相关 ====================


def get_categories(cat_type=None):
    """
    获取分类列表
    cat_type: 'income' | 'expense' | None(全部)
    返回: [sqlite3.Row, ...]
    """
    conn = get_conn()
    if cat_type:
        rows = conn.execute(
            "SELECT * FROM categories WHERE type=? ORDER BY is_preset DESC, id", (cat_type,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM categories ORDER BY type, is_preset DESC, id"
        ).fetchall()
    conn.close()
    return rows


def add_category(name, cat_type):
    """
    新增自定义分类
    返回: (success: bool, message: str)
    """
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO categories (name, type, is_preset) VALUES (?, ?, 0)",
            (name, cat_type),
        )
        conn.commit()
        conn.close()
        return True, f"分类「{name}」添加成功"
    except sqlite3.IntegrityError:
        conn.close()
        type_label = "收入" if cat_type == "income" else "支出"
        return False, f"「{name}」在{type_label}分类下已存在"


def delete_category(cat_id):
    """
    删除自定义分类（预设分类不可删，有关联记录时不可删）
    返回: (success: bool, message: str)
    """
    conn = get_conn()

    cat = conn.execute("SELECT * FROM categories WHERE id=?", (cat_id,)).fetchone()
    if not cat:
        conn.close()
        return False, "分类不存在"
    if cat["is_preset"]:
        conn.close()
        return False, "预设分类不可删除"

    ref_count = conn.execute(
        "SELECT COUNT(*) AS cnt FROM records WHERE category_id=?", (cat_id,)
    ).fetchone()["cnt"]
    if ref_count > 0:
        conn.close()
        return False, f"该分类下有 {ref_count} 条记录，不可删除"

    conn.execute("DELETE FROM categories WHERE id=?", (cat_id,))
    conn.commit()
    conn.close()
    return True, f"分类「{cat['name']}」已删除"


# ==================== 账单记录 CRUD ====================


def add_record(rec_type, amount, category_id, note, date):
    """新增一条账单记录"""
    conn = get_conn()
    conn.execute(
        "INSERT INTO records (type, amount, category_id, note, date) VALUES (?, ?, ?, ?, ?)",
        (rec_type, amount, category_id, note, date),
    )
    conn.commit()
    conn.close()


def get_records(start_date=None, end_date=None, rec_type=None,
                category_id=None, page=1, page_size=20):
    """
    分页查询账单记录
    返回: (records: list, total_count: int)
    """
    conn = get_conn()
    conditions = []
    params = []

    if start_date:
        conditions.append("r.date >= ?")
        params.append(start_date)
    if end_date:
        conditions.append("r.date <= ?")
        params.append(end_date)
    if rec_type:
        conditions.append("r.type = ?")
        params.append(rec_type)
    if category_id:
        conditions.append("r.category_id = ?")
        params.append(category_id)

    where = " AND ".join(conditions) if conditions else "1=1"

    total = conn.execute(
        f"SELECT COUNT(*) AS cnt FROM records r WHERE {where}", params
    ).fetchone()["cnt"]

    offset = (page - 1) * page_size
    rows = conn.execute(
        f"""
        SELECT r.*, c.name AS category_name
        FROM records r
        LEFT JOIN categories c ON r.category_id = c.id
        WHERE {where}
        ORDER BY r.date DESC, r.created_at DESC
        LIMIT ? OFFSET ?
        """,
        params + [page_size, offset],
    ).fetchall()

    conn.close()
    return rows, total


def update_record(rec_id, **kwargs):
    """
    更新账单记录（仅更新传入的字段）
    kwargs 支持: type, amount, category_id, note, date
    """
    if not kwargs:
        return
    conn = get_conn()
    sets = [f"{k}=?" for k in kwargs]
    values = list(kwargs.values()) + [rec_id]
    conn.execute(f"UPDATE records SET {', '.join(sets)} WHERE id=?", values)
    conn.commit()
    conn.close()


def delete_record(rec_id):
    """删除单条记录"""
    conn = get_conn()
    conn.execute("DELETE FROM records WHERE id=?", (rec_id,))
    conn.commit()
    conn.close()


def get_record_by_id(rec_id):
    """按 ID 查单条记录"""
    conn = get_conn()
    row = conn.execute("SELECT * FROM records WHERE id=?", (rec_id,)).fetchone()
    conn.close()
    return row


# ==================== 统计相关 ====================


def get_monthly_stats(year, month):
    """
    按月按分类汇总
    返回: [{category_name, type, total_amount}, ...]
    """
    conn = get_conn()
    month_str = f"{year}-{month:02d}"
    rows = conn.execute(
        """
        SELECT c.name AS category_name, r.type, SUM(r.amount) AS total_amount
        FROM records r
        JOIN categories c ON r.category_id = c.id
        WHERE strftime('%Y-%m', r.date) = ?
        GROUP BY r.category_id
        ORDER BY total_amount DESC
        """,
        (month_str,),
    ).fetchall()
    conn.close()
    return rows


def get_monthly_summary(year, month):
    """
    月度总收支
    返回: {total_income: float, total_expense: float, balance: float}
    """
    conn = get_conn()
    month_str = f"{year}-{month:02d}"
    row = conn.execute(
        """
        SELECT
            COALESCE(SUM(CASE WHEN type='income' THEN amount ELSE 0 END), 0) AS total_income,
            COALESCE(SUM(CASE WHEN type='expense' THEN amount ELSE 0 END), 0) AS total_expense
        FROM records
        WHERE strftime('%Y-%m', date) = ?
        """,
        (month_str,),
    ).fetchone()
    conn.close()
    return {
        "total_income": row["total_income"],
        "total_expense": row["total_expense"],
        "balance": row["total_income"] - row["total_expense"],
    }
