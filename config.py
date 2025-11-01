import os

# API токен бота
BOT_TOKEN = "8418990412:AAGvj8iOjTcF9cpMy3jAo6nLG9j36TOIuo0"

# ID администраторов
ADMIN_IDS = [5553991472, 8427432736]

# Токены платежных систем (нужно получить от @CryptoBot и @send)
CRYPTOBOT_TOKEN = os.getenv("CRYPTOBOT_TOKEN", "481596:AAm3GCqoVokehlQur2uSblkl0rfbCaLnDbC")
SEND_TOKEN = os.getenv("SEND_TOKEN", "")

# База данных
DATABASE_PATH = "shop.db"

# Валюты для оплаты
CURRENCIES = {
    "BTC": "Bitcoin",
    "ETH": "Ethereum",
    "USDT": "Tether",
    "TON": "Toncoin"
}
