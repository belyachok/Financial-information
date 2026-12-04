from datetime import date
from kivy.metrics import dp
from kivy.clock import Clock
from kivymd.app import MDApp
from kivymd.uix.dialog import MDDialog
from kivymd.uix.textfield import MDTextField
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.gridlayout import MDGridLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDFlatButton, MDRaisedButton, MDIconButton
from kivymd.uix.pickers import MDDatePicker

import database as db
from models import format_date_ru, CATEGORIES
from widgets.chip import Chip
from widgets.category_circle import CategoryCircle
from kivy.core.window import Window

CATEGORY_TO_ALICE_EVENT = {
    "gaming": "cat_gaming",
    "clothes": "cat_clothes",
    "entertainment": "cat_entertainment",
}

CAT_GRID_HEIGHT = dp(176)
CAT_LABEL_HEIGHT = dp(20)
BASE_CONTENT_HEIGHT = dp(325)

class AddTransactionDialog:
    def __init__(self, initial_date=None, on_saved=None, tx=None, on_alice_event=None):
        self.tx = tx
        self.is_edit = tx is not None
        base_date = tx["date"] if self.is_edit else (initial_date or date.today().isoformat())
        self.selected_date = base_date
        self.on_saved = on_saved
        self.on_alice_event = on_alice_event
        self._type = tx["type"] if self.is_edit else "income"
        self._bank = tx["bank"] if self.is_edit else "vtb"
        self._category = tx.get("category", "other") if self.is_edit else "other"
        self.dialog = None

        content = MDBoxLayout(
            orientation="vertical", spacing=dp(8),
            padding=dp(6), size_hint_y=None, height=dp(320),
        )

        date_row = MDBoxLayout(size_hint_y=None, height=dp(36), spacing=dp(4))
        self.date_label = MDLabel(
            text="Дата: " + format_date_ru(self.selected_date),
            font_style="Body2", bold=True,
        )
        date_btn = MDIconButton(icon="calendar-edit", on_release=self._show_date_picker)
        date_row.add_widget(self.date_label)
        date_row.add_widget(date_btn)
        content.add_widget(date_row)

        initial_amount = ""
        if self.is_edit:
            amt = self.tx["amount"]
            initial_amount = str(int(amt)) if float(amt).is_integer() else str(amt)

        self.amount_field = MDTextField(
            text=initial_amount,
            hint_text="Сумма, ₽",
            input_filter="float",
        )
        hint = "Кому (например: Ивану)" if self._type == "transfer" else "Комментарий (что/откуда/почему)"
        self.comment_field = MDTextField(
            text=self.tx.get("comment", "") if self.is_edit else "",
            hint_text=hint,
        )
        content.add_widget(self.amount_field)
        content.add_widget(self.comment_field)

        content.add_widget(MDLabel(
            text="Тип", font_style="Caption", theme_text_color="Secondary",
            size_hint_y=None, height=dp(16),
        ))
        type_row = MDBoxLayout(spacing=dp(6), size_hint_y=None, height=dp(36))
        self.type_chips = {}
        for key, label in [("expense", "Расход"), ("income", "Доход"), ("transfer", "Перевод")]:
            chip = Chip(
                text=label, key=key, on_pick=self._pick_type,
                active=(key == self._type), size_hint_x=1,
            )
            self.type_chips[key] = chip
            type_row.add_widget(chip)
        content.add_widget(type_row)

        show_cats = (self._type == "expense")
        self.cat_label = MDLabel(
            text="Категория", font_style="Caption", theme_text_color="Secondary",
            size_hint_y=None, height=dp(16) if show_cats else 0,
            opacity=1 if show_cats else 0,
        )
        content.add_widget(self.cat_label)

        self.cat_grid = MDGridLayout(
            cols=4, spacing=dp(4), size_hint_y=None,
            height=dp(154) if show_cats else 0,
            opacity=1 if show_cats else 0,
        )
        self.cat_circles = {}
        for key, label, icon, color in CATEGORIES:
            c_widget = CategoryCircle(
                key=key,
                label=label,
                icon=icon,
                color=color,
                on_pick=self._pick_category,
                active=(key == self._category),
            )
            self.cat_circles[key] = c_widget
            self.cat_grid.add_widget(c_widget)
        content.add_widget(self.cat_grid)

        content.add_widget(MDLabel(
            text="Банк", font_style="Caption", theme_text_color="Secondary",
            size_hint_y=None, height=dp(16),
        ))
        bank_row = MDBoxLayout(spacing=dp(8), size_hint_y=None, height=dp(36))
        self.bank_chips = {}
        for key, label in [("vtb", "ВТБ"), ("sber", "Сбер")]:
            chip = Chip(
                text=label, key=key, on_pick=self._pick_bank,
                active=(key == self._bank), size_hint_x=1,
            )
            self.bank_chips[key] = chip
            bank_row.add_widget(chip)
        content.add_widget(bank_row)

        buttons = []
        if self.is_edit:
            buttons.append(MDFlatButton(
                text="Удалить",
                theme_text_color="Custom",
                text_color=(1, 0.35, 0.35, 1),
                on_release=self._delete,
            ))
        buttons.append(MDFlatButton(text="Отмена", on_release=lambda *a: self.dialog.dismiss()))
        buttons.append(MDRaisedButton(text="Сохранить", on_release=self._save))

        self.dialog = MDDialog(
            title="Новая операция",
            type="custom",
            content_cls=content,
            buttons=buttons,
        )
        self.content_layout = content
        self._type_row = type_row
        self._cat_widgets = [w for w in (self.cat_label, self.cat_grid) if w is not None]
        self._sync_category_visibility()
        self.dialog.open()

    CAT_EXPANDED_HEIGHT = dp(178)

    def _sync_category_visibility(self):
        show_cats = (self._type == "expense")
        if not getattr(self, "content_layout", None):
            return

        for w in getattr(self, "_cat_widgets", []):
            if w.parent is self.content_layout:
                self.content_layout.remove_widget(w)

        if show_cats and getattr(self, "_type_row", None) in self.content_layout.children:
            # В вертикальном BoxLayout children идут снизу вверх:
            # индекс перед _type_row — это позиция ровно под блоком "Тип"
            insert_idx = self.content_layout.children.index(self._type_row)
            for w in reversed(getattr(self, "_cat_widgets", [])):
                w.opacity = 1
                w.disabled = False
                w.size_hint_y = None
                w.height = dp(16) if w is self.cat_label else dp(154)
                self.content_layout.add_widget(w, index=insert_idx)

        content_h = dp(500) if show_cats else dp(320)
        self.content_layout.size_hint_y = None
        self.content_layout.height = content_h

        if getattr(self, "dialog", None) is not None:
            def _apply_dialog_size(*_dt):
                if not self.dialog:
                    return
                self.dialog.size_hint_y = None
                self.dialog.height = min(Window.height * 0.92, content_h + dp(135))
                if hasattr(self.dialog, "_spacer_top"):
                    self.dialog._spacer_top.height = 0
                self.content_layout.do_layout()

            Clock.schedule_once(_apply_dialog_size, 0)

    def _show_date_picker(self, *args):
        d = date.fromisoformat(self.selected_date)
        picker = MDDatePicker(year=d.year, month=d.month, day=d.day)
        picker.bind(on_save=self._on_date_save)
        picker.open()

    def _on_date_save(self, instance, value, date_range):
        self.selected_date = value.isoformat()
        self.date_label.text = "Дата: " + format_date_ru(self.selected_date)

    def _pick_category(self, key):
        self._category = key
        for k, w in self.cat_circles.items():
            w.set_active(k == key)

        ev = CATEGORY_TO_ALICE_EVENT.get(key)
        if ev and self.on_alice_event:
            self.on_alice_event(ev)

    def _pick_type(self, key):
        self._type = key
        for k, chip in self.type_chips.items():
            chip.active = (k == key)
        if hasattr(self, "comment_field") and self.comment_field is not None:
            self.comment_field.hint_text = "Кому (например: Ивану)" if self._type == "transfer" else "Комментарий (что/откуда/почему)"
        self._sync_category_visibility()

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

        comment = self.comment_field.text.strip()
        final_category = self._category if self._type == "expense" else "other"

        if self.is_edit:
            db.update_transaction(
                self.tx["id"], self.selected_date, amount, self._type, self._bank, comment, final_category
            )
        else:
            db.add_transaction(
                self.selected_date, amount, self._type, self._bank, comment, final_category
            )
            if self._type in ("income", "expense"):
                app = MDApp.get_running_app()
                if app and hasattr(app, "play_operation_sound"):
                    _, _, current_balance = db.get_balance("all", "all")
                    app.play_operation_sound(
                        amount=amount,
                        tx_type=self._type,
                        balance=current_balance,
                    )

            if self._type == "income" and self.on_alice_event:
                app = MDApp.get_running_app()
                if app and hasattr(app, "op_sounds"):
                    app.op_sounds.enqueue_after_current_sound(
                        lambda: self.on_alice_event("expense_added"),
                        fallback_delay=1.5,
                    )
                else:
                    self.on_alice_event("expense_added")

        self.dialog.dismiss()
        if self.on_saved:
            self.on_saved()

    def _delete(self, *a):
        if self.is_edit:
            db.delete_transaction(self.tx["id"])
        self.dialog.dismiss()
        if self.on_saved:
            self.on_saved()