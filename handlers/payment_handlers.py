from aiogram import Router, F
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
import aiohttp
import asyncio

import database as db
from config import CRYPTOBOT_TOKEN, SEND_TOKEN

router = Router()

# Store bot instance for webhook processing
bot_instance = None

# Store active payment checks
active_payments = {}


def set_bot_instance(bot):
    """Set the bot instance for webhook processing"""
    global bot_instance
    bot_instance = bot


async def check_payment_status(invoice_id: str, user_id: int, product_id: int, max_attempts: int = 60):
    """
    Проверяет статус платежа каждые 5 секунд в течение 5 минут
    """
    print(f"[v0] Starting payment check for invoice {invoice_id}")
    
    for attempt in range(max_attempts):
        try:
            async with aiohttp.ClientSession() as session:
                url = "https://pay.crypt.bot/api/getInvoices"
                headers = {"Crypto-Pay-API-Token": CRYPTOBOT_TOKEN}
                params = {"invoice_ids": invoice_id}
                
                async with session.get(url, headers=headers, params=params) as response:
                    if response.status == 200:
                        result = await response.json()
                        
                        if result.get("ok") and result.get("result", {}).get("items"):
                            invoice = result["result"]["items"][0]
                            status = invoice.get("status")
                            
                            print(f"[v0] Invoice {invoice_id} status: {status} (attempt {attempt + 1}/{max_attempts})")
                            
                            if status == "paid":
                                await deliver_product(user_id, product_id, invoice_id)
                                return True
                            elif status == "expired" or status == "cancelled":
                                print(f"[v0] Invoice {invoice_id} was {status}")
                                return False
            
            # Wait 5 seconds before next check
            await asyncio.sleep(5)
            
        except Exception as e:
            print(f"[v0] Error checking payment status: {e}")
            await asyncio.sleep(5)
    
    print(f"[v0] Payment check timeout for invoice {invoice_id}")
    return False


async def deliver_product(user_id: int, product_id: int, invoice_id: str):
    """
    Доставляет товар пользователю после подтверждения оплаты
    """
    try:
        print(f"[v0] Delivering product {product_id} to user {user_id}")
        
        item = await db.get_available_item(product_id)
        
        if not item:
            print(f"[v0] No available items for product {product_id}")
            if bot_instance:
                await bot_instance.send_message(
                    user_id,
                    "❌ К сожалению, товар закончился. Обратитесь к администратору для возврата средств."
                )
            return False
        
        await db.mark_item_sold(item['id'])
        
        await db.update_order_by_payment_id(invoice_id, "completed")
        
        product = await db.get_product(product_id)
        if product:
            new_stock = max(0, product['stock'] - 1)
            await db.update_product(product_id, stock=new_stock)
        
        if bot_instance:
            product = await db.get_product(product_id)
            await bot_instance.send_message(
                user_id,
                f"✅ <b>Спасибо за покупку!</b>\n\n"
                f"📦 Товар: <b>{product['name']}</b>\n\n"
                f"📋 Содержание:\n"
                f"<code>{item['content']}</code>\n\n"
                f"Товар теперь доступен в разделе \"📦 Мои покупки\""
            )
            print(f"[v0] Product delivered successfully to user {user_id}")
        
        return True
        
    except Exception as e:
        print(f"[v0] Error delivering product: {e}")
        return False


@router.callback_query(F.data.startswith("pay_crypto_"))
async def pay_with_cryptobot(callback: CallbackQuery):
    """Оплата через CryptoBot"""
    product_id = int(callback.data.split("_")[2])
    product = await db.get_product(product_id)
    
    if not product:
        await callback.answer("❌ Товар не найден", show_alert=True)
        return
    
    if not CRYPTOBOT_TOKEN:
        await callback.answer(
            "❌ CryptoBot не настроен. Обратитесь к администратору.",
            show_alert=True
        )
        return
    
    available_item = await db.get_available_item(product_id)
    if not available_item:
        await callback.answer("❌ Товар закончился", show_alert=True)
        return
    
    # Создание инвойса через CryptoBot API
    try:
        async with aiohttp.ClientSession() as session:
            url = "https://pay.crypt.bot/api/createInvoice"
            headers = {"Crypto-Pay-API-Token": CRYPTOBOT_TOKEN}
            data = {
                "amount": product['price'],
                "currency_type": "fiat",
                "fiat": "RUB",
                "description": f"Покупка: {product['name']}",
                "payload": f"{callback.from_user.id}:{product_id}"
            }
            
            async with session.post(url, headers=headers, json=data) as response:
                if response.status == 200:
                    result = await response.json()
                    if result.get("ok"):
                        invoice_url = result["result"]["pay_url"]
                        invoice_id = result["result"]["invoice_id"]
                        
                        order_id = await db.create_order(
                            callback.from_user.id,
                            product_id,
                            product['price'],
                            "CRYPTO",
                            invoice_id
                        )
                        
                        await callback.message.edit_text(
                            f"💳 <b>Оплата через CryptoBot</b>\n\n"
                            f"📦 Товар: {product['name']}\n"
                            f"💰 Сумма: {product['price']}₽\n\n"
                            f"Перейдите по ссылке для оплаты:\n"
                            f"{invoice_url}\n\n"
                            f"После оплаты товар будет доставлен автоматически."
                        )
                        await callback.answer()
                        
                        asyncio.create_task(
                            check_payment_status(invoice_id, callback.from_user.id, product_id)
                        )
                        
                        print(f"[v0] Created invoice {invoice_id} for user {callback.from_user.id}, product {product_id}")
                        return
        
        await callback.answer("❌ Ошибка создания платежа", show_alert=True)
    
    except Exception as e:
        print(f"[v0] CryptoBot error: {e}")
        await callback.answer("❌ Ошибка при создании платежа", show_alert=True)


@router.callback_query(F.data.startswith("pay_send_"))
async def pay_with_send(callback: CallbackQuery):
    """Оплата через Send"""
    product_id = int(callback.data.split("_")[2])
    product = await db.get_product(product_id)
    
    if not product:
        await callback.answer("❌ Товар не найден", show_alert=True)
        return
    
    if not SEND_TOKEN:
        await callback.answer(
            "❌ Send не настроен. Обратитесь к администратору.",
            show_alert=True
        )
        return
    
    # Здесь должна быть интеграция с @send
    # API документация: https://send.tg/api
    
    await callback.answer(
        "💸 Оплата через Send в разработке.\n"
        "Используйте CryptoBot.",
        show_alert=True
    )


async def process_cryptobot_webhook(data: dict):
    """Обработка webhook от CryptoBot"""
    if data.get("status") == "paid":
        invoice_id = data.get("invoice_id")
        payload = data.get("payload", "").split(":")
        
        if len(payload) == 2:
            try:
                user_id = int(payload[0])
                product_id = int(payload[1])
                
                item = await db.get_available_item(product_id)
                
                if item:
                    # Mark as sold
                    await db.mark_item_sold(item['id'])
                    
                    await db.update_order_by_payment_id(invoice_id, "completed")
                    
                    if bot_instance:
                        product = await db.get_product(product_id)
                        await bot_instance.send_message(
                            user_id,
                            f"✅ <b>Спасибо за покупку!</b>\n\n"
                            f"📦 Товар: <b>{product['name']}</b>\n\n"
                            f"📋 Содержание:\n"
                            f"<code>{item['content']}</code>\n\n"
                            f"Товар теперь доступен в разделе \"📦 Мои покупки\""
                        )
                    
                    return True
            except Exception as e:
                print(f"[v0] Webhook processing error: {e}")
    
    return False
