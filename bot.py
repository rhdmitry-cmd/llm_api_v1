"""Основной файл Telegram бота"""
import logging
import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.exceptions import TelegramNetworkError, TelegramBadRequest, TelegramRetryAfter
from config import BOT_TOKEN
from context_manager import ContextManager
from api_client import ProxyAPIClient

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Инициализация бота и диспетчера с увеличенными таймаутами
# Увеличенные таймауты для работы с GPT-4 и длинными ответами
# В aiogram 3.x timeout передается как число (секунды)
bot = Bot(token=BOT_TOKEN, timeout=120)  # Увеличенный таймаут 120 секунд
dp = Dispatcher()

# Инициализация менеджеров
context_manager = ContextManager()
api_client = ProxyAPIClient()


@dp.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    await message.answer(
        "Привет! Я бот с поддержкой контекста диалога.\n"
        "Просто напиши мне сообщение, и я отвечу!\n"
        "Используй /reset для очистки контекста."
    )


@dp.message(Command("reset"))
async def cmd_reset(message: Message):
    """Обработчик команды /reset"""
    user_id = message.from_user.id
    context_manager.reset_context(user_id)
    logger.info(f"Контекст сброшен для пользователя {user_id}")
    await message.answer("Контекст диалога очищен. Начнём заново!")


async def send_message_safely(
    bot: Bot,
    chat_id: int,
    text: str,
    max_retries: int = 3,
    is_reply: bool = False,
    reply_to_message_id: int = None
) -> bool:
    """
    Надежная отправка сообщения с повторными попытками и экспоненциальным backoff
    
    Args:
        bot: Экземпляр бота
        chat_id: ID чата
        text: Текст сообщения
        max_retries: Максимальное количество попыток
        is_reply: Является ли это ответом на сообщение
        reply_to_message_id: ID сообщения для ответа
    
    Returns:
        True если сообщение отправлено успешно, False в противном случае
    """
    for attempt in range(max_retries):
        try:
            if is_reply and reply_to_message_id:
                await bot.send_message(
                    chat_id=chat_id,
                    text=text,
                    reply_to_message_id=reply_to_message_id
                )
            else:
                await bot.send_message(chat_id=chat_id, text=text)
            
            logger.info(f"Сообщение успешно отправлено (попытка {attempt + 1})")
            return True
            
        except TelegramRetryAfter as e:
            # Telegram просит подождать определенное время
            wait_time = e.retry_after
            logger.warning(f"Telegram просит подождать {wait_time} секунд (попытка {attempt + 1}/{max_retries})")
            await asyncio.sleep(wait_time)
            continue
            
        except TelegramNetworkError as e:
            # Сетевая ошибка - используем экспоненциальный backoff
            wait_time = min(2 ** attempt, 10)  # Максимум 10 секунд
            logger.warning(
                f"Сетевая ошибка при отправке сообщения (попытка {attempt + 1}/{max_retries}): {e}. "
                f"Ожидание {wait_time} секунд..."
            )
            
            if attempt < max_retries - 1:
                await asyncio.sleep(wait_time)
            else:
                logger.error(f"Не удалось отправить сообщение после {max_retries} попыток")
                return False
                
        except TelegramBadRequest as e:
            # Ошибка запроса - обычно это проблема с данными, не повторяем
            logger.error(f"Ошибка запроса Telegram: {e}")
            return False
            
        except Exception as e:
            # Неожиданная ошибка
            logger.error(f"Неожиданная ошибка при отправке сообщения: {e}", exc_info=True)
            if attempt < max_retries - 1:
                await asyncio.sleep(min(2 ** attempt, 5))
            else:
                return False
    
    return False


