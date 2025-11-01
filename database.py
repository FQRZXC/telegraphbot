import aiosqlite
from config import DATABASE_PATH, ADMIN_IDS


async def init_db():
    """Инициализация базы данных"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        # Таблица пользователей
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                is_admin INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Таблица категорий товаров
        await db.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Таблица товаров
        await db.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER,
                name TEXT NOT NULL,
                description TEXT,
                price REAL NOT NULL,
                stock INTEGER DEFAULT 0,
                post_purchase_content TEXT,
                telegram_channel_link TEXT,
                access_instructions TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (category_id) REFERENCES categories(id)
            )
        """)
        
        # Таблица товарных позиций (для цифровых товаров)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS product_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER,
                content TEXT NOT NULL,
                is_sold INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(id)
            )
        """)
        
        # Таблица заказов
        await db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                product_id INTEGER,
                amount REAL,
                currency TEXT,
                status TEXT DEFAULT 'pending',
                payment_id TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id),
                FOREIGN KEY (product_id) REFERENCES products(id)
            )
        """)
        
        await db.commit()
        
        # Добавление администраторов по умолчанию
        for admin_id in ADMIN_IDS:
            await db.execute(
                "INSERT OR IGNORE INTO users (user_id, is_admin) VALUES (?, 1)",
                (admin_id,)
            )
        await db.commit()


async def get_user(user_id: int):
    """Получить пользователя"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM users WHERE user_id = ?", (user_id,)
        ) as cursor:
            return await cursor.fetchone()


async def add_user(user_id: int, username: str = None, first_name: str = None):
    """Добавить пользователя"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            """INSERT OR IGNORE INTO users (user_id, username, first_name, is_admin) 
               VALUES (?, ?, ?, ?)""",
            (user_id, username, first_name, 1 if user_id in ADMIN_IDS else 0)
        )
        await db.commit()


async def is_admin(user_id: int) -> bool:
    """Проверить, является ли пользователь администратором"""
    user = await get_user(user_id)
    return user and user['is_admin'] == 1


async def get_categories():
    """Получить все категории"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM categories") as cursor:
            return await cursor.fetchall()


async def get_products_by_category(category_id: int):
    """Получить товары по категории"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM products WHERE category_id = ?", (category_id,)
        ) as cursor:
            return await cursor.fetchall()


async def get_product(product_id: int):
    """Получить товар"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM products WHERE id = ?", (product_id,)
        ) as cursor:
            return await cursor.fetchone()


async def add_category(name: str, description: str = None):
    """Добавить категорию"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO categories (name, description) VALUES (?, ?)",
            (name, description)
        )
        await db.commit()
        return cursor.lastrowid


async def add_product(category_id: int, name: str, description: str, price: float, stock: int = 0,
                     post_purchase_content: str = None, telegram_channel_link: str = None, 
                     access_instructions: str = None):
    """Добавить товар"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            """INSERT INTO products (category_id, name, description, price, stock, 
               post_purchase_content, telegram_channel_link, access_instructions) 
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (category_id, name, description, price, stock, post_purchase_content, 
             telegram_channel_link, access_instructions)
        )
        await db.commit()
        return cursor.lastrowid


async def update_product(product_id: int, name: str = None, description: str = None, 
                        price: float = None, stock: int = None, post_purchase_content: str = None,
                        telegram_channel_link: str = None, access_instructions: str = None):
    """Обновить товар"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        updates = []
        params = []
        
        if name:
            updates.append("name = ?")
            params.append(name)
        if description:
            updates.append("description = ?")
            params.append(description)
        if price is not None:
            updates.append("price = ?")
            params.append(price)
        if stock is not None:
            updates.append("stock = ?")
            params.append(stock)
        if post_purchase_content is not None:
            updates.append("post_purchase_content = ?")
            params.append(post_purchase_content)
        if telegram_channel_link is not None:
            updates.append("telegram_channel_link = ?")
            params.append(telegram_channel_link)
        if access_instructions is not None:
            updates.append("access_instructions = ?")
            params.append(access_instructions)
        
        if updates:
            params.append(product_id)
            await db.execute(
                f"UPDATE products SET {', '.join(updates)} WHERE id = ?",
                params
            )
            await db.commit()


async def delete_product(product_id: int):
    """Удалить товар"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("DELETE FROM products WHERE id = ?", (product_id,))
        await db.commit()


