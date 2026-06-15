# CLAUDE.md

## 项目概述

记账助手 — 轻量化本地 Web 记账工具，纯本地运行，数据存储在 SQLite。

- **技术栈**: Python3 + Streamlit + SQLite3
- **图表库**: Plotly（交互式饼图/柱状图）
- **目标用户**: 编程新手，代码注释充分、结构简单清晰
- **关键注意**: 添加账单页的 selectbox 使用动态 key `cat_select_{type}`，确保切换收支类型时下拉选项正确刷新

## 项目结构

```
finance_cli/
  app.py                 # 主入口 + 欢迎页
  database.py            # SQLite3 数据库封装（建表/CRUD/统计）
  pages/
    01_添加账单.py        # 收支记录录入 + 自定义分类
    02_账单列表.py        # 筛选/分页/修改/删除
    03_收支统计.py        # 月度汇总卡片 + 饼图 + 柱状图
  finance.db             # SQLite 数据库文件（自动生成，已 gitignore）
  requirements.txt       # streamlit + plotly
```

## 常用命令

```bash
# 安装依赖
pip install -r requirements.txt

# 启动应用
streamlit run app.py

# 查看数据库（调试用）
sqlite3 finance.db ".tables"
sqlite3 finance.db "SELECT * FROM records ORDER BY date DESC LIMIT 10;"
```

## 数据库结构

### categories 表（分类）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增主键 |
| name | TEXT | 分类名称（与 type 组合唯一） |
| type | TEXT | income / expense |
| is_preset | INTEGER | 1=预设（不可删），0=自定义 |

预设分类：
- 支出：餐饮、交通、住房、娱乐
- 收入：工资、副业

### records 表（账单记录）
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER PK | 自增主键 |
| type | TEXT | income / expense |
| amount | REAL | 金额（正数，>0） |
| category_id | INTEGER FK | 关联 categories.id |
| note | TEXT | 备注 |
| date | TEXT | 日期 YYYY-MM-DD |
| created_at | TEXT | 创建时间 |

## 核心设计决策

1. **金额存正数** — 通过 `type` 字段区分收支，金额始终 >0，避免负号混淆
2. **后端分页** — `get_records()` 使用 LIMIT/OFFSET，每页 20 条
3. **分类幂等初始化** — `INSERT OR IGNORE`，`init_db()` 可重复调用
4. **预设分类保护** — `is_preset=1` 的分类不可删除
5. **自定义分类删除保护** — 有关联记录时禁止删除
6. **数据库路径** — `database.py` 中 `DB_PATH` 固定为同目录 `finance.db`

## database.py 函数速查

| 函数 | 用途 |
|------|------|
| `init_db()` | 建表 + 插入预设分类 |
| `get_categories(type?)` | 获取分类列表 |
| `add_category(name, type)` | 新增自定义分类 |
| `delete_category(id)` | 删除分类（带保护） |
| `add_record(type, amount, cat_id, note, date)` | 新增记录 |
| `get_records(start_date?, end_date?, type?, cat_id?, page, page_size)` | 分页查询 |
| `get_record_by_id(id)` | 单条查询 |
| `update_record(id, **kwargs)` | 更新记录字段 |
| `delete_record(id)` | 删除记录 |
| `get_monthly_stats(year, month)` | 按分类月度汇总 |
| `get_monthly_summary(year, month)` | 月度总收入/支出/结余 |

## 注意事项

- 运行环境使用 Git Bash，命令用 Unix 风格路径
- Streamlit 脚本修改后浏览器会自动刷新
- 数据库文件 `finance.db` 由程序自动创建，无需手动初始化
- 日期格式统一 `YYYY-MM-DD`，与 SQLite 字符串比较兼容
