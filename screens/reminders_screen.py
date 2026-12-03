from datetime import date
from kivy.metrics import dp
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.button import MDFloatingActionButton, MDIconButton, MDFlatButton, MDRaisedButton
from kivymd.uix.dialog import MDDialog
from kivymd.uix.textfield import MDTextField

import database as db
from models import format_money, format_date_ru, BANK_NAMES
from widgets.bank_icon import BankIcon
from widgets.add_reminder_dialog import AddReminderDialog
from kivy.clock import Clock


class RemindersScreen(MDScreen):
    def __init__(self, on_menu_open=None, on_data_changed=None, **kw):
        super().__init__(**kw)
        self.on_menu_open = on_menu_open
        self.on_data_changed = on_data_changed

        root = MDBoxLayout(orientation="vertical")
        root.add_widget(MDTopAppBar(
            title="Напоминания",
            elevation=0,
            left_action_items=[["menu", lambda *a: self._trigger_menu()]],
        ))

        scroll = MDScrollView()
        self.list_box = MDBoxLayout(
            orientation="vertical", size_hint_y=None,
            spacing=dp(10), padding=[dp(14), dp(12), dp(14), dp(84)],
        )
        self.list_box.bind(minimum_height=self.list_box.setter("height"))
        scroll.add_widget(self.list_box)
        root.add_widget(scroll)
        self.add_widget(root)

        self.fab = MDFloatingActionButton(
            icon="plus", pos_hint={"right": 0.95, "y": 0.1},
        )
        self.fab.bind(on_release=lambda *a: self._open_add())
        self.add_widget(self.fab)

        self.refresh()

    def _trigger_menu(self):
        if self.on_menu_open:
            self.on_menu_open()

    def _open_add(self):
        AddReminderDialog(
            initial_date=date.today().isoformat(),
            on_saved=self._after_change,
        ).open()

    def _after_change(self):
        self.refresh()
        if self.on_data_changed:
            Clock.schedule_once(lambda *a: self.on_data_changed(), 0)

    def _confirm_exact(self, rem):
        db.resolve_reminder_done(rem["id"], rem["amount"], create_tx=True)
        self._after_change()

    def _open_custom_amount_dialog(self, rem):
        base_amt = rem["amount"]
        default_str = str(int(base_amt)) if float(base_amt).is_integer() else str(base_amt)
        field = MDTextField(text=default_str, hint_text="Фактическая сумма, ₽", input_filter="float")
        dlg = None

        def save_custom(*args):
            try:
                val = float(field.text.replace(",", ".").strip())
                if val <= 0:
                    return
            except ValueError:
                return
            db.resolve_reminder_done(rem["id"], val, create_tx=True)
            if dlg:
                dlg.dismiss()
            self._after_change()

        dlg = MDDialog(
            title="Другая сумма",
            type="custom",
            content_cls=field,
            buttons=[
                MDFlatButton(text="Отмена", on_release=lambda *a: dlg.dismiss()),
                MDRaisedButton(text="Записать", on_release=save_custom),
            ],
        )
        dlg.open()

    def _skip_reminder(self, rem):
        db.resolve_reminder_skipped(rem["id"])
        self._after_change()

    def _delete_reminder(self, rem_id):
        db.delete_reminder(rem_id)
        self._after_change()

    def check_past_due_prompt(self):
        """Показывает оповещение/диалог по заметкам, дата которых уже прошла."""
        past = db.get_past_due_reminders()
        if not past:
            return
        rem = past[0]
        title_txt = rem["comment"] or "Заметка"
        bank_label = BANK_NAMES.get(rem["bank"], rem["bank"])
        text = (
            f"Дата прошла: {format_date_ru(rem['due_date'])}\n"
            f"План ({bank_label}): {title_txt} — {format_money(rem['amount'])}\n\n"
            f"Потратил / выполнил?"
        )
        dlg = None

        def on_yes(*args):
            if dlg:
                dlg.dismiss()
            self._confirm_exact(rem)

        def on_other(*args):
            if dlg:
                dlg.dismiss()
            self._open_custom_amount_dialog(rem)

        def on_no(*args):
            if dlg:
                dlg.dismiss()
            self._skip_reminder(rem)

        dlg = MDDialog(
            title="Проверка заметки",
            text=text,
            buttons=[
                MDFlatButton(text="Нет", on_release=on_no),
                MDFlatButton(text="Другая сумма", on_release=on_other),
                MDRaisedButton(text="Да", on_release=on_yes),
            ],
        )
        dlg.open()

    def refresh(self):
        self.list_box.clear_widgets()
        items = db.get_reminders(include_resolved=True)

        if not items:
            self.list_box.add_widget(MDLabel(
                text="Заметок и напоминаний пока нет.\nНажми + или выбери день в календаре.",
                halign="center", theme_text_color="Secondary",
                size_hint_y=None, height=dp(140),
            ))
            return

        today_iso = date.today().isoformat()

        for rem in items:
            is_overdue = rem["status"] == "pending" and rem["due_date"] < today_iso
            bg = (0.22, 0.14, 0.14, 1) if is_overdue else (0.12, 0.12, 0.14, 1)
            if rem["status"] != "pending":
                bg = (0.09, 0.09, 0.11, 1)

            card = MDCard(
                orientation="vertical",
                size_hint_y=None,
                height=dp(106) if rem["status"] == "pending" else dp(76),
                padding=[dp(12), dp(8)], spacing=dp(6),
                radius=[14, 14, 14, 14],
                md_bg_color=bg,
                elevation=0,
            )

            top_row = MDBoxLayout(orientation="horizontal", spacing=dp(10), size_hint_y=None, height=dp(46))
            top_row.add_widget(BankIcon(rem["bank"], size=dp(38)))

            info = MDBoxLayout(orientation="vertical", spacing=dp(2), pos_hint={"center_y": 0.5})
            title = rem["comment"] or "Заметка"
            status_suffix = ""
            if is_overdue:
                status_suffix = " • просрочено"
            elif rem["status"] == "done":
                status_suffix = " • выполнено"
            elif rem["status"] == "skipped":
                status_suffix = " • нет"

            sub = f"{format_date_ru(rem['due_date'])}{status_suffix}"
            info.add_widget(MDLabel(
                text=title, font_style="Body1", bold=True,
                shorten=True, shorten_from="right",
                size_hint_y=None, height=dp(22),
            ))
            info.add_widget(MDLabel(
                text=sub, font_style="Caption", theme_text_color="Secondary",
                size_hint_y=None, height=dp(18),
            ))
            top_row.add_widget(info)

            shown_amt = rem["actual_amount"] if rem["status"] == "done" and rem["actual_amount"] is not None else rem["amount"]
            top_row.add_widget(MDLabel(
                text=format_money(shown_amt),
                bold=True, halign="right", valign="middle",
                size_hint_x=None, width=dp(96),
            ))

            del_btn = MDIconButton(
                icon="trash-can-outline",
                theme_icon_color="Custom",
                icon_color=(0.9, 0.4, 0.4, 1),
                size_hint=(None, None), size=(dp(34), dp(34)),
                pos_hint={"center_y": 0.5},
                on_release=lambda inst, rid=rem["id"]: self._delete_reminder(rid),
            )
            top_row.add_widget(del_btn)
            card.add_widget(top_row)

            if rem["status"] == "pending":
                act_row = MDBoxLayout(orientation="horizontal", spacing=dp(6), size_hint_y=None, height=dp(34))
                act_row.add_widget(MDRaisedButton(
                    text="Да", size_hint_x=1,
                    on_release=lambda inst, r=rem: self._confirm_exact(r),
                ))
                act_row.add_widget(MDFlatButton(
                    text="Другая сумма", size_hint_x=1,
                    on_release=lambda inst, r=rem: self._open_custom_amount_dialog(r),
                ))
                act_row.add_widget(MDFlatButton(
                    text="Нет", size_hint_x=1,
                    on_release=lambda inst, r=rem: self._skip_reminder(r),
                ))
                card.add_widget(act_row)

            self.list_box.add_widget(card)