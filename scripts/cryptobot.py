import os
import aiohttp
import logging
from typing import Optional, Dict, Any
from decimal import Decimal

logger = logging.getLogger(__name__)

class CryptoBot:
    """CryptoBot API integration for payments."""
    
    def __init__(self):
        self.token = os.getenv("CRYPTOBOT_TOKEN")
        self.base_url = "https://pay.crypt.bot/api"
        
        if not self.token:
            logger.warning("[v0] CRYPTOBOT_TOKEN not found in environment variables!")
    
    async def create_invoice(
        self,
        amount: float,
        currency: str = "RUB",
        description: str = "",
        payload: str = ""
    ) -> Optional[Dict[str, Any]]:
        """Create a payment invoice."""
        if not self.token:
            logger.error("[v0] Cannot create invoice: CRYPTOBOT_TOKEN not set")
            return None
        
        url = f"{self.base_url}/createInvoice"
        headers = {
            "Crypto-Pay-API-Token": self.token
        }
        
        data = {
            "amount": str(amount),
            "currency_type": "fiat",
            "fiat": currency,
            "description": description,
            "payload": payload
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, json=data) as response:
                    if response.status == 200:
                        result = await response.json()
                        if result.get("ok"):
                            logger.info(f"[v0] Created invoice: {result['result']['invoice_id']}")
                            return result["result"]
                        else:
                            logger.error(f"[v0] CryptoBot API error: {result}")
                            return None
                    else:
                        logger.error(f"[v0] HTTP error {response.status}")
                        return None
        except Exception as e:
            logger.error(f"[v0] Exception creating invoice: {e}")
            return None
    
    async def get_invoice(self, invoice_id: int) -> Optional[Dict[str, Any]]:
        """Get invoice information."""
        if not self.token:
            return None
        
        url = f"{self.base_url}/getInvoices"
        headers = {
            "Crypto-Pay-API-Token": self.token
        }
        
        params = {
            "invoice_ids": str(invoice_id)
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, params=params) as response:
                    if response.status == 200:
                        result = await response.json()
                        if result.get("ok") and result.get("result", {}).get("items"):
                            return result["result"]["items"][0]
                    return None
        except Exception as e:
            logger.error(f"[v0] Exception getting invoice: {e}")
            return None
    
    async def check_payment(self, invoice_id: int) -> bool:
        """Check if invoice is paid."""
        invoice = await self.get_invoice(invoice_id)
        if invoice:
            status = invoice.get("status")
            logger.info(f"[v0] Invoice {invoice_id} status: {status}")
            return status == "paid"
        return False

# Global CryptoBot instance
cryptobot = CryptoBot()
