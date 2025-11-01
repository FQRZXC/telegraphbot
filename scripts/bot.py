import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    MessageHandler,
    filters
)

from database import db
from cryptobot import cryptobot

# Configure logging
logging.basicConfig(
    format='[v0] %(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Admin IDs
ADMIN_IDS = [5553991472, 8427432736]

# Check if user is admin
def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

# Start command handler
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Send a message when the command /start is issued."""
    user = update.effective_user
    user_id = user.id
    
    await db.get_or_create_user(
        user_id=user_id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name
    )
    
    logger.info(f"[v0] User {user_id} started the bot")
    
    keyboard = []
    
    if is_admin(user_id):
        keyboard = [
            [InlineKeyboardButton("🛍️ Магазин", callback_data="shop")],
            [InlineKeyboardButton("👤 Профиль", callback_data="profile")],
            [InlineKeyboardButton("⚙️ Админ Панель", callback_data="admin_panel")]
        ]
    else:
        keyboard = [
            [InlineKeyboardButton("🛍️ Магазин", callback_data="shop")],
            [InlineKeyboardButton("👤 Профиль", callback_data="profile")]
        ]
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    welcome_text = f"""
👋 Добро пожаловать, {user.first_name}!

Это автоматический магазин с мгновенной доставкой товаров.

Выберите действие:
"""
    
    await update.message.reply_text(welcome_text, reply_markup=reply_markup)

# Button callback handler
async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handle button callbacks."""
    query = update.callback_query
    await query.answer()
    
    user_id = query.from_user.id
    data = query.data
    
    logger.info(f"[v0] User {user_id} pressed button: {data}")
    
    if data == "shop":
        await show_shop(query, context)
    elif data == "profile":
        await show_profile(query, context)
    elif data == "admin_panel":
        if is_admin(user_id):
            await show_admin_panel(query, context)
        else:
            await query.edit_message_text("❌ У вас нет доступа к админ панели!")
    elif data == "back_to_main":
        await back_to_main(query, context)
    elif data.startswith("category_"):
        await show_category_products(query, context, data)
    elif data.startswith("product_"):
        await show_product_detail(query, context, data)
    elif data.startswith("buy_"):
        await process_purchase(query, context, data)
    elif data == "back_to_shop":
        await show_shop(query, context)
    elif data == "add_balance":
        await show_add_balance(query, context)
    elif data.startswith("topup_"):
        await create_payment_invoice(query, context, data)
    elif data.startswith("check_payment_"):
        await check_payment_status(query, context, data)
    elif data == "purchase_history":
        await show_purchase_history(query, context)

# Show shop
async def show_shop(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Display shop with products."""
    categories = await db.get_categories(active_only=True)
    
    keyboard = []
    for category in categories:
        keyboard.append([
            InlineKeyboardButton(
                f"📦 {category['name']}", 
                callback_data=f"category_{category['id']}"
            )
        ])
    
    keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    text = """
🛍️ **МАГАЗИН**

Выберите категорию товаров:
"""
    
    await query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")

async def show_category_products(query, context: ContextTypes.DEFAULT_TYPE, callback_data: str) -> None:
    """Display products in selected category."""
    category_id = int(callback_data.split("_")[1])
    
    # Get category info
    categories = await db.get_categories(active_only=False)
    category = next((c for c in categories if c['id'] == category_id), None)
    
    if not category:
        await query.edit_message_text("❌ Категория не найдена!")
        return
    
    # Get products
    products = await db.get_products_by_category(category_id, active_only=True)
    
    if not products:
        keyboard = [[InlineKeyboardButton("🔙 Назад в магазин", callback_data="back_to_shop")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await query.edit_message_text(
            f"📦 **{category['name']}**\n\n❌ В этой категории пока нет товаров.",
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
        return
    
    keyboard = []
    text = f"📦 **{category['name']}**\n\n"
    
    if category['description']:
        text += f"_{category['description']}_\n\n"
    
    text += "Доступные товары:\n\n"
    
    for product in products:
        stock = product['available_stock'] or 0
        stock_text = f"✅ В наличии: {stock}" if stock > 0 else "❌ Нет в наличии"
        
        text += f"**{product['name']}**\n"
        text += f"💰 Цена: {product['price']} ₽\n"
        text += f"{stock_text}\n\n"
        
        if stock > 0:
            keyboard.append([
                InlineKeyboardButton(
                    f"🛒 {product['name']} - {product['price']} ₽",
                    callback_data=f"product_{product['id']}"
                )
            ])
    
    keyboard.append([InlineKeyboardButton("🔙 Назад в магазин", callback_data="back_to_shop")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")

async def show_product_detail(query, context: ContextTypes.DEFAULT_TYPE, callback_data: str) -> None:
    """Display detailed product information."""
    product_id = int(callback_data.split("_")[1])
    
    # Get product info (we need to query directly)
    async with db.pool.acquire() as conn:
        product = await conn.fetchrow(
            """
            SELECT p.*, c.name as category_name,
                   COUNT(pi.id) FILTER (WHERE pi.is_sold = FALSE) as available_stock
            FROM products p
            LEFT JOIN categories c ON p.category_id = c.id
            LEFT JOIN product_items pi ON p.id = pi.product_id
            WHERE p.id = $1
            GROUP BY p.id, c.name
            """,
            product_id
        )
    
    if not product:
        await query.edit_message_text("❌ Товар не найден!")
        return
    
    stock = product['available_stock'] or 0
    
    text = f"🛒 **{product['name']}**\n\n"
    
    if product['description']:
        text += f"{product['description']}\n\n"
    
    text += f"📦 Категория: {product['category_name']}\n"
    text += f"💰 Цена: {product['price']} ₽\n"
    text += f"📊 В наличии: {stock} шт.\n\n"
    
    keyboard = []
    
    if stock > 0:
        keyboard.append([
            InlineKeyboardButton(
                f"✅ Купить за {product['price']} ₽",
                callback_data=f"buy_{product_id}"
            )
        ])
    else:
        text += "❌ Товар временно отсутствует"
    
    keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data=f"category_{product['category_id']}")])
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")

async def process_purchase(query, context: ContextTypes.DEFAULT_TYPE, callback_data: str) -> None:
    """Process product purchase."""
    product_id = int(callback_data.split("_")[1])
    user_id = query.from_user.id
    
    # Get product info
    async with db.pool.acquire() as conn:
        product = await conn.fetchrow(
            """
            SELECT p.*, 
                   COUNT(pi.id) FILTER (WHERE pi.is_sold = FALSE) as available_stock
            FROM products p
            LEFT JOIN product_items pi ON p.id = pi.product_id
            WHERE p.id = $1
            GROUP BY p.id
            """,
            product_id
        )
    
    if not product:
        await query.edit_message_text("❌ Товар не найден!")
        return
    
    stock = product['available_stock'] or 0
    
    if stock <= 0:
        await query.edit_message_text("❌ Товар закончился!")
        return
    
    # Get user balance
    user = await db.get_or_create_user(user_id)
    
    if user['balance'] < product['price']:
        keyboard = [
            [InlineKeyboardButton("💰 Пополнить баланс", callback_data="add_balance")],
            [InlineKeyboardButton("🔙 Назад", callback_data=f"product_{product_id}")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = f"❌ Недостаточно средств!\n\n"
        text += f"Цена товара: {product['price']} ₽\n"
        text += f"Ваш баланс: {user['balance']} ₽\n"
        text += f"Не хватает: {product['price'] - user['balance']} ₽"
        
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")
        return
    
    # Create order and get product
    order = await db.create_order(user_id, product_id, product['price'])
    
    if not order:
        await query.edit_message_text("❌ Ошибка при создании заказа. Товар закончился.")
        return
    
    # Deduct balance
    await db.update_user_balance(user_id, -product['price'])
    
    # Get product item content
    async with db.pool.acquire() as conn:
        item = await conn.fetchrow(
            "SELECT content FROM product_items WHERE id = $1",
            order['product_item_id']
        )
    
    # Send product to user
    success_text = f"✅ **Покупка успешна!**\n\n"
    success_text += f"Товар: {product['name']}\n"
    success_text += f"Цена: {product['price']} ₽\n\n"
    success_text += f"📦 **Ваш товар:**\n"
    success_text += f"`{item['content']}`\n\n"
    success_text += f"Спасибо за покупку!"
    
    keyboard = [
        [InlineKeyboardButton("🛍️ Продолжить покупки", callback_data="shop")],
        [InlineKeyboardButton("👤 Профиль", callback_data="profile")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(success_text, reply_markup=reply_markup, parse_mode="Markdown")
    
    logger.info(f"[v0] User {user_id} purchased product {product_id}")

# Show profile
async def show_profile(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Display user profile."""
    user = query.from_user
    user_id = user.id
    
    user_data = await db.get_or_create_user(user_id)
    
    # Get purchase count
    async with db.pool.acquire() as conn:
        purchase_count = await conn.fetchval(
            "SELECT COUNT(*) FROM orders WHERE user_id = $1 AND status = 'completed'",
            user_id
        )
    
    keyboard = [
        [InlineKeyboardButton("💰 Пополнить баланс", callback_data="add_balance")],
        [InlineKeyboardButton("📜 История покупок", callback_data="purchase_history")],
        [InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    text = f"""
👤 **ПРОФИЛЬ**

ID: `{user_id}`
Имя: {user.first_name}
Баланс: {user_data['balance']:.2f} ₽

Всего покупок: {purchase_count}
"""
    
    await query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")

# Show admin panel
async def show_admin_panel(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Display admin panel."""
    keyboard = [
        [InlineKeyboardButton("📊 Dashboard", callback_data="admin_dashboard")],
        [InlineKeyboardButton("➕ Добавить товар", callback_data="admin_add_product")],
        [InlineKeyboardButton("✏️ Редактировать товары", callback_data="admin_edit_products")],
        [InlineKeyboardButton("📈 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton("👥 Пользователи", callback_data="admin_users")],
        [InlineKeyboardButton("🔙 Назад", callback_data="back_to_main")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    text = """
⚙️ **АДМИН ПАНЕЛЬ**

Добро пожаловать в панель управления!

Выберите действие:
"""
    
    await query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")

# Back to main menu
async def back_to_main(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Return to main menu."""
    user = query.from_user
    user_id = user.id
    
    keyboard = []
    
    if is_admin(user_id):
        keyboard = [
            [InlineKeyboardButton("🛍️ Магазин", callback_data="shop")],
            [InlineKeyboardButton("👤 Профиль", callback_data="profile")],
            [InlineKeyboardButton("⚙️ Админ Панель", callback_data="admin_panel")]
        ]
    else:
        keyboard = [
            [InlineKeyboardButton("🛍️ Магазин", callback_data="shop")],
            [InlineKeyboardButton("👤 Профиль", callback_data="profile")]
        ]
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    welcome_text = f"""
👋 Добро пожаловать, {user.first_name}!

Это автоматический магазин с мгновенной доставкой товаров.

Выберите действие:
"""
    
    await query.edit_message_text(welcome_text, reply_markup=reply_markup)

# Show balance top-up options
async def show_add_balance(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show balance top-up options."""
    keyboard = [
        [InlineKeyboardButton("💵 100 ₽", callback_data="topup_100")],
        [InlineKeyboardButton("💵 500 ₽", callback_data="topup_500")],
        [InlineKeyboardButton("💵 1000 ₽", callback_data="topup_1000")],
        [InlineKeyboardButton("💵 5000 ₽", callback_data="topup_5000")],
        [InlineKeyboardButton("🔙 Назад", callback_data="profile")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    text = """
💰 **ПОПОЛНЕНИЕ БАЛАНСА**

Выберите сумму пополнения:

Оплата принимается через CryptoBot
Поддерживаются криптовалюты и банковские карты
"""
    
    await query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")

# Create payment invoice via CryptoBot
async def create_payment_invoice(query, context: ContextTypes.DEFAULT_TYPE, callback_data: str) -> None:
    """Create payment invoice via CryptoBot."""
    amount = int(callback_data.split("_")[1])
    user_id = query.from_user.id
    
    # Create invoice
    invoice = await cryptobot.create_invoice(
        amount=amount,
        currency="RUB",
        description=f"Пополнение баланса на {amount} ₽",
        payload=f"topup_{user_id}_{amount}"
    )
    
    if not invoice:
        await query.edit_message_text(
            "❌ Ошибка создания платежа. Попробуйте позже или обратитесь к администратору."
        )
        return
    
    # Save invoice to database
    async with db.pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO transactions (user_id, amount, type, description, payment_id, status)
            VALUES ($1, $2, 'topup', $3, $4, 'pending')
            """,
            user_id, amount, f"Пополнение баланса", str(invoice['invoice_id'])
        )
    
    pay_url = invoice.get('pay_url') or invoice.get('bot_invoice_url')
    invoice_id = invoice['invoice_id']
    
    keyboard = [
        [InlineKeyboardButton("💳 Оплатить", url=pay_url)],
        [InlineKeyboardButton("🔄 Проверить оплату", callback_data=f"check_payment_{invoice_id}_{amount}")],
        [InlineKeyboardButton("🔙 Назад", callback_data="add_balance")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    text = f"""
💰 **СЧЕТ НА ОПЛАТУ**

Сумма: {amount} ₽
Номер счета: `{invoice_id}`

Нажмите кнопку "Оплатить" для перехода к оплате.
После оплаты нажмите "Проверить оплату".
"""
    
    await query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")
    
    logger.info(f"[v0] Created payment invoice {invoice_id} for user {user_id}, amount {amount}")

# Check payment status and credit balance if paid
async def check_payment_status(query, context: ContextTypes.DEFAULT_TYPE, callback_data: str) -> None:
    """Check payment status and credit balance if paid."""
    parts = callback_data.split("_")
    invoice_id = int(parts[2])
    amount = int(parts[3])
    user_id = query.from_user.id
    
    # Check if already processed
    async with db.pool.acquire() as conn:
        transaction = await conn.fetchrow(
            """
            SELECT * FROM transactions 
            WHERE payment_id = $1 AND user_id = $2
            """,
            str(invoice_id), user_id
        )
    
    if not transaction:
        await query.answer("❌ Транзакция не найдена!", show_alert=True)
        return
    
    if transaction['status'] == 'completed':
        await query.answer("✅ Этот платеж уже обработан!", show_alert=True)
        return
    
    # Check payment with CryptoBot
    is_paid = await cryptobot.check_payment(invoice_id)
    
    if is_paid:
        # Update transaction status
        async with db.pool.acquire() as conn:
            await conn.execute(
                """
                UPDATE transactions 
                SET status = 'completed'
                WHERE payment_id = $1 AND user_id = $2
                """,
                str(invoice_id), user_id
            )
        
        # Credit user balance
        await db.update_user_balance(user_id, amount)
        
        user_data = await db.get_or_create_user(user_id)
        
        keyboard = [
            [InlineKeyboardButton("🛍️ В магазин", callback_data="shop")],
            [InlineKeyboardButton("👤 Профиль", callback_data="profile")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = f"""
✅ **ОПЛАТА УСПЕШНА!**

Зачислено: {amount} ₽
Ваш баланс: {user_data['balance']:.2f} ₽

Спасибо за пополнение!
"""
        
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")
        await query.answer("✅ Баланс пополнен!", show_alert=True)
        
        logger.info(f"[v0] Payment {invoice_id} confirmed for user {user_id}, credited {amount}")
    else:
        await query.answer("⏳ Платеж еще не поступил. Попробуйте через несколько секунд.", show_alert=True)

# Show user's purchase history
async def show_purchase_history(query, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show user's purchase history."""
    user_id = query.from_user.id
    
    async with db.pool.acquire() as conn:
        orders = await conn.fetch(
            """
            SELECT o.*, p.name as product_name, o.created_at
            FROM orders o
            JOIN products p ON o.product_id = p.id
            WHERE o.user_id = $1 AND o.status = 'completed'
            ORDER BY o.created_at DESC
            LIMIT 10
            """,
            user_id
        )
    
    if not orders:
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="profile")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        text = "📜 **ИСТОРИЯ ПОКУПОК**\n\nУ вас пока нет покупок."
        await query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")
        return
    
    text = "📜 **ИСТОРИЯ ПОКУПОК**\n\n"
    
    for order in orders:
        date = order['created_at'].strftime("%d.%m.%Y %H:%M")
        text += f"🛒 {order['product_name']}\n"
        text += f"💰 {order['amount']} ₽\n"
        text += f"📅 {date}\n\n"
    
    keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data="profile")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(text, reply_markup=reply_markup, parse_mode="Markdown")

# Main function
def main() -> None:
    """Start the bot."""
    # Get bot token from environment variable
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    
    if not token:
        logger.error("[v0] TELEGRAM_BOT_TOKEN not found in environment variables!")
        return
    
    import asyncio
    loop = asyncio.get_event_loop()
    loop.run_until_complete(db.connect())
    
    # Create application
    application = Application.builder().token(token).build()
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(button_callback))
    
    # Start the bot
    logger.info("[v0] Bot started successfully!")
    
    try:
        application.run_polling(allowed_updates=Update.ALL_TYPES)
    finally:
        loop.run_until_complete(db.disconnect())

if __name__ == "__main__":
    main()
