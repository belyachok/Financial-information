from datetime import date
from kivy.metrics import dp
from kivymd.uix.dialog import MDDialog
from kivymd.uix.textfield import MDTextField
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDFlatButton, MDRaisedButton, MDIconButton
from kivymd.uix.pickers import MDDatePicker

import database as db
from models import format_date_ru
from widgets.chip import Chip


class AddReminderDialog:
    def __init__(self, initial_date=None, on_saved=None):
        self.selected_date = initial_date or date.today().isoformat()
        self.on_saved = on_saved
        self._type = "expense"
        self._bank = "vtb"
        self.dialog = None

    def open(self):
        content = MDBoxLayout(
            orientation="vertical", spacing=dp(8),
            padding=dp(8), size_hint_y=None, height=dp(370),
        )

        date_row = MDBoxLayout(size_hint_y=None, height=dp(38), spacing=dp(4))
        self.date_label = MDLabel(
            text="Дата: " + format_date_ru(self.selected_date),
            font_style="Body2", bold=True,
        )
        date_btn = MDIconButton(icon="calendar-edit", on_release=self._show_date_picker)
        date_row.add_widget(self.date_label)
        date_row.add_widget(date_btn)
        content.add_widget(date_row)

        self.amount_field = MDTextField(hint_text="Плановая сумма, ₽", input_filter="float")
        self.comment_field = MDTextField(hint_text="Что нужно сделать / потратить (комментарий)")
        content.add_widget(self.amount_field)
        content.add_widget(self.comment_field)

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
            title="Заметка-напоминание",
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
        self.date_label.text = "Дата: " + format_date_ru(self.selected_date)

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
            if amount < 0:
                return
        except ValueError:
            return

        db.add_reminder(
            due_date=self.selected_date,
            amount=amount,
            ttype=self._type,
            bank=self._bank,
            comment=self.comment_field.text.strip(),
        )
        self.dialog.dismiss()
        if self.on_saved:
            self.on_saved()