from datetime import date, timedelta

MONTHS_GEN = ["января", "февраля", "марта", "апреля", "мая", "июня",
              "июля", "августа", "сентября", "октября", "ноября", "декабря"]
MONTHS_NOM = ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
              "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]
MONTHS_SHORT = ["Янв", "Фев", "Мар", "Апр", "Май", "Июн",
                "Июл", "Авг", "Сен", "Окт", "Ноя", "Дек"]
WEEKDAYS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]

BANK_NAMES = {"vtb": "ВТБ", "sber": "Сбер", "all": "Все"}
BANK_COLORS = {
    "vtb": (0.12, 0.36, 0.85, 1),
    "sber": (0.13, 0.65, 0.29, 1),
}
BANK_LETTERS = {
    "vtb": "В",
    "sber": "С",
}

CATEGORIES = [
    ("entertainment", "Развлечения", "gamepad-variant", (0.88, 0.32, 0.56, 1)),
    ("food", "Еда", "silverware-fork-knife", (0.64, 0.45, 0.92, 1)),
    ("household", "Быт", "home-outline", (0.95, 0.52, 0.20, 1)),
    ("subscriptions", "Подписки", "repeat", (0.20, 0.55, 0.98, 1)),
    ("gaming", "Игры", "controller-classic", (0.76, 0.26, 0.82, 1)),
    ("clothes", "Шмот", "tshirt-crew", (0.90, 0.28, 0.32, 1)),
    ("transport", "Транспорт", "car", (0.22, 0.72, 0.88, 1)),
    ("other", "Другое", "dots-horizontal", (0.52, 0.55, 0.62, 1)),
]

CATEGORY_MAP = {
    key: {"label": label, "icon": icon, "color": color}
    for key, label, icon, color in CATEGORIES
}


def format_date_ru(iso_str: str) -> str:
    d = date.fromisoformat(iso_str)
    today = date.today()
    if d == today:
        return "Сегодня"
    if d == today - timedelta(days=1):
        return "Вчера"

    wd = WEEKDAYS[d.weekday()]
    if d.year == today.year:
        return f"{d.day} {MONTHS_GEN[d.month - 1]}, {wd}"
    return f"{d.day} {MONTHS_GEN[d.month - 1]} {d.year}, {wd}"


def format_money(amount: float) -> str:
    a = abs(amount)
    if a == int(a):
        s = f"{int(a):,}".replace(",", " ")
    else:
        s = f"{a:,.2f}".replace(",", " ").replace(".", ",")
    return f"{s} ₽"