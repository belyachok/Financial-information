from kivy.metrics import dp
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.uix.boxlayout import MDBoxLayout
from models import format_money


class SummaryCards(MDBoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="horizontal", spacing=dp(10), **kw)

        self.exp_card, self.exp_label = self._create_card("Расходы")
        self.inc_card, self.inc_label = self._create_card("Доходы")

        self.add_widget(self.exp_card)
        self.add_widget(self.inc_card)

    def _create_card(self, title):
        card = MDCard(
            orientation="vertical", padding=dp(16), spacing=dp(8),
            radius=[16, 16, 16, 16], md_bg_color=(0.12, 0.12, 0.14, 1),
            elevation=0,
        )
        card.add_widget(MDLabel(
            text=title, font_style="Body2", theme_text_color="Secondary",
            size_hint_y=None, height=dp(20),
        ))
        value_label = MDLabel(
            text="0 ₽", font_style="H6", bold=True,
            size_hint_y=None, height=dp(30),
        )
        card.add_widget(value_label)
        return card, value_label

    def update(self, income, expense):
        self.exp_label.text = format_money(expense)
        self.inc_label.text = format_money(income)