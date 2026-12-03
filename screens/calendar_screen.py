from datetime import date, timedelta
from kivy.clock import Clock
from kivy.metrics import dp
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.button import MDFloatingActionButton, MDFlatButton, MDRaisedButton
from kivymd.uix.dialog import MDDialog

import database as db
from models import MONTHS_NOM, format_date_ru, format_money, BANK_NAMES
from widgets.day_cell import DayCell
from widgets.add_transaction_dialog import AddTransactionDialog
from widgets.add_reminder_dialog import AddReminderDialog


class CalendarScreen(MDScreen):
    def __init__(self, on_menu_open=None, on_data_changed=None, **kw):
        super().__init__(**kw)
        self.on_menu_open = on_menu_open
        self.on_data_changed = on_data_changed
        self.selected_date = date.today()
        self.occurrences_by_date = {}
        self.reminders_by_date = {}
        self._today_widget = None
        self._day_cells = {}

        self.start_date = date.today() - timedelta(days=90)
        self.end_date = date.today() + timedelta(days=60)

        root = MDBoxLayout(orientation="vertical")
        root.add_widget(MDTopAppBar(
            title="Календарь",
            elevation=0,
            left_action_items=[["menu", lambda *a: self._trigger_menu()]],
        ))

        self.scroll = MDScrollView()
        self.content = MDBoxLayout(
            orientation="vertical", size_hint_y=None, spacing=dp(4),
            padding=[dp(14), dp(10)],
        )
        self.content.bind(minimum_height=self.content.setter("height"))
        self.scroll.add_widget(self.content)
        root.add_widget(self.scroll)

        self.add_widget(root)

        self.fab = MDFloatingActionButton(
            icon="plus", pos_hint={"right": 0.95, "y": 0.1},
        )
        self.fab.bind(on_release=lambda *a: self._open_add())
        self.add_widget(self.fab)

        self._build_timeline()

    def _trigger_menu(self):
        if self.on_menu_open:
            self.on_menu_open()

    def refresh(self):
        self._build_timeline()

    def _notify_changed(self):
        self._build_timeline()
        if self.on_data_changed:
            self.on_data_changed()

    def scroll_to_today(self):
        def _do_scroll(*args):
            if self._today_widget is not None:
                self.scroll.scroll_to(self._today_widget, padding=dp(80), animate=False)

        Clock.schedule_once(_do_scroll, 0.05)

    def _set_cell_selected(self, d_iso, selected):
        cell = self._day_cells.get(d_iso)
        if cell is None:
            return
        if hasattr(cell, "set_selected"):
            cell.set_selected(selected)
        elif hasattr(cell, "is_selected"):
            cell.is_selected = selected
            if hasattr(cell, "_update_bg"):
                cell._update_bg()
            elif hasattr(cell, "_redraw"):
                cell._redraw()

    def _build_timeline(self):
        self.content.clear_widgets()
        self._today_widget = None
        self._day_cells = {}

        conn = db.sqlite3.connect(db.DB_PATH)
        db._ensure_tables(conn)
        c = conn.cursor()
        c.execute("SELECT DISTINCT date FROM transactions")
        dates_with_tx = {r[0] for r in c.fetchall()}
        c.execute("SELECT due_date FROM reminders WHERE status='pending'")
        rem_rows = c.fetchall()
        conn.close()

        self.reminders_by_date = {}
        for (d_str,) in rem_rows:
            self.reminders_by_date.setdefault(d_str, 0)
            self.reminders_by_date[d_str] += 1

        self.occurrences_by_date = db.get_recurring_occurrences(
            self.start_date.isoformat(), self.end_date.isoformat()
        )

        current = self.start_date
        current_month = None
        today_d = date.today()

        while current <= self.end_date:
            if current.month != current_month:
                current_month = current.month
                self.content.add_widget(MDLabel(
                    text=f"{MONTHS_NOM[current_month - 1]} {current.year}",
                    font_style="H6", bold=True,
                    size_hint_y=None, height=dp(50),
                    padding=[dp(4), dp(16), 0, 0],
                ))

                wk = MDBoxLayout(size_hint_y=None, height=dp(28))
                for d in ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]:
                    wk.add_widget(MDLabel(
                        text=d, halign="center", theme_text_color="Secondary",
                        font_style="Caption",
                    ))
                self.content.add_widget(wk)

            week_row = MDBoxLayout(size_hint_y=None, height=dp(60), spacing=dp(2))
            has_today_in_row = False

            if current == self.start_date and current.weekday() > 0:
                for _ in range(current.weekday()):
                    week_row.add_widget(MDBoxLayout(size_hint_x=1))

            while len(week_row.children) < 7 and current <= self.end_date:
                d_iso = current.isoformat()
                is_today = (current == today_d)
                if is_today:
                    has_today_in_row = True

                has_plan = (d_iso in self.occurrences_by_date) or (d_iso in self.reminders_by_date)
                cell = DayCell(
                    day=current.day,
                    has_tx=d_iso in dates_with_tx,
                    has_recurring=has_plan,
                    is_today=is_today,
                    is_selected=(current == self.selected_date),
                    on_pick=lambda dt=current: self._select_date(dt),
                    size_hint_y=None, height=dp(56),
                )
                self._day_cells[d_iso] = cell
                week_row.add_widget(cell, index=0)

                current += timedelta(days=1)

                if current.weekday() == 0 and current != self.start_date:
                    break

            while len(week_row.children) < 7:
                week_row.add_widget(MDBoxLayout(size_hint_x=1), index=0)

            self.content.add_widget(week_row)
            if has_today_in_row:
                self._today_widget = week_row
            self.content.add_widget(MDBoxLayout(size_hint_y=None, height=dp(4)))

    def _select_date(self, d):
        prev_iso = self.selected_date.isoformat() if self.selected_date else None
        self.selected_date = d
        new_iso = d.isoformat()

        if prev_iso and prev_iso != new_iso:
            self._set_cell_selected(prev_iso, False)
        self._set_cell_selected(new_iso, True)

        day_recs = self.occurrences_by_date.get(new_iso, [])
        rem_count = self.reminders_by_date.get(new_iso, 0)

        if day_recs or rem_count:
            self._open_day_actions_dialog(d, day_recs, rem_count)
        else:
            self._open_add_reminder_or_tx(d)

    def _open_add_reminder_or_tx(self, d):
        dlg = None

        def open_rem(*args):
            if dlg:
                dlg.dismiss()
            AddReminderDialog(initial_date=d.isoformat(), on_saved=self._notify_changed).open()

        def open_tx(*args):
            if dlg:
                dlg.dismiss()
            AddTransactionDialog(initial_date=d.isoformat(), on_saved=self._notify_changed).open()

        dlg = MDDialog(
            title=format_date_ru(d.isoformat()),
            text="Что добавить на этот день?",
            buttons=[
                MDFlatButton(text="Операция", on_release=open_tx),
                MDRaisedButton(text="Заметка", on_release=open_rem),
            ],
        )
        dlg.open()

    def _open_day_actions_dialog(self, d, day_recs, rem_count):
        lines = []
        if day_recs:
            lines.append("Регулярные платежи:")
            for rec in day_recs:
                name = rec["comment"] or BANK_NAMES.get(rec["bank"], rec["bank"])
                bank_label = BANK_NAMES.get(rec["bank"], rec["bank"])
                lines.append(f"• {name} ({bank_label}): {format_money(rec['amount'])}")
        if rem_count:
            lines.append(f"Заметок-напоминаний: {rem_count}")

        dlg = None

        def add_rem(*args):
            if dlg:
                dlg.dismiss()
            AddReminderDialog(initial_date=d.isoformat(), on_saved=self._notify_changed).open()

        def add_tx(*args):
            if dlg:
                dlg.dismiss()
            AddTransactionDialog(initial_date=d.isoformat(), on_saved=self._notify_changed).open()

        def run_first_rec(*args):
            first = day_recs[0]
            db.add_transaction(
                d.isoformat(), first["amount"], first["type"], first["bank"], first["comment"]
            )
            if dlg:
                dlg.dismiss()
            self._notify_changed()

        buttons = [
            MDFlatButton(text="Операция", on_release=add_tx),
            MDFlatButton(text="Заметка", on_release=add_rem),
        ]
        if day_recs:
            buttons.append(MDRaisedButton(text="Провести платёж", on_release=run_first_rec))

        dlg = MDDialog(
            title=format_date_ru(d.isoformat()),
            text="\n".join(lines),
            buttons=buttons,
        )
        dlg.open()

    def _open_add(self):
        self._open_add_reminder_or_tx(self.selected_date)
