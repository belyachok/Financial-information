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
from kivymd.uix.selectioncontrol import MDSwitch
from kivymd.uix.pickers import MDDatePicker

import database as db
from models import format_money, format_date_ru, BANK_NAMES
from widgets.bank_icon import BankIcon
from widgets.chip import Chip

FREQ_LABELS = {
    "daily": "Каждый день",
    "weekly": "Раз в неделю",
    "monthly": "Раз в месяц",
}


class AddRecurringDialog:
    def __init__(self, initial_date=None, on_saved=None):
        self.selected_date = initial_date or date.today().isoformat()
        self.on_saved = on_saved
        self._type = "expense"
        self._bank = "vtb"
        self._freq = "monthly"
        self.dialog = None

    def open(self):
        content = MDBoxLayout(
            orientation="vertical", spacing=dp(8),
            padding=dp(8), size_hint_y=None, height=dp(420),
        )

        date_row = MDBoxLayout(size_hint_y=None, height=dp(38), spacing=dp(4))
        self.date_label = MDLabel(
            text="Старт: " + format_date_ru(self.selected_date),
            font_style="Body2", bold=True,
        )
        date_btn = MDIconButton(icon="calendar-edit", on_release=self._show_date_picker)
        date_row.add_widget(self.date_label)
        date_row.add_widget(date_btn)
        content.add_widget(date_row)

        self.amount_field = MDTextField(hint_text="Сумма, ₽", input_filter="float")
        self.comment_field = MDTextField(hint_text="Название (например: Подписка / Аренда)")
        content.add_widget(self.amount_field)
        content.add_widget(self.comment_field)

        content.add_widget(MDLabel(
            text="Периодичность", font_style="Caption", theme_text_color="Secondary",
            size_hint_y=None, height=dp(18),
        ))
        freq_row = MDBoxLayout(spacing=dp(6), size_hint_y=None, height=dp(38))
        self.freq_chips = {}
        for key, label in [("daily", "День"), ("weekly", "Неделя"), ("monthly", "Месяц")]:
            chip = Chip(
                text=label, key=key, on_pick=self._pick_freq,
                active=(key == self._freq), size_hint_x=1,
            )
            self.freq_chips[key] = chip
            freq_row.add_widget(chip)
        content.add_widget(freq_row)

        content.add_widget(MDLabel(
            text="Тип", font_style="Caption", theme_text_color="Secondary",
            size_hint_y=None, height=dp(18),
        ))
        type_row = MDBoxLayout(spacing=dp(6), size_hint_y=None, height=dp(38))
        self.type_chips = {}
        for key, label in [("expense", "Расход"), ("income", "Доход"), ("transfer", "Перевод")]:
            chip = Chip(
                text=label, key=key, on_pick=self._pick_type,
                active=(key == self._type), size_hint_x=1,
            )
            self.type_chips[key] = chip
            type_row.add_widget(chip)
        content.add_widget(type_row)

        content.add_widget(MDLabel(
            text="Банк", font_style="Caption", theme_text_color="Secondary",
            size_hint_y=None, height=dp(18),
        ))
        bank_row = MDBoxLayout(spacing=dp(8), size_hint_y=None, height=dp(38))
        self.bank_chips = {}
        for key, label in [("vtb", "ВТБ"), ("sber", "Сбер")]:
            chip = Chip(
                text=label, key=key, on_pick=self._pick_bank,
                active=(key == self._bank), size_hint_x=1,
            )
            self.bank_chips[key] = chip
            bank_row.add_widget(chip)
        content.add_widget(bank_row)

        self.dialog = MDDialog(
            title="Новый регулярный платёж",
            type="custom",
            content_cls=content,
            buttons=[
                MDFlatButton(text="Отмена", on_release=lambda *a: self.dialog.dismiss()),
                MDRaisedButton(text="Сохранить", on_release=self._save),
            ],
        )
        self.dialog.open()

    def _show_date_picker(self, *args):
        d = date.fromisoformat(self.selected_date)
        picker = MDDatePicker(year=d.year, month=d.month, day=d.day)
        picker.bind(on_save=self._on_date_save)
        picker.open()

    def _on_date_save(self, instance, value, date_range):
        self.selected_date = value.isoformat()
        self.date_label.text = "Старт: " + format_date_ru(self.selected_date)

    def _pick_freq(self, key):
        self._freq = key
        for k, c in self.freq_chips.items():
            c.set_active(k == key)

    def _pick_type(self, key):
        self._type = key
        for k, c in self.type_chips.items():
            c.set_active(k == key)

    def _pick_bank(self, key):
        self._bank = key
        for k, c in self.bank_chips.items():
            c.set_active(k == key)

    def _save(self, *a):
        try:
            amount = float(self.amount_field.text.replace(",", ".").strip())
            if amount <= 0:
                return
        except ValueError:
            return

        db.add_recurring_payment(
            start_date=self.selected_date,
            amount=amount,
            ttype=self._type,
            bank=self._bank,
            comment=self.comment_field.text.strip(),
            frequency=self._freq,
        )
        self.dialog.dismiss()
        if self.on_saved:
            self.on_saved()


