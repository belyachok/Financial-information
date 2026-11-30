from kivy.metrics import dp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from models import format_money, BANK_NAMES, CATEGORY_MAP
from widgets.bank_icon import BankIcon


class TransactionItem(MDBoxLayout):
    def __init__(self, tx, on_click=None, **kw):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(64),
            padding=[dp(16), dp(8)], spacing=dp(12),
            **kw,
        )
        self.tx = tx
        self.on_click = on_click
        self.add_widget(BankIcon(tx["bank"], size=dp(44)))

        mid = MDBoxLayout(orientation="vertical", spacing=dp(2), pos_hint={"center_y": 0.5})
        cat_info = CATEGORY_MAP.get(tx.get("category", "other"), CATEGORY_MAP["other"])

        if tx["type"] == "transfer":
            title = tx["comment"] or "Перевод"
            subtitle = f"Перевод • {cat_info['label']}"
        else:
            title = tx["comment"] or BANK_NAMES[tx["bank"]]
            base_kind = "Покупка" if tx["type"] == "expense" else "Пополнение"
            subtitle = f"{base_kind} • {cat_info['label']}"

        mid.add_widget(MDLabel(
            text=title,
            font_style="Body1", bold=True, shorten=True, shorten_from="right",
            size_hint_y=None, height=dp(22),
        ))

        if subtitle:
            mid.add_widget(MDLabel(
                text=subtitle,
                font_style="Caption",
                theme_text_color="Secondary",
                size_hint_y=None, height=dp(18),
            ))

        self.add_widget(mid)

        if tx["type"] == "income":
            color = (0.4, 0.9, 0.5, 1)
        elif tx["type"] == "transfer":
            color = (0.8, 0.8, 0.8, 1)
        else:
            color = (1, 1, 1, 1)

        self.add_widget(MDLabel(
            text=format_money(tx["amount"]),
            bold=True, halign="right", valign="middle",
            theme_text_color="Custom", text_color=color,
            size_hint_x=None, width=dp(120),
        ))

    def on_touch_up(self, touch):
        if self.collide_point(*touch.pos) and self.on_click:
            self.on_click(self.tx)
            return True
        return super().on_touch_up(touch)