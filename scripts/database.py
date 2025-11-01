import os
import asyncpg
from typing import Optional, List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        self.pool: Optional[asyncpg.Pool] = None
    
    async def connect(self):
        """Connect to the database."""
        database_url = os.getenv("DATABASE_URL")
        
        if not database_url:
            logger.error("[v0] DATABASE_URL not found in environment variables!")
            raise ValueError("DATABASE_URL not set")
        
        self.pool = await asyncpg.create_pool(database_url)
        logger.info("[v0] Database connected successfully!")
    
    async def disconnect(self):
        """Disconnect from the database."""
        if self.pool:
            await self.pool.close()
            logger.info("[v0] Database disconnected")
    
    # User operations
    async def get_or_create_user(self, user_id: int, username: str = None, 
                                  first_name: str = None, last_name: str = None) -> Dict[str, Any]:
        """Get user or create if not exists."""
        async with self.pool.acquire() as conn:
            user = await conn.fetchrow(
                "SELECT * FROM users WHERE user_id = $1", user_id
            )
            
            if not user:
                user = await conn.fetchrow(
                    """
                    INSERT INTO users (user_id, username, first_name, last_name)
                    VALUES ($1, $2, $3, $4)
                    RETURNING *
                    """,
                    user_id, username, first_name, last_name
                )
                logger.info(f"[v0] Created new user: {user_id}")
            
            return dict(user)
    
    async def update_user_balance(self, user_id: int, amount: float) -> None:
        """Update user balance."""
        async with self.pool.acquire() as conn:
            await conn.execute(
                """
                UPDATE users 
                SET balance = balance + $1, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = $2
                """,
                amount, user_id
            )
    
    # Category operations
    async def get_categories(self, active_only: bool = True) -> List[Dict[str, Any]]:
        """Get all categories."""
        async with self.pool.acquire() as conn:
            query = "SELECT * FROM categories"
            if active_only:
                query += " WHERE is_active = TRUE"
            query += " ORDER BY id"
            
            rows = await conn.fetch(query)
            return [dict(row) for row in rows]
    
    # Product operations
    async def get_products_by_category(self, category_id: int, active_only: bool = True) -> List[Dict[str, Any]]:
        """Get products by category."""
        async with self.pool.acquire() as conn:
            query = """
                SELECT p.*, 
                       COUNT(pi.id) FILTER (WHERE pi.is_sold = FALSE) as available_stock
                FROM products p
                LEFT JOIN product_items pi ON p.id = pi.product_id
                WHERE p.category_id = $1
            """
            if active_only:
                query += " AND p.is_active = TRUE"
            query += " GROUP BY p.id ORDER BY p.id"
            
            rows = await conn.fetch(query, category_id)
            return [dict(row) for row in rows]
    
    async def create_product(self, category_id: int, name: str, description: str, 
                            price: float, post_purchase_content: str = None,
                            telegram_channel_link: str = None, access_instructions: str = None) -> Dict[str, Any]:
        """Create a new product."""
        async with self.pool.acquire() as conn:
            product = await conn.fetchrow(
                """
                INSERT INTO products (category_id, name, description, price, 
                                     post_purchase_content, telegram_channel_link, access_instructions)
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                RETURNING *
                """,
                category_id, name, description, price, 
                post_purchase_content, telegram_channel_link, access_instructions
            )
            return dict(product)
    
    async def add_product_item(self, product_id: int, content: str) -> Dict[str, Any]:
        """Add a product item (key/data)."""
        async with self.pool.acquire() as conn:
            item = await conn.fetchrow(
                """
                INSERT INTO product_items (product_id, content)
                VALUES ($1, $2)
                RETURNING *
                """,
                product_id, content
            )
            return dict(item)
    
    # Order operations
    async def create_order(self, user_id: int, product_id: int, amount: float,
                          payment_method: str = "cryptobot") -> Optional[Dict[str, Any]]:
        """Create an order and mark product item as sold."""
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                # Get available product item
                item = await conn.fetchrow(
                    """
                    SELECT * FROM product_items
                    WHERE product_id = $1 AND is_sold = FALSE
                    LIMIT 1
                    FOR UPDATE
                    """,
                    product_id
                )
                
                if not item:
                    logger.warning(f"[v0] No available items for product {product_id}")
                    return None
                
                # Mark item as sold
                await conn.execute(
                    """
                    UPDATE product_items
                    SET is_sold = TRUE, sold_to_user_id = $1, sold_at = CURRENT_TIMESTAMP
                    WHERE id = $2
                    """,
                    user_id, item['id']
                )
                
                # Create order
                order = await conn.fetchrow(
                    """
                    INSERT INTO orders (user_id, product_id, product_item_id, amount, payment_method, status)
                    VALUES ($1, $2, $3, $4, $5, 'completed')
                    RETURNING *
                    """,
                    user_id, product_id, item['id'], amount, payment_method
                )
                
                logger.info(f"[v0] Order created: {order['id']} for user {user_id}")
                return dict(order)
    
    # Statistics
    async def get_stats(self) -> Dict[str, Any]:
        """Get general statistics."""
        async with self.pool.acquire() as conn:
            total_users = await conn.fetchval("SELECT COUNT(*) FROM users")
            total_orders = await conn.fetchval("SELECT COUNT(*) FROM orders WHERE status = 'completed'")
            total_revenue = await conn.fetchval("SELECT COALESCE(SUM(amount), 0) FROM orders WHERE status = 'completed'")
            total_products = await conn.fetchval("SELECT COUNT(*) FROM products WHERE is_active = TRUE")
            
            return {
                "total_users": total_users,
                "total_orders": total_orders,
                "total_revenue": float(total_revenue),
                "total_products": total_products
            }

# Global database instance
db = Database()
