from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton


def main_menu_keyboard(is_admin: bool = False):
    """Главное меню"""
    buttons = [
        [KeyboardButton(text="🛍 Каталог")],
        [KeyboardButton(text="📦 Мои покупки")],
        [KeyboardButton(text="ℹ️ Информация")]
    ]
    
    if is_admin:
        buttons.append([KeyboardButton(text="👨‍💼 Админ-панель")])
    
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)


def admin_menu_keyboard():
    """Меню администратора"""
    buttons = [
        [InlineKeyboardButton(text="📊 Dashboard", callback_data="admin_dashboard")],
        [InlineKeyboardButton(text="📁 Категории", callback_data="admin_categories")],
        [InlineKeyboardButton(text="📦 Товары", callback_data="admin_products")],
        [InlineKeyboardButton(text="👥 Пользователи", callback_data="admin_users")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def categories_keyboard(categories):
    """Клавиатура с категориями"""
    buttons = []
    for category in categories:
        buttons.append([InlineKeyboardButton(
            text=category['name'],
            callback_data=f"category_{category['id']}"
        )])
    buttons.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def products_keyboard(products, category_id):
    """Клавиатура с товарами"""
    buttons = []
    for product in products:
        buttons.append([InlineKeyboardButton(
            text=f"{product['name']} - {product['price']}₽",
            callback_data=f"product_{product['id']}"
        )])
    buttons.append([InlineKeyboardButton(text="🔙 К категориям", callback_data="back_to_categories")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def product_detail_keyboard(product_id, category_id):
    """Клавиатура товара"""
    buttons = [
        [InlineKeyboardButton(text="💳 Купить", callback_data=f"buy_{product_id}")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data=f"category_{category_id}")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def payment_method_keyboard(product_id):
    """Выбор способа оплаты"""
    buttons = [
        [InlineKeyboardButton(text="💎 CryptoBot", callback_data=f"pay_crypto_{product_id}")],
        [InlineKeyboardButton(text="💸 Send", callback_data=f"pay_send_{product_id}")],
        [InlineKeyboardButton(text="🔙 Отмена", callback_data=f"product_{product_id}")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def purchased_items_keyboard(purchased_items):
    """Клавиатура с купленными товарами"""
    buttons = []
    
    # Group items by product to avoid duplicates
    seen_products = set()
    
    for item in purchased_items:
        product_id = item['product_id']
        if product_id not in seen_products:
            buttons.append([InlineKeyboardButton(
                text=f"📦 {item['product_name']}",
                callback_data=f"view_purchase_{product_id}"
            )])
            seen_products.add(product_id)
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def back_to_purchases_keyboard():
    """Клавиатура возврата к покупкам"""
    buttons = [
        [InlineKeyboardButton(text="🔙 К списку покупок", callback_data="back_to_purchases")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def admin_categories_keyboard(categories):
    """Клавиатура управления категориями"""
    buttons = []
    for category in categories:
        buttons.append([InlineKeyboardButton(
            text=f"✏️ {category['name']}",
            callback_data=f"edit_category_{category['id']}"
        )])
    buttons.append([
        InlineKeyboardButton(text="➕ Добавить категорию", callback_data="add_category")
    ])
    buttons.append([InlineKeyboardButton(text="🔙 Назад", callback_data="admin_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def admin_products_keyboard(products):
    """Клавиатура управления товарами"""
    buttons = []
    for product in products:
        buttons.append([InlineKeyboardButton(
            text=f"✏️ {product['name']}",
            callback_data=f"edit_product_{product['id']}"
        )])
    buttons.append([
        InlineKeyboardButton(text="➕ Добавить товар", callback_data="add_product")
    ])
    buttons.append([InlineKeyboardButton(text="🔙 Назад", callback_data="admin_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def edit_product_keyboard(product_id):
    """Клавиатура редактирования товара"""
    buttons = [
        [InlineKeyboardButton(text="✏️ Изменить название", callback_data=f"edit_name_{product_id}")],
        [InlineKeyboardButton(text="✏️ Изменить описание", callback_data=f"edit_desc_{product_id}")],
        [InlineKeyboardButton(text="✏️ Изменить цену", callback_data=f"edit_price_{product_id}")],
        [InlineKeyboardButton(text="📦 Добавить товары", callback_data=f"add_items_{product_id}")],
        [InlineKeyboardButton(text="🗑 Удалить товар", callback_data=f"delete_product_{product_id}")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="admin_products")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def confirm_keyboard(action, item_id):
    """Клавиатура подтверждения"""
    buttons = [
        [
            InlineKeyboardButton(text="✅ Да", callback_data=f"confirm_{action}_{item_id}"),
            InlineKeyboardButton(text="❌ Нет", callback_data=f"cancel_{action}_{item_id}")
        ]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)