def split_message(text: str, max_length: int = 4096) -> list:
    """
    Разбить длинное сообщение на части для Telegram
    
    Args:
        text: Текст для разбиения
        max_length: Максимальная длина одной части (по умолчанию 4096 для Telegram)
    
    Returns:
        Список частей сообщения
    """
    if len(text) <= max_length:
        return [text]
    
    parts = []
    # Используем безопасное значение с запасом
    safe_length = max_length - 50
    
    # Разбиваем по абзацам (двойной перевод строки)
    paragraphs = text.split('\n\n')
    
    current_part = ""
    
    for paragraph in paragraphs:
        # Если абзац сам по себе длиннее безопасной длины, разбиваем его
        if len(paragraph) > safe_length:
            # Сначала добавляем накопленную часть, если она есть
            if current_part:
                parts.append(current_part.strip())
                current_part = ""
            
            # Разбиваем длинный абзац по предложениям
            sentences = paragraph.split('. ')
            for sentence in sentences:
                sentence = sentence.strip()
                if not sentence:
                    continue
                    
                # Если предложение слишком длинное, разбиваем по словам
                if len(sentence) > safe_length:
                    if current_part:
                        parts.append(current_part.strip())
                        current_part = ""
                    
                    words = sentence.split(' ')
                    for word in words:
                        if len(current_part) + len(word) + 1 > safe_length:
                            if current_part:
                                parts.append(current_part.strip())
                            current_part = word + " "
                        else:
                            current_part += word + " "
                # Если добавление предложения превысит лимит, сохраняем текущую часть
                elif len(current_part) + len(sentence) + 3 > safe_length:
                    if current_part:
                        parts.append(current_part.strip())
                    current_part = sentence + ". "
                else:
                    current_part += sentence + ". "
        # Если добавление абзаца превысит лимит, сохраняем текущую часть
        elif len(current_part) + len(paragraph) + 2 > safe_length:
            if current_part:
                parts.append(current_part.strip())
            current_part = paragraph + "\n\n"
        else:
            current_part += paragraph + "\n\n"
    
    # Добавляем последнюю часть
    if current_part:
        parts.append(current_part.strip())
    
    return parts


@dp.message(F.text)
async def handle_message(message: Message):
    """Обработчик текстовых сообщений"""
    user_id = message.from_user.id
    user_text = message.text
    
    logger.info(f"Получено сообщение от пользователя {user_id}: {user_text[:50]}...")
    
    # Отправляем индикатор печати
    await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")
    
    try:
        # Получаем текущий контекст
        context = context_manager.get_context(user_id)
        
        # Добавляем текущее сообщение пользователя для запроса
        request_context = context + [{"role": "user", "content": user_text}]
        
        # Отправляем асинхронный запрос в API
        response = await api_client.chat_completion(request_context)
        
        if response:
            # Добавляем сообщение пользователя и ответ ассистента в контекст
            context_manager.add_message(user_id, "user", user_text)
            context_manager.add_message(user_id, "assistant", response)
            
            # Разбиваем длинные сообщения на части
            message_parts = split_message(response)
            
            # Отправляем части сообщения с задержками между ними
            for i, part in enumerate(message_parts):
                # Задержка между частями сообщения (кроме первой)
                if i > 0:
                    await asyncio.sleep(0.5)  # Задержка 0.5 секунды между частями
                
                # Отправляем сообщение с повторными попытками
                success = await send_message_safely(
                    bot=message.bot,
                    chat_id=message.chat.id,
                    text=part,
                    max_retries=3,
                    is_reply=(i == 0),  # Первое сообщение - ответ на исходное
                    reply_to_message_id=message.message_id if i == 0 else None
                )
                
                if success:
                    logger.info(f"Часть {i+1}/{len(message_parts)} отправлена пользователю {user_id}")
                else:
                    # Если не удалось отправить после всех попыток
                    logger.error(f"Не удалось отправить часть {i+1}/{len(message_parts)} после всех попыток")
                    # Попробуем отправить упрощенное сообщение об ошибке только один раз
                    if i == len(message_parts) - 1:  # Только для последней части
                        try:
                            await send_message_safely(
                                bot=message.bot,
                                chat_id=message.chat.id,
                                text="⚠️ Часть ответа не была доставлена из-за сетевых проблем. Попробуйте задать вопрос ещё раз.",
                                max_retries=2
                            )
                        except:
                            pass
                    break  # Прерываем отправку остальных частей
            
            logger.info(f"Ответ отправлен пользователю {user_id}, частей: {len(message_parts)}")
        else:
            await message.answer(
                "Извините, произошла ошибка при обработке запроса. "
                "Попробуйте ещё раз позже."
            )
            logger.error(f"Не удалось получить ответ для пользователя {user_id}")
            
    except Exception as e:
        logger.error(f"Критическая ошибка при обработке сообщения: {str(e)}", exc_info=True)
        try:
            await message.answer(
                "Произошла ошибка при обработке вашего запроса. "
                "Попробуйте ещё раз позже."
            )
        except Exception as send_error:
            logger.error(f"Не удалось отправить сообщение об ошибке: {send_error}")


async def main():
    """Главная функция запуска бота"""
    logger.info("Запуск бота...")
    try:
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Ошибка при запуске бота: {str(e)}")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())

