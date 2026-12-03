from kivy.metrics import dp
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.button import MDFloatingActionButton
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.label import MDLabel
from kivymd.uix.textfield import MDTextField

import database as db
from models import format_date_ru
from widgets.summary_cards import SummaryCards
from widgets.transaction_item import TransactionItem
from widgets.chip import Chip
from widgets.pill_button import PillButton
from widgets.add_transaction_dialog import AddTransactionDialog


class WalletScreen(MDScreen):
    def __init__(self, on_menu_open=None, on_alice_event=None, **kw):
        super().__init__(**kw)
        self.on_menu_open = on_menu_open
        self.on_alice_event = on_alice_event
        self.bank_filter = "all"
        self.period_filter = "all"
        self.tx_filter = "all"
        self.search_query = ""
        self._initialized = False

        root = MDBoxLayout(orientation="vertical")

        root.add_widget(MDTopAppBar(
            title="Операции",
            elevation=0,
            left_action_items=[["menu", lambda *a: self._trigger_menu()]],
        ))

        self.summary_cards = SummaryCards(size_hint_y=None, height=dp(90))
        summary_wrap = MDBoxLayout(
            size_hint_y=None, height=dp(106),
            padding=[dp(14), dp(8), dp(14), dp(8)],
        )
        summary_wrap.add_widget(self.summary_cards)
        root.add_widget(summary_wrap)

        self.search_field = MDTextField(
            hint_text="Поиск по комментарию или сумме...",
            size_hint_y=None, height=dp(44),
            padding=[dp(14), 0],
        )
        self.search_field.bind(text=self._on_search_text)
        search_wrap = MDBoxLayout(
            size_hint_y=None, height=dp(52),
            padding=[dp(14), 0, dp(14), dp(6)],
        )
        search_wrap.add_widget(self.search_field)
        root.add_widget(search_wrap)

        filter_scroll = MDScrollView(
            size_hint_y=None, height=dp(54),
            do_scroll_x=True, do_scroll_y=False,
        )
        filter_row = MDBoxLayout(
            size_hint_x=None, spacing=dp(8),
            padding=[dp(14), dp(6), dp(14), dp(6)],
        )
        filter_row.bind(minimum_width=filter_row.setter("width"))

        self.period_btn = PillButton(text="Всё время", icon="calendar", on_release=self._open_period_menu)
        filter_row.add_widget(self.period_btn)

        self.bank_chips = {}
        for key, label in [("all", "Все счета"), ("vtb", "ВТБ"), ("sber", "Сбер")]:
            chip = Chip(
                text=label, key=key, on_pick=self._set_bank,
                active=(key == self.bank_filter), size_hint_x=None, width=dp(90),
            )
            self.bank_chips[key] = chip
            filter_row.add_widget(chip)

        self.tx_chips = {}
        for key, label in [("all", "Все"), ("no_transfers", "Без переводов"), ("transfers", "Переводы")]:
            chip = Chip(
                text=label, key=key, on_pick=self._set_tx_filter,
                active=(key == self.tx_filter), size_hint_x=None, width=dp(110),
            )
            self.tx_chips[key] = chip
            filter_row.add_widget(chip)

        filter_scroll.add_widget(filter_row)
        root.add_widget(filter_scroll)

        self.period_menu = MDDropdownMenu(
            items=[
                {"viewclass": "OneLineListItem", "text": "Неделя", "on_release": lambda x="week": self._set_period(x)},
                {"viewclass": "OneLineListItem", "text": "Месяц", "on_release": lambda x="month": self._set_period(x)},
                {"viewclass": "OneLineListItem", "text": "Год", "on_release": lambda x="year": self._set_period(x)},
                {"viewclass": "OneLineListItem", "text": "Всё время", "on_release": lambda x="all": self._set_period(x)},
            ],
            width_mult=3,
        )

        scroll = MDScrollView()
        self.tx_list = MDBoxLayout(
            orientation="vertical", size_hint_y=None, spacing=dp(2),
            padding=[0, 0, 0, dp(84)],
        )
        self.tx_list.bind(minimum_height=self.tx_list.setter("height"))
        scroll.add_widget(self.tx_list)
        root.add_widget(scroll)

        self.add_widget(root)

        self.fab = MDFloatingActionButton(
            icon="plus", pos_hint={"right": 0.95, "y": 0.1},
        )
        self.fab.bind(on_release=lambda *a: self._open_add())
        self.add_widget(self.fab)

        self.refresh()
        self._initialized = True

    def _trigger_menu(self):
        if self.on_menu_open:
            self.on_menu_open()

    def _emit_alice_filter(self):
        if self._initialized and self.on_alice_event:
            self.on_alice_event("filter_changed")

    def _on_search_text(self, instance, value):
        self.search_query = value.strip()
        self.refresh()

    def _open_period_menu(self, instance):
        self.period_menu.caller = instance
        self.period_menu.open()

    def _set_period(self, key):
        self.period_filter = key
        labels = {"week": "Неделя", "month": "Месяц", "year": "Год", "all": "Всё время"}
        self.period_btn.label.text = labels[key]
        self.period_menu.dismiss()
        self.refresh()
        self._emit_alice_filter()

    def _set_bank(self, key):
        self.bank_filter = key
        for k, c in self.bank_chips.items():
            c.set_active(k == key)
        self.refresh()
        self._emit_alice_filter()

    def _set_tx_filter(self, key):
        self.tx_filter = key
        for k, c in self.tx_chips.items():
            c.set_active(k == key)
        self.refresh()
        self._emit_alice_filter()

    def refresh(self):
        income, expense, _ = db.get_balance(self.bank_filter, self.period_filter)
        self.summary_cards.update(income, expense)

        grouped = db.get_transactions_grouped(
            self.bank_filter, self.period_filter, self.tx_filter, self.search_query
        )
        self.tx_list.clear_widgets()

        if not grouped:
            self.tx_list.add_widget(MDLabel(
                text="Операций за выбранный период нет.\nНажми + чтобы добавить первую.",
                halign="center", theme_text_color="Secondary",
                size_hint_y=None, height=dp(140),
            ))
            return

        for d_str, txs in grouped.items():
            latest_time = next((t.get("created_time") for t in txs if t.get("created_time")), "")
            date_heading = f"{format_date_ru(d_str)} • {latest_time}" if latest_time else format_date_ru(d_str)

            self.tx_list.add_widget(MDLabel(
                text=date_heading,
                bold=True, font_style="Subtitle2",
                theme_text_color="Secondary",
                size_hint_y=None, height=dp(32),
                padding=[dp(16), dp(8), 0, 0],
            ))
            for tx in txs:
                self.tx_list.add_widget(TransactionItem(tx, on_click=self._open_edit))

    def _open_add(self):
        AddTransactionDialog(
            on_saved=self.refresh,
            on_alice_event=self.on_alice_event,
        ).open()

    def _open_edit(self, tx):
        AddTransactionDialog(
            tx=tx,
            on_saved=self.refresh,
            on_alice_event=self.on_alice_event,
        ).open()