async def add_product_item(product_id: int, content: str):
    """Добавить товарную позицию"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO product_items (product_id, content) VALUES (?, ?)",
            (product_id, content)
        )
        await db.commit()
        return cursor.lastrowid


async def get_available_item(product_id: int):
    """Получить доступную товарную позицию"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM product_items WHERE product_id = ? AND is_sold = 0 LIMIT 1",
            (product_id,)
        ) as cursor:
            return await cursor.fetchone()


async def mark_item_sold(item_id: int):
    """Отметить товар как проданный"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE product_items SET is_sold = 1 WHERE id = ?", (item_id,)
        )
        await db.commit()


async def create_order(user_id: int, product_id: int, amount: float, currency: str, payment_id: str = None):
    """Создать заказ"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            """INSERT INTO orders (user_id, product_id, amount, currency, payment_id) 
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, product_id, amount, currency, payment_id)
        )
        await db.commit()
        return cursor.lastrowid


async def update_order_status(order_id: int, status: str):
    """Обновить статус заказа"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE orders SET status = ? WHERE id = ?", (status, order_id)
        )
        await db.commit()


async def update_order_by_payment_id(payment_id: str, status: str):
    """Обновить статус заказа по payment_id"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "UPDATE orders SET status = ? WHERE payment_id = ?", (status, payment_id)
        )
        await db.commit()


async def get_user_orders(user_id: int):
    """Получить заказы пользователя"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """SELECT o.*, p.name as product_name, p.id as product_id 
               FROM orders o 
               JOIN products p ON o.product_id = p.id 
               WHERE o.user_id = ? 
               ORDER BY o.created_at DESC""",
            (user_id,)
        ) as cursor:
            return await cursor.fetchall()


async def get_user_purchased_items(user_id: int):
    """Получить приобретённые товарные позиции пользователя"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """SELECT DISTINCT pi.*, p.name as product_name, p.post_purchase_content, 
               p.telegram_channel_link, p.access_instructions, p.id as product_id,
               o.created_at as purchase_date, o.amount
               FROM orders o
               JOIN products p ON o.product_id = p.id
               JOIN product_items pi ON pi.product_id = p.id
               WHERE o.user_id = ? AND o.status = 'completed' AND pi.is_sold = 1
               ORDER BY o.created_at DESC""",
            (user_id,)
        ) as cursor:
            return await cursor.fetchall()


async def get_stats():
    """Получить статистику для dashboard"""
    async with aiosqlite.connect(DATABASE_PATH) as db:
        db.row_factory = aiosqlite.Row
        
        # Общее количество пользователей
        async with db.execute("SELECT COUNT(*) as count FROM users") as cursor:
            users_count = (await cursor.fetchone())['count']
        
        # Общее количество заказов
        async with db.execute("SELECT COUNT(*) as count FROM orders") as cursor:
            orders_count = (await cursor.fetchone())['count']
        
        # Общая сумма продаж
        async with db.execute(
            "SELECT SUM(amount) as total FROM orders WHERE status = 'completed'"
        ) as cursor:
            total_sales = (await cursor.fetchone())['total'] or 0
        
        # Количество товаров
        async with db.execute("SELECT COUNT(*) as count FROM products") as cursor:
            products_count = (await cursor.fetchone())['count']
        
        return {
            'users': users_count,
            'orders': orders_count,
            'sales': total_sales,
            'products': products_count
        }
