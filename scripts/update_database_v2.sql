-- Add new columns to products table for post-purchase content
ALTER TABLE products 
ADD COLUMN IF NOT EXISTS post_purchase_content TEXT,
ADD COLUMN IF NOT EXISTS telegram_channel_link TEXT,
ADD COLUMN IF NOT EXISTS access_instructions TEXT;

-- Update existing products to have default values
UPDATE products 
SET post_purchase_content = 'Спасибо за покупку!',
    access_instructions = 'Инструкции будут добавлены администратором.'
WHERE post_purchase_content IS NULL;
