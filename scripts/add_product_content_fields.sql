-- Add missing columns for post-purchase content, telegram channel, and access instructions
-- Fixed SQL syntax to use proper comma separation
ALTER TABLE products 
  ADD COLUMN IF NOT EXISTS post_purchase_content TEXT,
  ADD COLUMN IF NOT EXISTS telegram_channel_link TEXT,
  ADD COLUMN IF NOT EXISTS access_instructions TEXT;
