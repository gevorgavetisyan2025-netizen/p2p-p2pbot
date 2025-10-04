import logging
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler

# Включаем логи
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Этапы диалога
CHOOSING, BUY_PRICE, SELL_DETAILS, FEES = range(4)

# Клавиатура с новыми кнопками
main_keyboard = ReplyKeyboardMarkup(
    [
        ["💰 Цена закупа", "📈 Цена продажи"],
        ["💸 Комиссии", "👑 Pro-режим (скоро)"]
    ],
    resize_keyboard=True
)

# Команда /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Привет! 👋\n"
        "Я помогу тебе посчитать прибыль от P2P сделок.\n\n"
        "Выбери действие ниже 👇",
        reply_markup=main_keyboard
    )
    return CHOOSING


# ---------- Цена закупа ----------
async def buy_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Введите курс, по которому вы закупились (например: 92.5):")
    return BUY_PRICE


async def save_buy_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        context.user_data["buy_price"] = float(update.message.text)
        await update.message.reply_text(
            f"✅ Цена закупа сохранена: {context.user_data['buy_price']} ₽\n\n"
            "Теперь выбери следующее действие:",
            reply_markup=main_keyboard
        )
        return CHOOSING
    except ValueError:
        await update.message.reply_text("⚠️ Введите число, например: 92.5")
        return BUY_PRICE


# ---------- Комиссии ----------
async def fees(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Введите комиссии в процентах через пробел (покупка продажа), например: 0.5 0.3"
    )
    return FEES


async def save_fees(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        buy_fee, sell_fee = map(float, update.message.text.split())
        context.user_data["buy_fee"] = buy_fee
        context.user_data["sell_fee"] = sell_fee
        await update.message.reply_text(
            f"✅ Комиссии сохранены:\n"
            f"Покупка: {buy_fee}%\n"
            f"Продажа: {sell_fee}%\n\n"
            "Теперь выбери следующее действие:",
            reply_markup=main_keyboard
        )
        return CHOOSING
    except Exception:
        await update.message.reply_text("⚠️ Ошибка ввода. Напиши в формате: 0.5 0.3")
        return FEES


# ---------- Продажа ----------
async def sell_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Введите количество монеты и курс продажи через пробел (например: 10 95):"
    )
    return SELL_DETAILS


async def save_sell_details(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        amount, sell_price = map(float, update.message.text.split())
        context.user_data["amount"] = amount
        context.user_data["sell_price"] = sell_price

        if "buy_price" not in context.user_data:
            await update.message.reply_text(
                "⚠️ Сначала введите цену закупа 💰", reply_markup=main_keyboard
            )
            return CHOOSING

        buy_price = context.user_data["buy_price"]
        buy_fee = context.user_data.get("buy_fee", 0)
        sell_fee = context.user_data.get("sell_fee", 0)

        # Учёт комиссий
        real_buy = buy_price * (1 + buy_fee / 100)
        real_sell = sell_price * (1 - sell_fee / 100)
        profit = (real_sell - real_buy) * amount

        await update.message.reply_text(
            f"📊 Результат сделки:\n"
            f"Закуп: {buy_price} ₽ ({buy_fee}% комиссия)\n"
            f"Продажа: {sell_price} ₽ ({sell_fee}% комиссия)\n"
            f"Количество: {amount}\n\n"
            f"💵 Чистая прибыль: {profit:.2f} ₽",
            reply_markup=main_keyboard
        )
        return CHOOSING

    except Exception:
        await update.message.reply_text("⚠️ Ошибка ввода. Напиши в формате: 10 95")
        return SELL_DETAILS


# ---------- Pro-режим ----------
async def pro_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👑 **Pro-режим (скоро!)**\n\n"
        "В разработке 🚀\n\n"
        "🔓 В Pro-версии появятся:\n"
        "• Автоматический учёт сделок\n"
        "• Экспорт истории в CSV и PDF\n"
        "• Графики прибыли 💹\n"
        "• Нотификации о выгодных курсах\n"
        "• Расширенные настройки комиссий\n\n"
        "Подпишись на обновления — и получи бесплатный доступ к бета-версии 🧩",
        reply_markup=main_keyboard,
        parse_mode="Markdown"
    )
    return CHOOSING


# ---------- /cancel ----------
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Диалог завершён. Напиши /start, чтобы начать заново.")
    return ConversationHandler.END


# ---------- Основная функция ----------
def main():
    import os
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        print("❌ Ошибка: не найден TELEGRAM_BOT_TOKEN")
        return

    app = Application.builder().token(token).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            CHOOSING: [
                MessageHandler(filters.Regex("^(💰 Цена закупа)$"), buy_price),
                MessageHandler(filters.Regex("^(📈 Цена продажи)$"), sell_details),
                MessageHandler(filters.Regex("^(💸 Комиссии)$"), fees),
                MessageHandler(filters.Regex("^(👑 Pro-режим \(скоро\))$"), pro_info),
            ],
            BUY_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, save_buy_price)],
            SELL_DETAILS: [MessageHandler(filters.TEXT & ~filters.COMMAND, save_sell_details)],
            FEES: [MessageHandler(filters.TEXT & ~filters.COMMAND, save_fees)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(conv_handler)
    logger.info("✅ Бот запущен!")
    app.run_polling()


if __name__ == "__main__":
    main()
