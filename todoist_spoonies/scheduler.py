import asyncio
import logging
import os
from datetime import datetime, timedelta, timezone

from records import (
    DailySummaryConfig,
    build_today_message,
    get_records_by_time,
    get_user_timezone,
)
from telegram import Bot

logger = logging.getLogger(__name__)


async def daily_summary_loop(bot: Bot):
    """Background loop that sends daily summary at configured time."""
    user_id = os.environ["TELEGRAM_USER_ID"]
    if user_id == "":
        logger.warning("TELEGRAM_USER_ID not set, the bot will not work!")
    while True:
        config = DailySummaryConfig.load()
        if not config.enabled:
            await asyncio.sleep(60)
            continue

        user_tz = get_user_timezone()
        now_utc = datetime.now(timezone.utc)
        now_tz = now_utc.astimezone(user_tz)
        target = now_tz.replace(
            hour=config.scheduled_time.hour,
            minute=config.scheduled_time.minute,
            second=0,
            microsecond=0,
        )
        if target <= now_tz:
            target = target + timedelta(days=1)

        wait_secs = (target.astimezone(timezone.utc) - now_utc).total_seconds()
        logger.info(
            f"Daily summary scheduled for {target} ({user_tz}), "
            f"sleeping {wait_secs:.0f}s"
        )
        await asyncio.sleep(wait_secs)

        today_tz = datetime.now(timezone.utc).astimezone(user_tz)
        day_start = today_tz.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = today_tz.replace(
            hour=23, minute=59, second=59, microsecond=999999
        )
        records = get_records_by_time(day_start, day_end, user_tz=user_tz)
        message = build_today_message(records)
        user = await bot.getChat(user_id)
        greetings_line = f"Hi {user.first_name} {user.last_name},\n"
        await bot.send_message(
            chat_id=user_id, text=greetings_line + message, parse_mode="MarkdownV2"
        )
        logger.info("Daily summary sent")
