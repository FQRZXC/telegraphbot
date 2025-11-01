#!/usr/bin/env python3
"""
Migration runner script for adding product content fields
Run this script once to add the missing columns to the products table
"""
import asyncio
import asyncpg
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def run_migration():
    """Run the database migration to add product content fields"""
    database_url = os.getenv("DATABASE_URL")
    
    if not database_url:
        logger.error("DATABASE_URL not found in environment variables!")
        return False
    
    try:
        # Connect to database
        conn = await asyncpg.connect(database_url)
        logger.info("Connected to database")
        
        # Read migration SQL
        migration_sql = """
        -- Add missing columns for post-purchase content, telegram channel, and access instructions
        ALTER TABLE products 
            ADD COLUMN IF NOT EXISTS post_purchase_content TEXT,
            ADD COLUMN IF NOT EXISTS telegram_channel_link TEXT,
            ADD COLUMN IF NOT EXISTS access_instructions TEXT;
        """
        
        # Execute migration
        await conn.execute(migration_sql)
        logger.info("Migration executed successfully!")
        logger.info("Added columns: post_purchase_content, telegram_channel_link, access_instructions")
        
        # Verify columns were added
        columns = await conn.fetch("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'products'
            ORDER BY ordinal_position;
        """)
        
        logger.info("Current products table columns:")
        for col in columns:
            logger.info(f"  - {col['column_name']}")
        
        await conn.close()
        logger.info("Migration completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"Migration failed: {e}", exc_info=True)
        return False


if __name__ == "__main__":
    success = asyncio.run(run_migration())
    if success:
        print("\n✅ Migration completed! You can now add products with post-purchase content.")
    else:
        print("\n❌ Migration failed. Check the logs above for details.")
