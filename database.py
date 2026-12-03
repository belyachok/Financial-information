import calendar
import sqlite3
from datetime import datetime
from datetime import date, timedelta

DB_PATH = "wallet.db"

def get_reminders_for_date(iso_date):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute(
        "SELECT id, due_date, amount, type, bank, comment, status, actual_amount "
        "FROM reminders WHERE due_date=? ORDER BY CASE status WHEN 'pending' THEN 0 ELSE 1 END, id DESC",
        (iso_date,),
    )
    rows = c.fetchall()
    conn.close()
    return [
        {
            "id": r[0],
            "due_date": r[1],
            "amount": r[2],
            "type": r[3],
            "bank": r[4],
            "comment": r[5],
            "status": r[6],
            "actual_amount": r[7],
        }
        for r in rows
    ]

def get_reminders_for_date(iso_date):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute(
        "SELECT id, due_date, amount, type, bank, comment, status, actual_amount "
        "FROM reminders WHERE due_date=? ORDER BY CASE status WHEN 'pending' THEN 0 ELSE 1 END, id DESC",
        (iso_date,),
    )
    rows = c.fetchall()
    conn.close()
    return [
        {
            "id": r[0],
            "due_date": r[1],
            "amount": r[2],
            "type": r[3],
            "bank": r[4],
            "comment": r[5],
            "status": r[6],
            "actual_amount": r[7],
        }
        for r in rows
    ]


def update_reminder(reminder_id, due_date, amount, ttype="expense", bank="vtb", comment=""):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute(
        "UPDATE reminders SET due_date=?, amount=?, type=?, bank=?, comment=? WHERE id=?",
        (due_date, amount, ttype, bank, comment, reminder_id),
    )
    conn.commit()
    conn.close()

def update_reminder(reminder_id, due_date, amount, ttype="expense", bank="vtb", comment=""):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute(
        "UPDATE reminders SET due_date=?, amount=?, type=?, bank=?, comment=? WHERE id=?",
        (due_date, amount, ttype, bank, comment, reminder_id),
    )
    conn.commit()
    conn.close()

