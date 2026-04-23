import os
import httpx
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

API_BASE = "https://api.claudecodeapi.cloud"
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "8658291930:AAE9pIY4SihJBOIimighom81aoeVEO3v1xk")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! Отправь мне свой API-ключ и я проверю баланс."
    )

async def check_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    api_key = update.message.text.strip()

    if not api_key:
        await update.message.reply_text("Ключ пустой. Попробуй ещё раз.")
        return

    await update.message.reply_text("Проверяю баланс...")

    try:
        async with httpx.AsyncClient(verify=True) as client:
            log.info(f"Requesting balance for key prefix: {api_key[:10]}...")
            response = await client.get(
                f"{API_BASE}/v1/balance",
                headers={"Authorization": f"Bearer {api_key}"},
                timeout=15
            )
            log.info(f"Response status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            log.info(f"Response body: {data}")
            balance = data.get("balance", data.get("result", data.get("credits"), str(data)))
            await update.message.reply_text(f"Баланс: {balance}")
        elif response.status_code == 401:
            await update.message.reply_text("Неверный API-ключ.")
        elif response.status_code == 429:
            await update.message.reply_text("Слишком много запросов. Попробуй позже.")
        else:
            await update.message.reply_text(f"Ошибка сервера: {response.status_code}\n{response.text[:200]}")
    except httpx.TimeoutException:
        await update.message.reply_text("Тайм-аут. Попробуй ещё раз.")
    except httpx.ConnectError as e:
        log.error(f"Connection error: {e}")
        await update.message.reply_text(f"Не удалось подключиться к API. Проверь свой интернет.")
    except Exception as e:
        log.error(f"Unexpected error: {e}")
        await update.message.reply_text(f"Ошибка: {e}")

def main():
    log.info(f"Starting bot with token: {TELEGRAM_BOT_TOKEN[:15]}...")

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, check_balance))

    log.info("Bot polling started")
    app.run_polling()

if __name__ == "__main__":
    main()
