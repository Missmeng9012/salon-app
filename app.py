# -*- coding: utf-8 -*-
"""
在线预约美容美发管理系统
运行方式：streamlit run app.py
数据库：SQLite（文件 salon.db，首次运行自动建表并写入测试数据）
"""
import os
import sqlite3
from datetime import datetime, date, timedelta

import pandas as pd
import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "salon.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS stylists (
    stylist_id  TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    specialty   TEXT NOT NULL,
    level       TEXT NOT NULL DEFAULT '高级',
    phone       TEXT NOT NULL,
    work_status TEXT NOT NULL DEFAULT '在岗'
);
CREATE TABLE IF NOT EXISTS services (
    service_id  TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    category    TEXT NOT NULL,
    price       REAL NOT NULL,
    duration    INTEGER NOT NULL,
    description TEXT
);
CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    phone       TEXT NOT NULL UNIQUE,
    note        TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE TABLE IF NOT EXISTS appointments (
    appt_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    stylist_id  TEXT NOT NULL,
    service_id  TEXT NOT NULL,
    appt_time   TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT '待确认',
    remark      TEXT,
    created_at  TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
    FOREIGN KEY (stylist_id)  REFERENCES stylists(stylist_id),
    FOREIGN KEY (service_id)  REFERENCES services(service_id)
);
CREATE TABLE IF NOT EXISTS users (
    user_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    username   TEXT NOT NULL UNIQUE,
    password   TEXT NOT NULL,
    role       TEXT NOT NULL DEFAULT 'stylist',
    stylist_id TEXT,
    FOREIGN KEY (stylist_id) REFERENCES stylists(stylist_id)
);
"""

SEED_STYLISTS = [
    ("T001", "李静", "剪发、染发", "高级", "13803710001", "在岗"),
    ("T002", "王琳", "烫发、造型", "资深", "13803710002", "在岗"),
    ("T003", "张宇", "男士剪发、头皮护理", "首席", "13803710003", "在岗"),
    ("T004", "陈晨", "染发、盘发造型", "高级", "13803710004", "休假"),
]

SEED_SERVICES = [
    ("S001", "精致剪发（洗剪吹）", "剪发", 68.0, 60, "含洗发、修剪、吹干造型"),
    ("S002", "男士快剪", "剪发", 38.0, 30, "适合男性顾客的快速修剪"),
    ("S003", "空气刘海修剪", "剪发", 48.0, 40, "刘海单独修剪，可搭配任意项目"),
    ("S004", "全头染发", "染发", 288.0, 120, "植物染膏，含头皮隔离"),
    ("S005", "补色挑染", "染发", 168.0, 90, "局部补色，适合发根补染"),
    ("S006", "冷烫造型烫", "烫发", 358.0, 150, "适合细软发质的自然卷"),
    ("S007", "羊毛卷烫", "烫发", 468.0, 180, "卷度密集，需提前预约"),
    ("S008", "深层修护焗油", "护理", 128.0, 60, "针对干枯、毛躁、烫染受损发质"),
    ("S009", "头皮清洁护理", "护理", 98.0, 45, "去屑控油，适合油性头皮"),
    ("S010", "新娘造型盘发", "造型", 398.0, 120, "含试妆一次，需提前三天预约"),
]

SEED_USERS = [
    ("admin", "admin123", "admin", None),
    ("T001", "123456", "stylist", "T001"),
    ("T002", "123456", "stylist", "T002"),
    ("T003", "123456", "stylist", "T003"),
]


def get_conn():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    if conn.execute("SELECT COUNT(*) FROM stylists").fetchone()[0] == 0:
        conn.executemany("INSERT INTO stylists VALUES (?,?,?,?,?,?)", SEED_STYLISTS)
        conn.executemany("INSERT INTO services VALUES (?,?,?,?,?,?)", SEED_SERVICES)
        conn.executemany(
            "INSERT INTO users (username, password, role, stylist_id) VALUES (?,?,?,?)",
            SEED_USERS,
        )
        customers = [
            ("刘雨", "13700137001", "发质偏硬，烫染受损"),
            ("孙婷", "13700137002", "油性头皮，有头屑"),
            ("赵一鸣", "13700137003", "男士，只做快剪"),
            ("周敏", "13700137004", "长发及腰，偏好浅色系"),
        ]
        conn.executemany(
            "INSERT INTO customers (name, phone, note) VALUES (?,?,?)", customers
        )
        today = date.today()
        appts = [
            (1, "T001", "S001", f"{today - timedelta(days=2)} 10:00", "已完成", "想剪短一点"),
            (2, "T003", "S009", f"{today - timedelta(days=2)} 15:30", "已完成", "头皮容易出油"),
            (3, "T003", "S002", f"{today - timedelta(days=1)} 09:30", "已完成", "只剪两侧"),
            (4, "T001", "S004", f"{today} 14:00", "已确认", "希望偏棕色"),
            (1, "T002", "S008", f"{today + timedelta(days=1)} 11:00", "待确认", "头发比较干"),
            (2, "T001", "S003", f"{today + timedelta(days=2)} 10:30", "待确认", "刘海太长遮眼"),
        ]
        conn.executemany(
            "INSERT INTO appointments (customer_id, stylist_id, service_id, appt_time, status, remark)"
            " VALUES (?,?,?,?,?,?)",
            appts,
        )
    conn.commit()
    conn.close()


def q(sql, params=()):
    conn = get_conn()
    df = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    return df


def run(sql, params=()):
    conn = get_conn()
    cur = conn.execute(sql, params)
    conn.commit()
    last = cur.lastrowid
    conn.close()
    return last


def one(sql, params=()):
    conn = get_conn()
    row = conn.execute(sql, params).fetchone()
    conn.close()
    return row


# ----------------------------------------------------------------------
# AI 辅助：需求关键词 -> 项目特征匹配
# ----------------------------------------------------------------------
NEED_RULES = {
    "剪": ["剪发"], "短发": ["剪发"], "修": ["剪发"], "刘海": ["剪发"],
    "男": ["剪发"], "寸头": ["剪发"], "打薄": ["剪发"],
    "染": ["染发"], "颜色": ["染发"], "棕色": ["染发"], "挑染": ["染发"],
    "补色": ["染发"], "黑发": ["染发"], "浅色": ["染发"], "白头发": ["染发"],
    "烫": ["烫发"], "卷": ["烫发"], "蓬松": ["烫发"], "造型烫": ["烫发"],
    "干": ["护理"], "毛躁": ["护理"], "受损": ["护理"], "焗油": ["护理"],
    "发质": ["护理"], "顺滑": ["护理"],
    "头皮": ["护理"], "油": ["护理"], "屑": ["护理"], "痒": ["护理"],
    "新娘": ["造型"], "盘发": ["造型"], "婚礼": ["造型"], "伴娘": ["造型"],
}


SERVICE_BOOST = {
    "S008": ["干枯", "毛躁", "受损", "焗油", "顺滑", "打结", "很干"],
    "S009": ["头皮", "出油", "屑", "痒"],
    "S002": ["男士", "快剪", "寸头"],
    "S003": ["刘海"],
    "S010": ["新娘", "婚礼", "盘发", "伴娘"],
    "S005": ["补色", "发根", "挑染"],
    "S004": ["全染", "换色", "整头"],
    "S006": ["卷", "烫", "蓬松"],
    "S007": ["羊毛卷", "密集"],
    "S001": ["剪", "修"],
}


def recommend_services(need_text, budget, max_duration=None, top_k=3):
    """基于需求关键词与预算的推荐算法，返回 [(项目dict, 得分, 推荐理由)]"""
    df = q("SELECT * FROM services")
    text = (need_text or "").strip()
    hit_categories = set()
    for word, cats in NEED_RULES.items():
        if word and word in text:
            hit_categories.update(cats)

    results = []
    for _, row in df.iterrows():
        score = 0.0
        reasons = []
        if row["category"] in hit_categories:
            score += 4
            reasons.append("与您描述的需求同属" + row["category"] + "类")
        for word in SERVICE_BOOST.get(row["service_id"], []):
            if word in text:
                score += 3
                reasons.append(f"您提到“{word}”，正好匹配该项目")
                break
        if row["price"] <= budget:
            score += 3
            reasons.append(f"价格 {row['price']:.0f} 元，在您的预算内")
        else:
            score -= 4
            reasons.append(f"价格 {row['price']:.0f} 元，略超预算")
        if max_duration and row["duration"] <= max_duration:
            score += 1
            reasons.append(f"耗时约 {row['duration']} 分钟，时间来得及")
        score += max(0, 3 - row["price"] / 200.0) * 0.3
        results.append((row, score, reasons))

    results.sort(key=lambda x: x[1], reverse=True)
    return results[:top_k]


def build_reminder(appt_row):
    """AI 辅助生成预约提醒话术"""
    return (
        f"尊敬的{appt_row['customer_name']}您好，这里是本店客服。"
        f"您预约的{appt_row['service_name']}（{appt_row['duration']} 分钟，"
        f"费用 {appt_row['price']:.0f} 元）已安排给{appt_row['stylist_name']}发型师，"
        f"时间为 {appt_row['appt_time']}，当前状态为「{appt_row['status']}」。"
        f"请您提前 10 分钟到店，如需改约请提前 2 小时电话告知，谢谢。"
    )


def business_summary():
    """AI 辅助生成经营小结（规则 + 统计）"""
    df = q(
        "SELECT a.*, s.name AS service_name, s.category, s.price FROM appointments a "
        "JOIN services s ON a.service_id = s.service_id"
    )
    if df.empty:
        return "当前没有预约记录，建议先引导顾客在线下单积累数据。"
    valid = df[df["status"] != "已取消"]
    top_cat = valid["category"].value_counts().idxmax()
    top_svc = valid["service_name"].value_counts().idxmax()
    cancel_rate = (df["status"] == "已取消").mean() * 100
    pending = int((df["status"] == "待确认").sum())
    text = (
        f"近期共产生 {len(df)} 条预约，取消率 {cancel_rate:.1f}%，待确认 {pending} 条。"
        f"预约最多的项目是「{top_svc}」，最集中的类别是「{top_cat}」。"
    )
    if pending >= 3:
        text += "待确认订单偏多，建议安排专人当天回电确认，避免顾客流失。"
    if cancel_rate > 15:
        text += "取消率偏高，可在预约成功后加一条短信提醒，减少爽约。"
    if top_cat == "护理":
        text += "护理类需求旺盛，可考虑推出护理次卡提高复购。"
    elif top_cat == "染发":
        text += "染发需求较多，建议保证染膏库存并提前告知溢价项目。"
    return text


# ----------------------------------------------------------------------
# 页面：顾客预约
# ----------------------------------------------------------------------
def page_customer():
    st.title("在线预约美容美发")
    st.caption("填写信息即可预约，无需注册；提交后店员会电话与您确认。")

    tab1, tab2 = st.tabs(["我要预约", "查询我的预约"])

    with tab1:
        stylists = q("SELECT * FROM stylists WHERE work_status = '在岗'")
        services = q("SELECT * FROM services ORDER BY category, price")
        with st.form("appt_form"):
            col1, col2 = st.columns(2)
            cname = col1.text_input("您的姓名")
            cphone = col2.text_input("手机号", help="用于查询和联系，请填写 11 位手机号")
            cate = col1.selectbox("项目类别", sorted(services["category"].unique()))
            svc_name = col2.selectbox(
                "服务项目", services[services["category"] == cate]["name"].tolist()
            )
            svc_row = services[services["name"] == svc_name].iloc[0]
            st.caption(
                f"价格 {svc_row['price']:.0f} 元　预计耗时 {svc_row['duration']} 分钟　"
                f"{svc_row['description']}"
            )
            sty_name = col1.selectbox("指定发型师", stylists["name"].tolist() + ["不指定"])
            d = col2.date_input("预约日期", value=date.today() + timedelta(days=1),
                                min_value=date.today())
            t = col1.time_input("预约时间", value=datetime.strptime("10:00", "%H:%M").time())
            remark = st.text_area("备注（可不填）", placeholder="例如：发质偏硬、对染膏过敏、想剪短一点")
            ok = st.form_submit_button("提交预约", type="primary")

        if ok:
            if not cname or not cphone:
                st.error("姓名和手机号必须填写。")
            elif len(cphone) != 11 or not cphone.isdigit():
                st.error("手机号应为 11 位数字。")
            else:
                appt_time = f"{d} {t.strftime('%H:%M')}"
                stylist_id = (
                    "T001"
                    if sty_name == "不指定"
                    else stylists[stylists["name"] == sty_name].iloc[0]["stylist_id"]
                )
                clash = one(
                    "SELECT COUNT(*) FROM appointments WHERE stylist_id = ? AND appt_time = ?"
                    " AND status != '已取消'",
                    (stylist_id, appt_time),
                )[0]
                if clash:
                    st.warning("该发型师在这个时间已有预约，请换个时间或换位发型师。")
                else:
                    cus = one("SELECT customer_id FROM customers WHERE phone = ?", (cphone,))
                    if cus:
                        cid = cus[0]
                    else:
                        cid = run(
                            "INSERT INTO customers (name, phone, note) VALUES (?,?,?)",
                            (cname, cphone, remark),
                        )
                    run(
                        "INSERT INTO appointments (customer_id, stylist_id, service_id, appt_time,"
                        " status, remark) VALUES (?,?,?,?,?,?)",
                        (cid, stylist_id, svc_row["service_id"], appt_time, "待确认", remark),
                    )
                    st.success(f"预约已提交：{appt_time}　{svc_name}　发型师 {sty_name}")
                    st.info("如需修改或取消，请在下方「查询我的预约」中操作。")

    with tab2:
        phone = st.text_input("输入预约时填写的手机号")
        if phone:
            df = q(
                "SELECT a.appt_id AS 单号, a.appt_time AS 预约时间, s.name AS 项目,"
                " t.name AS 发型师, a.status AS 状态 FROM appointments a"
                " JOIN services s ON a.service_id = s.service_id"
                " JOIN stylists t ON a.stylist_id = t.stylist_id"
                " JOIN customers c ON a.customer_id = c.customer_id"
                " WHERE c.phone = ? ORDER BY a.appt_time DESC",
                (phone,),
            )
            if df.empty:
                st.warning("没有查到该手机号的预约记录。")
            else:
                st.dataframe(df, use_container_width=True, hide_index=True)
                cancel_id = st.selectbox("选择要取消的预约单号", df["单号"].tolist())
                if st.button("取消该预约"):
                    cur = one("SELECT status FROM appointments WHERE appt_id = ?", (cancel_id,))[0]
                    if cur in ("已完成", "已取消"):
                        st.error(f"该预约状态为「{cur}」，不能取消。")
                    else:
                        run("UPDATE appointments SET status = '已取消' WHERE appt_id = ?", (cancel_id,))
                        st.success("已取消，欢迎下次再约。")


# ----------------------------------------------------------------------
# 页面：数据概览
# ----------------------------------------------------------------------
def page_dashboard():
    st.title("数据概览")
    today = str(date.today())
    week_later = str(date.today() + timedelta(days=7))

    total = one("SELECT COUNT(*) FROM appointments")[0]
    today_cnt = one("SELECT COUNT(*) FROM appointments WHERE substr(appt_time,1,10) = ?", (today,))[0]
    pending = one("SELECT COUNT(*) FROM appointments WHERE status = '待确认'")[0]
    income = one(
        "SELECT IFNULL(SUM(s.price),0) FROM appointments a JOIN services s"
        " ON a.service_id = s.service_id WHERE a.status != '已取消'"
    )[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("累计预约", f"{total} 单")
    c2.metric("今日预约", f"{today_cnt} 单")
    c3.metric("待确认", f"{pending} 单")
    c4.metric("预计营业额", f"{income:.0f} 元")

    st.divider()
    st.subheader("近 14 天预约趋势")
    df14 = q(
        "SELECT substr(appt_time,1,10) AS 日期, COUNT(*) AS 预约数 FROM appointments"
        " WHERE substr(appt_time,1,10) >= ? AND status != '已取消'"
        " GROUP BY substr(appt_time,1,10) ORDER BY 日期",
        (str(date.today() - timedelta(days=13)),),
    )
    if df14.empty:
        st.info("近 14 天暂无预约数据。")
    else:
        st.bar_chart(df14.set_index("日期"), height=260)

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("项目预约排行 Top5")
        df_top = q(
            "SELECT s.name AS 项目, COUNT(*) AS 次数 FROM appointments a"
            " JOIN services s ON a.service_id = s.service_id"
            " WHERE a.status != '已取消' GROUP BY s.name ORDER BY 次数 DESC LIMIT 5"
        )
        st.dataframe(df_top, use_container_width=True, hide_index=True)
    with col2:
        st.subheader("预约状态分布")
        df_st = q("SELECT status AS 状态, COUNT(*) AS 数量 FROM appointments GROUP BY status")
        st.dataframe(df_st, use_container_width=True, hide_index=True)

    st.subheader("未来 7 天排期")
    df_week = q(
        "SELECT a.appt_id AS 单号, a.appt_time AS 预约时间, c.name AS 顾客,"
        " s.name AS 项目, t.name AS 发型师, a.status AS 状态 FROM appointments a"
        " JOIN customers c ON a.customer_id = c.customer_id"
        " JOIN services s ON a.service_id = s.service_id"
        " JOIN stylists t ON a.stylist_id = t.stylist_id"
        " WHERE substr(a.appt_time,1,10) BETWEEN ? AND ? ORDER BY a.appt_time",
        (today, week_later),
    )
    st.dataframe(df_week, use_container_width=True, hide_index=True)


# ----------------------------------------------------------------------
# 页面：预约管理（管理员）
# ----------------------------------------------------------------------
def page_appt_admin():
    st.title("预约管理")
    stylists = q("SELECT stylist_id, name FROM stylists")
    col1, col2, col3 = st.columns(3)
    st_filter = col1.selectbox("状态筛选", ["全部", "待确认", "已确认", "已完成", "已取消"])
    sty_filter = col2.selectbox("发型师筛选", ["全部"] + stylists["name"].tolist())
    kw = col3.text_input("顾客/手机号关键词")

    sql = (
        "SELECT a.appt_id AS 单号, a.appt_time AS 预约时间, c.name AS 顾客, c.phone AS 手机号,"
        " s.name AS 项目, s.price AS 价格, t.name AS 发型师, a.status AS 状态,"
        " IFNULL(a.remark,'') AS 备注 FROM appointments a"
        " JOIN customers c ON a.customer_id = c.customer_id"
        " JOIN services s ON a.service_id = s.service_id"
        " JOIN stylists t ON a.stylist_id = t.stylist_id WHERE 1 = 1"
    )
    params = []
    if st_filter != "全部":
        sql += " AND a.status = ?"
        params.append(st_filter)
    if sty_filter != "全部":
        sql += " AND t.name = ?"
        params.append(sty_filter)
    if kw:
        sql += " AND (c.name LIKE ? OR c.phone LIKE ? OR CAST(a.appt_id AS TEXT) = ?)"
        params += [f"%{kw}%", f"%{kw}%", kw]
    sql += " ORDER BY a.appt_time DESC"
    df = q(sql, tuple(params))
    st.caption(f"共 {len(df)} 条记录")
    st.dataframe(df, use_container_width=True, hide_index=True)

    if df.empty:
        return

    st.divider()
    st.subheader("修改预约状态")
    appt_id = st.selectbox("预约单号", df["单号"].tolist())
    new_status = st.radio("目标状态", ["已确认", "已完成", "已取消"], horizontal=True)
    c1, c2 = st.columns([1, 3])
    if c1.button("保存修改", type="primary"):
        run("UPDATE appointments SET status = ? WHERE appt_id = ?", (new_status, appt_id))
        st.success(f"单号 {appt_id} 已更新为「{new_status}」")
        st.rerun()
    if c2.button("删除该预约"):
        run("DELETE FROM appointments WHERE appt_id = ?", (appt_id,))
        st.success(f"单号 {appt_id} 已删除")
        st.rerun()


# ----------------------------------------------------------------------
# 页面：发型师管理
# ----------------------------------------------------------------------
def page_stylist_admin():
    st.title("发型师管理")
    df = q("SELECT stylist_id AS 编号, name AS 姓名, specialty AS 擅长项目, level AS 职级,"
           " phone AS 电话, work_status AS 状态 FROM stylists")
    st.dataframe(df, use_container_width=True, hide_index=True)

    with st.expander("新增发型师", expanded=False):
        with st.form("add_stylist"):
            c1, c2 = st.columns(2)
            sid = c1.text_input("编号（如 T005）")
            name = c2.text_input("姓名")
            spec = c1.text_input("擅长项目")
            level = c2.selectbox("职级", ["首席", "资深", "高级"])
            phone = c1.text_input("电话")
            status = c2.selectbox("状态", ["在岗", "休假"])
            if st.form_submit_button("保存"):
                if not sid or not name:
                    st.error("编号和姓名不能为空。")
                elif one("SELECT COUNT(*) FROM stylists WHERE stylist_id = ?", (sid,))[0]:
                    st.error("该编号已存在。")
                else:
                    run("INSERT INTO stylists VALUES (?,?,?,?,?,?)",
                        (sid, name, spec, level, phone, status))
                    st.success("新增成功。")
                    st.rerun()

    st.divider()
    st.subheader("调整状态 / 删除")
    sid = st.selectbox("选择发型师", q("SELECT stylist_id, name FROM stylists").apply(
        lambda r: f"{r['stylist_id']} {r['name']}", axis=1).tolist())
    sid = sid.split()[0]
    c1, c2, c3 = st.columns(3)
    if c1.button("设为在岗"):
        run("UPDATE stylists SET work_status = '在岗' WHERE stylist_id = ?", (sid,))
        st.rerun()
    if c2.button("设为休假"):
        run("UPDATE stylists SET work_status = '休假' WHERE stylist_id = ?", (sid,))
        st.rerun()
    if c3.button("删除发型师"):
        used = one("SELECT COUNT(*) FROM appointments WHERE stylist_id = ?", (sid,))[0]
        if used:
            st.error("该发型师已有预约记录，不能删除（外键约束）。")
        else:
            run("DELETE FROM stylists WHERE stylist_id = ?", (sid,))
            st.rerun()


# ----------------------------------------------------------------------
# 页面：服务项目管理
# ----------------------------------------------------------------------
def page_service_admin():
    st.title("服务项目管理")
    df = q("SELECT service_id AS 编号, name AS 名称, category AS 分类, price AS 价格,"
           " duration AS 耗时分钟, description AS 说明 FROM services")
    st.dataframe(df, use_container_width=True, hide_index=True)

    with st.expander("新增 / 调价", expanded=False):
        tab1, tab2 = st.tabs(["新增项目", "修改价格"])
        with tab1:
            with st.form("add_service"):
                c1, c2 = st.columns(2)
                sid = c1.text_input("编号（如 S011）")
                name = c2.text_input("名称")
                cate = c1.selectbox("分类", ["剪发", "染发", "烫发", "护理", "造型"])
                price = c2.number_input("价格（元）", 0.0, 5000.0, 68.0, 1.0)
                dur = c1.number_input("耗时（分钟）", 10, 480, 60, 5)
                desc = c2.text_input("说明")
                if st.form_submit_button("保存"):
                    if not sid or not name:
                        st.error("编号和名称不能为空。")
                    elif one("SELECT COUNT(*) FROM services WHERE service_id = ?", (sid,))[0]:
                        st.error("该编号已存在。")
                    else:
                        run("INSERT INTO services VALUES (?,?,?,?,?,?)",
                            (sid, name, cate, price, dur, desc))
                        st.success("新增成功。")
                        st.rerun()
        with tab2:
            names = q("SELECT service_id, name FROM services")
            target = st.selectbox("项目", names.apply(lambda r: f"{r['service_id']} {r['name']}",
                                                    axis=1).tolist())
            new_price = st.number_input("新价格（元）", 0.0, 5000.0, 68.0, 1.0, key="np")
            if st.button("更新价格"):
                run("UPDATE services SET price = ? WHERE service_id = ?",
                    (new_price, target.split()[0]))
                st.success("价格已更新。")
                st.rerun()


# ----------------------------------------------------------------------
# 页面：顾客管理
# ----------------------------------------------------------------------
def page_customer_admin():
    st.title("顾客管理")
    kw = st.text_input("按姓名或手机号搜索")
    sql = ("SELECT c.customer_id AS 编号, c.name AS 姓名, c.phone AS 手机号,"
           " IFNULL(c.note,'') AS 备注,"
           " (SELECT COUNT(*) FROM appointments a WHERE a.customer_id = c.customer_id) AS 预约次数"
           " FROM customers c")
    params = ()
    if kw:
        sql += " WHERE c.name LIKE ? OR c.phone LIKE ?"
        params = (f"%{kw}%", f"%{kw}%")
    st.dataframe(q(sql, params), use_container_width=True, hide_index=True)


# ----------------------------------------------------------------------
# 页面：AI 辅助
# ----------------------------------------------------------------------
def page_ai():
    st.title("AI 辅助功能")
    st.caption("演示用轻量模型：关键词意图识别 + 预算评分，无需联网调用大模型。")

    tab1, tab2, tab3 = st.tabs(["智能项目推荐", "预约提醒生成", "经营小结"])

    with tab1:
        need = st.text_area("描述您的需求", "头发很干很毛躁，想做染发，预算三百左右")
        c1, c2 = st.columns(2)
        budget = c1.number_input("预算（元）", 20.0, 5000.0, 300.0, 10.0)
        max_dur = c2.number_input("可接受最长耗时（分钟，0 表示不限）", 0, 480, 0, 10)
        if st.button("生成推荐", type="primary"):
            res = recommend_services(need, budget, max_dur if max_dur else None)
            for row, score, reasons in res:
                st.success(
                    f"**{row['name']}**（{row['category']}　{row['price']:.0f} 元　"
                    f"{row['duration']} 分钟）　匹配度 {score:.1f}"
                )
                st.caption("推荐理由：" + "；".join(reasons) + f"。{row['description']}")

    with tab2:
        df = q(
            "SELECT a.appt_id, a.appt_time, c.name AS customer_name, s.name AS service_name,"
            " s.duration, s.price, t.name AS stylist_name, a.status FROM appointments a"
            " JOIN customers c ON a.customer_id = c.customer_id"
            " JOIN services s ON a.service_id = s.service_id"
            " JOIN stylists t ON a.stylist_id = t.stylist_id"
            " WHERE a.status IN ('待确认','已确认') ORDER BY a.appt_time"
        )
        if df.empty:
            st.info("当前没有待确认或已确认的预约。")
        else:
            pick = st.selectbox(
                "选择预约", df.apply(lambda r: f"#{r['appt_id']} {r['customer_name']} {r['appt_time']}",
                                   axis=1).tolist())
            idx = int(pick.split()[0].replace("#", ""))
            row = df[df["appt_id"] == idx].iloc[0]
            st.text_area("生成的提醒话术（可直接复制发送）", build_reminder(row), height=140)

    with tab3:
        if st.button("生成本期经营小结"):
            st.info(business_summary())


# ----------------------------------------------------------------------
# 页面：发型师工作台
# ----------------------------------------------------------------------
def page_stylist(stylist_id, stylist_name):
    st.title(f"{stylist_name} 的工作台")
    today = str(date.today())
    df = q(
        "SELECT a.appt_id AS 单号, a.appt_time AS 预约时间, c.name AS 顾客, c.phone AS 手机号,"
        " s.name AS 项目, s.duration AS 耗时, a.status AS 状态, IFNULL(a.remark,'') AS 备注"
        " FROM appointments a JOIN customers c ON a.customer_id = c.customer_id"
        " JOIN services s ON a.service_id = s.service_id"
        " WHERE a.stylist_id = ? ORDER BY a.appt_time DESC",
        (stylist_id,),
    )
    c1, c2, c3 = st.columns(3)
    c1.metric("我的预约", f"{len(df)} 单")
    c2.metric("今日预约", f"{int((df['预约时间'].str[:10] == today).sum())} 单")
    c3.metric("待确认", f"{int((df['状态'] == '待确认').sum())} 单")

    st.subheader("我的预约列表")
    st.dataframe(df, use_container_width=True, hide_index=True)

    if not df.empty:
        st.subheader("处理预约")
        appt_id = st.selectbox("预约单号", df["单号"].tolist())
        new_status = st.radio("更新为", ["已确认", "已完成", "已取消"], horizontal=True)
        if st.button("提交", type="primary"):
            run("UPDATE appointments SET status = ? WHERE appt_id = ?", (new_status, appt_id))
            st.success("已更新。")
            st.rerun()


# ----------------------------------------------------------------------
# 登录与主入口
# ----------------------------------------------------------------------
def do_login(username, password):
    row = one(
        "SELECT u.username, u.role, u.stylist_id, IFNULL(s.name,'管理员') AS name FROM users u"
        " LEFT JOIN stylists s ON u.stylist_id = s.stylist_id"
        " WHERE u.username = ? AND u.password = ?",
        (username, password),
    )
    return dict(row) if row else None


def main():
    st.set_page_config(page_title="在线预约美容美发管理系统", page_icon="💇", layout="wide")
    init_db()

    if "user" not in st.session_state:
        st.session_state.user = None

    st.sidebar.title("💇 美发预约系统")
    mode = st.sidebar.radio("身份", ["顾客（免登录预约）", "员工登录"])

    if mode == "员工登录" and st.session_state.user is None:
        with st.sidebar.form("login"):
            st.markdown("**员工登录**")
            u = st.text_input("账号")
            p = st.text_input("密码", type="password")
            if st.form_submit_button("登录", type="primary"):
                user = do_login(u, p)
                if user:
                    st.session_state.user = user
                    st.rerun()
                else:
                    st.sidebar.error("账号或密码错误。")
        st.info("管理员账号 admin / admin123；发型师账号 T001~T003，密码 123456。")
        st.stop()

    user = st.session_state.user

    if mode == "顾客（免登录预约）":
        page_customer()
        return

    if user is None:
        st.stop()

    st.sidebar.success(f"当前用户：{user['name']}（{user['role']}）")
    if st.sidebar.button("退出登录"):
        st.session_state.user = None
        st.rerun()

    if user["role"] == "admin":
        nav = st.sidebar.radio(
            "功能菜单",
            ["数据概览", "预约管理", "发型师管理", "服务项目管理", "顾客管理", "AI 辅助功能"],
        )
        if nav == "数据概览":
            page_dashboard()
        elif nav == "预约管理":
            page_appt_admin()
        elif nav == "发型师管理":
            page_stylist_admin()
        elif nav == "服务项目管理":
            page_service_admin()
        elif nav == "顾客管理":
            page_customer_admin()
        else:
            page_ai()
    else:
        page_stylist(user["stylist_id"], user["name"])


if __name__ == "__main__":
    main()
