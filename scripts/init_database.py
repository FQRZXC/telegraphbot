#!/usr/bin/env python3
"""
Database initialization script for PostgreSQL
Reads and executes the create_database.sql file
"""
import asyncio
import asyncpg
import os
from pathlib import Path
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def init_database():
    """Initialize the database with the schema from create_database.sql"""
    try:
        # Get database URL from environment
        database_url = os.getenv('DATABASE_URL')
        if not database_url:
            logger.error("DATABASE_URL environment variable not set")
            return False

        # Connect to database
        logger.info("Connecting to database...")
        conn = await asyncpg.connect(database_url)
        logger.info("Connected to database")

        # Read the SQL file
        sql_file = Path(__file__).parent / 'create_database.sql'
        logger.info(f"Reading SQL file: {sql_file}")
        
        with open(sql_file, 'r', encoding='utf-8') as f:
            sql_content = f.read()

        # Execute the SQL
        logger.info("Executing database initialization SQL...")
        await conn.execute(sql_content)
        logger.info("✅ Database initialized successfully!")

        await conn.close()
        return True

    except FileNotFoundError:
        logger.error(f"SQL file not found: {sql_file}")
        return False
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(init_database())
    if not success:
        print("❌ Database initialization failed. Check the logs above for details.")
        exit(1)
    else:
        print("✅ Database initialization completed successfully!")