def _ensure_tables(conn):
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            amount REAL NOT NULL,
            type TEXT NOT NULL,          -- 'income' | 'expense' | 'transfer'
            bank TEXT NOT NULL,          -- 'vtb' | 'sber'
            comment TEXT DEFAULT '',
            category TEXT NOT NULL DEFAULT 'other'
        )
    """)
    c.execute("PRAGMA table_info(transactions)")
    cols = {row[1] for row in c.fetchall()}
    if "category" not in cols:
        c.execute("ALTER TABLE transactions ADD COLUMN category TEXT NOT NULL DEFAULT 'other'")
    if "created_time" not in cols:
        c.execute("ALTER TABLE transactions ADD COLUMN created_time TEXT NOT NULL DEFAULT ''")

    c.execute("""
        CREATE TABLE IF NOT EXISTS recurring_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            start_date TEXT NOT NULL,
            amount REAL NOT NULL,
            type TEXT NOT NULL,          -- 'income' | 'expense' | 'transfer'
            bank TEXT NOT NULL,          -- 'vtb' | 'sber'
            comment TEXT DEFAULT '',
            frequency TEXT NOT NULL,     -- 'daily' | 'weekly' | 'monthly'
            active INTEGER DEFAULT 1
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS recurring_confirmations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recurring_id INTEGER NOT NULL,
            due_date TEXT NOT NULL,
            status TEXT NOT NULL,        -- 'confirmed' | 'skipped'
            actual_amount REAL,
            UNIQUE(recurring_id, due_date)
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            due_date TEXT NOT NULL,
            amount REAL NOT NULL,
            type TEXT NOT NULL,          -- 'expense' | 'income' | 'transfer'
            bank TEXT NOT NULL,          -- 'vtb' | 'sber'
            comment TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'pending',  -- 'pending' | 'done' | 'skipped'
            actual_amount REAL
        )
    """)
    conn.commit()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    conn.close()


def add_transaction(d, amount, ttype, bank, comment="", category="other", created_time=None):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    t_str = created_time or datetime.now().strftime("%H:%M")
    c.execute(
        "INSERT INTO transactions (date, amount, type, bank, comment, category, created_time) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (d, amount, ttype, bank, comment, category or "other", t_str),
    )
    conn.commit()
    conn.close()


def update_transaction(tx_id, d, amount, ttype, bank, comment="", category="other"):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute(
        "UPDATE transactions SET date=?, amount=?, type=?, bank=?, comment=?, category=? WHERE id=?",
        (d, amount, ttype, bank, comment, category or "other", tx_id),
    )
    conn.commit()
    conn.close()


def delete_transaction(tx_id):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute("DELETE FROM transactions WHERE id=?", (tx_id,))
    conn.commit()
    conn.close()


def add_recurring_payment(start_date, amount, ttype, bank, comment="", frequency="monthly"):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute(
        "INSERT INTO recurring_payments (start_date, amount, type, bank, comment, frequency, active) "
        "VALUES (?, ?, ?, ?, ?, ?, 1)",
        (start_date, amount, ttype, bank, comment, frequency),
    )
    conn.commit()
    conn.close()


def get_recurring_payments(only_active=False):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    if only_active:
        c.execute(
            "SELECT id, start_date, amount, type, bank, comment, frequency, active "
            "FROM recurring_payments WHERE active=1 ORDER BY id DESC"
        )
    else:
        c.execute(
            "SELECT id, start_date, amount, type, bank, comment, frequency, active "
            "FROM recurring_payments ORDER BY active DESC, id DESC"
        )
    rows = c.fetchall()
    conn.close()
    return [
        {
            "id": r[0],
            "start_date": r[1],
            "amount": r[2],
            "type": r[3],
            "bank": r[4],
            "comment": r[5],
            "frequency": r[6],
            "active": bool(r[7]),
        }
        for r in rows
    ]


def toggle_recurring_payment(rec_id, active):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute(
        "UPDATE recurring_payments SET active=? WHERE id=?",
        (1 if active else 0, rec_id),
    )
    conn.commit()
    conn.close()


def delete_recurring_payment(rec_id):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute("DELETE FROM recurring_payments WHERE id=?", (rec_id,))
    c.execute("DELETE FROM recurring_confirmations WHERE recurring_id=?", (rec_id,))
    conn.commit()
    conn.close()


def _occurs_on_date(rec, target_date: date) -> bool:
    start = date.fromisoformat(rec["start_date"])
    if target_date < start:
        return False

    freq = rec["frequency"]
    if freq == "daily":
        return True
    if freq == "weekly":
        return (target_date - start).days % 7 == 0
    if freq == "monthly":
        last_day = calendar.monthrange(target_date.year, target_date.month)[1]
        expected_day = min(start.day, last_day)
        return target_date.day == expected_day
    return False


def get_recurring_occurrences(start_iso: str, end_iso: str):
    start_d = date.fromisoformat(start_iso)
    end_d = date.fromisoformat(end_iso)
    active_recs = get_recurring_payments(only_active=True)

    occurrences = {}
    cur = start_d
    while cur <= end_d:
        matched = [dict(r, date=cur.isoformat()) for r in active_recs if _occurs_on_date(r, cur)]
        if matched:
            occurrences[cur.isoformat()] = matched
        cur += timedelta(days=1)
    return occurrences


def get_pending_recurring_due(ref_date_iso=None, lookback_days=30):
    ref_d = date.fromisoformat(ref_date_iso) if ref_date_iso else date.today()
    start_d = ref_d - timedelta(days=lookback_days)
    active_recs = get_recurring_payments(only_active=True)
    if not active_recs:
        return []

    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute(
        "SELECT recurring_id, due_date FROM recurring_confirmations WHERE due_date >= ? AND due_date <= ?",
        (start_d.isoformat(), ref_d.isoformat()),
    )
    handled = {(r[0], r[1]) for r in c.fetchall()}
    conn.close()

    due_items = []
    cur = start_d
    while cur <= ref_d:
        d_iso = cur.isoformat()
        for rec in active_recs:
            if _occurs_on_date(rec, cur) and (rec["id"], d_iso) not in handled:
                due_items.append(dict(rec, due_date=d_iso))
        cur += timedelta(days=1)
    return due_items


def confirm_recurring_due(rec, actual_amount=None, create_tx=True):
    due_iso = rec["due_date"]
    final_amount = float(actual_amount) if actual_amount is not None else float(rec["amount"])
    cat = "subscriptions" if rec["type"] == "expense" else "other"

    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute(
        "INSERT OR REPLACE INTO recurring_confirmations (recurring_id, due_date, status, actual_amount) "
        "VALUES (?, ?, 'confirmed', ?)",
        (rec["id"], due_iso, final_amount),
    )
    if create_tx:
        c.execute(
            "INSERT INTO transactions (date, amount, type, bank, comment, category) VALUES (?, ?, ?, ?, ?, ?)",
            (due_iso, final_amount, rec["type"], rec["bank"], rec["comment"], cat),
        )
    conn.commit()
    conn.close()


def skip_recurring_due(rec):
    due_iso = rec["due_date"]
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute(
        "INSERT OR REPLACE INTO recurring_confirmations (recurring_id, due_date, status, actual_amount) "
        "VALUES (?, ?, 'skipped', NULL)",
        (rec["id"], due_iso),
    )
    conn.commit()
    conn.close()


def add_reminder(due_date, amount, ttype="expense", bank="vtb", comment=""):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute(
        "INSERT INTO reminders (due_date, amount, type, bank, comment, status, actual_amount) "
        "VALUES (?, ?, ?, ?, ?, 'pending', NULL)",
        (due_date, amount, ttype, bank, comment),
    )
    conn.commit()
    conn.close()


def get_reminders(include_resolved=True):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    if include_resolved:
        c.execute(
            "SELECT id, due_date, amount, type, bank, comment, status, actual_amount "
            "FROM reminders ORDER BY CASE status WHEN 'pending' THEN 0 ELSE 1 END, due_date ASC, id DESC"
        )
    else:
        c.execute(
            "SELECT id, due_date, amount, type, bank, comment, status, actual_amount "
            "FROM reminders WHERE status='pending' ORDER BY due_date ASC, id DESC"
        )
    rows = c.fetchall()
    conn.close()
    return [
        {
            "id": r[0],
            "due_date": r[1],
            "amount": r[2],
            "type": r[3],
            "bank": r[4],
            "comment": r[5],
            "status": r[6],
            "actual_amount": r[7],
        }
        for r in rows
    ]


def get_past_due_reminders(ref_date_iso=None):
    ref_iso = ref_date_iso or date.today().isoformat()
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute(
        "SELECT id, due_date, amount, type, bank, comment, status, actual_amount "
        "FROM reminders WHERE status='pending' AND due_date < ? ORDER BY due_date ASC, id ASC",
        (ref_iso,),
    )
    rows = c.fetchall()
    conn.close()
    return [
        {
            "id": r[0],
            "due_date": r[1],
            "amount": r[2],
            "type": r[3],
            "bank": r[4],
            "comment": r[5],
            "status": r[6],
            "actual_amount": r[7],
        }
        for r in rows
    ]


def resolve_reminder_done(reminder_id, actual_amount, create_tx=True):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute(
        "SELECT due_date, amount, type, bank, comment FROM reminders WHERE id=?",
        (reminder_id,),
    )
    row = c.fetchone()
    if not row:
        conn.close()
        return

    due_date, planned_amount, ttype, bank, comment = row
    final_amount = float(actual_amount) if actual_amount is not None else float(planned_amount)

    c.execute(
        "UPDATE reminders SET status='done', actual_amount=? WHERE id=?",
        (final_amount, reminder_id),
    )
    if create_tx:
        c.execute(
            "INSERT INTO transactions (date, amount, type, bank, comment, category) VALUES (?, ?, ?, ?, ?, 'other')",
            (due_date, final_amount, ttype, bank, comment),
        )
    conn.commit()
    conn.close()


def resolve_reminder_skipped(reminder_id):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute(
        "UPDATE reminders SET status='skipped' WHERE id=?",
        (reminder_id,),
    )
    conn.commit()
    conn.close()


def delete_reminder(reminder_id):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute("DELETE FROM reminders WHERE id=?", (reminder_id,))
    conn.commit()
    conn.close()


def _period_start(period):
    today = date.today()
    if period == "week":
        return (today - timedelta(days=today.weekday())).isoformat()
    if period == "month":
        return today.replace(day=1).isoformat()
    if period == "year":
        return today.replace(month=1, day=1).isoformat()
    return "0000-00-00"


def get_balance(bank="all", period="month"):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    start = _period_start(period)

    query = "SELECT type, amount FROM transactions WHERE date >= ?"
    params = [start]

    if bank != "all":
        query += " AND bank=?"
        params.append(bank)

    c.execute(query, tuple(params))
    rows = c.fetchall()
    conn.close()

    income = sum(r[1] for r in rows if r[0] == "income")
    expense = sum(r[1] for r in rows if r[0] == "expense")
    transfers = sum(r[1] for r in rows if r[0] == "transfer")
    return income, expense, income - expense - transfers


def _shift_months(base_year, base_month, delta_months):
    idx = (base_year * 12 + (base_month - 1)) + delta_months
    y = idx // 12
    m = (idx % 12) + 1
    return y, m


def get_analytics(bank="all", period="month"):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    start = _period_start(period)

    query = "SELECT type, bank, amount, comment, category FROM transactions WHERE date >= ?"
    params = [start]

    if bank != "all":
        query += " AND bank=?"
        params.append(bank)

    c.execute(query, tuple(params))
    rows = c.fetchall()

    income = 0.0
    expense = 0.0
    transfers = 0.0
    by_bank = {
        "vtb": {"income": 0.0, "expense": 0.0, "transfer": 0.0},
        "sber": {"income": 0.0, "expense": 0.0, "transfer": 0.0},
    }
    by_category = {}

    for ttype, b, amt, comment, category in rows:
        val = float(amt)
        if ttype == "income":
            income += val
        elif ttype == "expense":
            expense += val
        elif ttype == "transfer":
            transfers += val

        if b in by_bank and ttype in by_bank[b]:
            by_bank[b][ttype] += val

        if ttype in ("expense", "transfer"):
            cat_key = category or ("subscriptions" if "подпис" in (comment or "").lower() else "other")
            by_category[cat_key] = by_category.get(cat_key, 0.0) + val

    # Столбцы по последним 6 месяцам (для столбчатого графика)
    today = date.today()
    months_series = []
    for offset in range(-5, 1):
        y, m = _shift_months(today.year, today.month, offset)
        prefix = f"{y:04d}-{m:02d}"
        m_query = "SELECT type, amount FROM transactions WHERE date LIKE ?"
        m_params = [prefix + "%"]
        if bank != "all":
            m_query += " AND bank=?"
            m_params.append(bank)
        c.execute(m_query, tuple(m_params))
        m_rows = c.fetchall()
        m_exp = sum(float(r[1]) for r in m_rows if r[0] == "expense")
        m_tr = sum(float(r[1]) for r in m_rows if r[0] == "transfer")
        months_series.append({
            "year": y,
            "month": m,
            "expense": m_exp,
            "transfer": m_tr,
            "total": m_exp + m_tr,
        })

    conn.close()

    cat_sorted = sorted(by_category.items(), key=lambda x: x[1], reverse=True)
    return {
        "income": income,
        "expense": expense,
        "transfers": transfers,
        "by_bank": by_bank,
        "by_category": cat_sorted,
        "months_series": months_series,
    }


def get_transactions_grouped(bank="all", period="month", tx_filter="all", search_query=""):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    start = _period_start(period)

    query = (
            "SELECT id, date, amount, type, bank, comment, category, created_time "
            "FROM transactions WHERE date >= ?"
        )
    params = [start]

    if bank != "all":
        query += " AND bank=?"
        params.append(bank)

    if tx_filter == "transfers":
        query += " AND type='transfer'"
    elif tx_filter == "no_transfers":
        query += " AND type!='transfer'"

    if search_query:
        query += " AND (comment LIKE ? OR CAST(amount AS TEXT) LIKE ?)"
        params.extend([f"%{search_query}%", f"%{search_query}%"])

    query += " ORDER BY date DESC, id DESC"

    c.execute(query, tuple(params))
    rows = c.fetchall()
    conn.close()

    grouped = {}
    for r in rows:
        grouped.setdefault(r[1], []).append({
            "id": r[0],
            "date": r[1],
            "amount": r[2],
            "type": r[3],
            "bank": r[4],
            "comment": r[5],
            "category": r[6] or "other",
            "created_time": r[7] or "",
        })
    return grouped


def get_dates_with_transactions_in_month(year, month):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    prefix = f"{year:04d}-{month:02d}"
    c.execute("SELECT DISTINCT date FROM transactions WHERE date LIKE ?", (prefix + "%",))
    result = {r[0] for r in c.fetchall()}
    conn.close()
    return result


def get_transactions_for_date(iso_date):
    conn = sqlite3.connect(DB_PATH)
    _ensure_tables(conn)
    c = conn.cursor()
    c.execute(
        "SELECT id, date, amount, type, bank, comment, category FROM transactions "
        "WHERE date=? ORDER BY id",
        (iso_date,),
    )
    rows = c.fetchall()
    conn.close()
    return [
        {
            "id": r[0],
            "date": r[1],
            "amount": r[2],
            "type": r[3],
            "bank": r[4],
            "comment": r[5],
            "category": r[6] or "other",
            "created_time": r[7] or "",
        }
        for r in rows
    ]