class RecurringScreen(MDScreen):
    def __init__(self, on_menu_open=None, **kw):
        super().__init__(**kw)
        self.on_menu_open = on_menu_open

        root = MDBoxLayout(orientation="vertical")
        root.add_widget(MDTopAppBar(
            title="Регулярные платежи",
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
        AddRecurringDialog(on_saved=self.refresh).open()

    def _on_toggle(self, rec_id, active):
        db.toggle_recurring_payment(rec_id, active)
        self.refresh()

    def _on_delete(self, rec_id):
        db.delete_recurring_payment(rec_id)
        self.refresh()

    def refresh(self):
        self.list_box.clear_widgets()
        items = db.get_recurring_payments(only_active=False)

        if not items:
            self.list_box.add_widget(MDLabel(
                text="Регулярных платежей пока нет.\nНажми + чтобы добавить подписку или платёж.",
                halign="center", theme_text_color="Secondary",
                size_hint_y=None, height=dp(140),
            ))
            return

        for rec in items:
            card = MDCard(
                orientation="horizontal",
                size_hint_y=None, height=dp(78),
                padding=[dp(12), dp(8)], spacing=dp(10),
                radius=[14, 14, 14, 14],
                md_bg_color=(0.12, 0.12, 0.14, 1) if rec["active"] else (0.09, 0.09, 0.11, 1),
                elevation=0,
            )
            card.add_widget(BankIcon(rec["bank"], size=dp(40)))

            info = MDBoxLayout(orientation="vertical", spacing=dp(2), pos_hint={"center_y": 0.5})
            title = rec["comment"] or BANK_NAMES.get(rec["bank"], rec["bank"])
            freq_text = FREQ_LABELS.get(rec["frequency"], rec["frequency"])
            subtitle = f"{freq_text} • с {format_date_ru(rec['start_date'])}"

            info.add_widget(MDLabel(
                text=title, font_style="Body1", bold=True,
                shorten=True, shorten_from="right",
                size_hint_y=None, height=dp(22),
            ))
            info.add_widget(MDLabel(
                text=subtitle, font_style="Caption", theme_text_color="Secondary",
                size_hint_y=None, height=dp(18),
            ))
            card.add_widget(info)

            card.add_widget(MDLabel(
                text=format_money(rec["amount"]),
                bold=True, halign="right", valign="middle",
                size_hint_x=None, width=dp(96),
            ))

            sw = MDSwitch(
                active=rec["active"],
                size_hint=(None, None), size=(dp(44), dp(32)),
                pos_hint={"center_y": 0.5},
            )
            sw.bind(active=lambda inst, val, rid=rec["id"]: self._on_toggle(rid, val))
            card.add_widget(sw)

            del_btn = MDIconButton(
                icon="trash-can-outline",
                theme_icon_color="Custom",
                icon_color=(0.9, 0.4, 0.4, 1),
                size_hint=(None, None), size=(dp(36), dp(36)),
                pos_hint={"center_y": 0.5},
                on_release=lambda inst, rid=rec["id"]: self._on_delete(rid),
            )
            card.add_widget(del_btn)

            self.list_box.add_widget(card)