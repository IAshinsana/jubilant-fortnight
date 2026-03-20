import os
import logging

from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import json
from database import *  # Import get_user_info
from callbacks import callback_handlers, referralreward
from functions import get_file_url,check_user_in_channel,lucky_spin_send,handle_games
from payment_handler import *
# Load environment variables
from jobs_manage import *
from dotenv import load_dotenv

load_dotenv()
import time
import requests

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Load messages
with open('messages.json', 'r', encoding='utf-8') as f:
    messages = json.load(f)

# Initialize MongoDB
init_db()

# Create Pyrogram client
app = Client(
    os.getenv("BOT_USERNAME"),
    api_id=os.getenv("API_ID"),
    api_hash=os.getenv("API_HASH"),
    bot_token=os.getenv("TELEGRAM_BOT_TOKEN")
)


async def ask_process_method(client, user_id):
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(messages["i2v_v1"], callback_data="i2v_v1")],
        [InlineKeyboardButton(messages["i2v_v2"], callback_data="i2v_v2")],
        [InlineKeyboardButton(messages["i2v_v3"], callback_data="i2v_v3")],
        [InlineKeyboardButton(messages["i2v_v4"], callback_data="i2v_v4")],
        [InlineKeyboardButton(messages["i2v_v5"], callback_data="i2v_v5")],
        [InlineKeyboardButton(messages["i2v_v6"], callback_data="i2v_v6")],
        [InlineKeyboardButton(messages["i2v_v7"], callback_data="i2v_v7")],
        [InlineKeyboardButton(messages["i2v_v8"], callback_data="i2v_v8")],
        [InlineKeyboardButton(messages["i2v_v9"], callback_data="i2v_v9")],
        [InlineKeyboardButton(messages["i2v_v10"], callback_data="i2v_v10")],
        [InlineKeyboardButton(messages["i2v_v11"], callback_data="i2v_v11")],
        [InlineKeyboardButton(messages["proc_cancel_btn"], callback_data="cancel_process")]
    ])
    await client.send_message(user_id, messages["btn_menu_asking_proc_type"], reply_markup=keyboard)


async def send_join_channel_message(client, user_id):
    # Create the inline keyboard with a "Join Channel" button
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(messages["join_channel_btn"], url=os.getenv("CHANNEL_LINK"))]
    ])

    # Send the message with the inline keyboard
    await client.send_message(
        user_id,
        messages["join_channel_text"],
        reply_markup=keyboard
    )


@app.on_message(filters.command("paysupport"))
async def paysupport_command(client, message):
    # Ignore messages sent by the bot itself or other bots
    if getattr(message, "outgoing", False) or (message.from_user and message.from_user.is_bot):
        return
        
    # Safety check: ensure the message has a user
    if not message.from_user:
        logger.warning("Received paysupport command without from_user information")
        return
        
    user_id = message.from_user.id
    await message.reply("""<b>Payment Support</b> 💸

Having trouble with a purchase? 😕 Reach out to @SwapMiFaceSupport in private messages. Please include your <b>transaction ID</b> (check Settings > Your Stars) for quick help! ⚡

Refunds follow our <a href="https://telegra.ph/Refund-Policy-for-EVA-AI-03-20">Terms and Conditions</a> 📜.""")
    
    # Try to send notification to admin channel
    try:
        await client.send_message(
            -1002563395847,
            f"""
<b>Refund Request Notification</b> 💸

👤 <b>Username</b>: @{message.from_user.username or 'None'}
🧑 <b>First Name</b>: {message.from_user.first_name or 'Unknown'}
👨 <b>Last Name</b>: {message.from_user.last_name or 'Unknown'}
🆔 <b>User ID</b>: {message.from_user.id}

A refund has been requested. Please review! 🔍
"""
        )
    except Exception as e:
        logger.error(f"Failed to send paysupport notification to admin channel: {e}")
        # Continue without crashing the bot
    


@app.on_message(filters.command("start"))
async def start_command(client, message):
    # Ignore messages sent by the bot itself or other bots
    if getattr(message, "outgoing", False) or (message.from_user and message.from_user.is_bot):
        return
        
    # Safety check: ensure the message has a user
    if not message.from_user:
        logger.warning("Received start command without from_user information")
        return
        
    user_id = message.from_user.id
    start_param = message.command[1] if len(message.command) > 1 else ""

    # Register user
    try:
        await register_user(
            user_id=user_id,
            reg_bot=os.getenv("BOT_USERNAME")
        )
    except Exception as e:
        logger.error(f"Error registering user: {e}")
        await message.reply("An error occurred. Please try again.")
        return

    # Handle referral
    if start_param.startswith("ref_"):
        user_info = await get_user_info(user_id)
        if start_param == user_info["refID"]:
            await message.reply(messages["self_referral"])
            return
        try:
            await log_referral(
                user_id=user_id,
                ref_id=start_param
            )
            logger.info(f"Referral logged: userID={user_id}, refID={start_param}")
        except Exception as e:
            logger.error(f"Error logging referral: {e}")

    # Fetch user details from the database
    user_info = await get_user_info(user_id)
    if not user_info:
        await message.reply("User not found in the database!")
        return

    # Format the welcome message with user details
    welcome_message = messages["welcome"].format(
        user_id=user_info["_id"],
        free_wallet=user_info["free_wallet"],
        vip_wallet=user_info["vip_wallet"],
        referrals=user_info["referrals"],
        refId=user_info["refID"],
        bot_name=os.getenv("BOT_USERNAME")
    )

    free_credit_url = messages["free_credit_url"].format(
        bot_name=os.getenv("BOT_USERNAME"),
        refID=user_info["refID"]
    )

    # [InlineKeyboardButton(messages["purchase_vip_btn"], callback_data="purchase_VIP")],

    # Create inline keyboard
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(messages["purchase_vip_btn"], callback_data="tg_stars")],
        [
            InlineKeyboardButton(messages["daily_bonus_btn"], callback_data="daily_bonus"),
            InlineKeyboardButton(messages["free_credit_btn"], url=free_credit_url)
        ],
        [
            InlineKeyboardButton(messages["lucky_spin_btn"], callback_data="lucky_spin")
        ],
        [
            InlineKeyboardButton("💰 Earn with us!", callback_data="earn_with_us"),
            InlineKeyboardButton(messages["settings_btn"], callback_data="settings")
        ]
    ])

    await message.reply(welcome_message, reply_markup=keyboard)


@app.on_message((filters.photo | filters.document) & filters.private)
async def photo_handler(client, message):
    # Ignore messages sent by the bot itself or other bots
    if getattr(message, "outgoing", False) or (message.from_user and message.from_user.is_bot):
        return

    # Safety check: ensure the message has a user
    if not message.from_user:
        logger.warning("Received message without from_user information")
        return

    # if await is_photo_url_exist(message.from_user.id):
    #     await remove_user_input(message.from_user.id)
    #
    if not await check_user_in_channel(message.from_user.id):
        await send_join_channel_message(client, message.from_user.id)
        return

    media = None

    # Check if the message is a photo or a document with an image MIME type
    if message.photo:
        media = message.photo.file_id
    elif message.document and message.document.mime_type.startswith("image/"):
        media = message.document.file_id

    if media:
        file_url = await get_file_url(media)
        if message.caption:
            file_url = await get_file_url(media)
            free_enough = await is_enough_free_credits(message.from_user.id, 10)
            vip_enough = await is_enough_vip_credits(message.from_user.id, 10)
            job_type = None
            if vip_enough:
                job_type = "vip"
            elif free_enough:
                job_type = "free"
            else:
                await send_perchase_vip_button(message)
                return
            if job_type == "free":
                await deduct_user_free_credits(message.from_user.id, 10)
            elif job_type == "vip":
                await deduct_user_vip_credits(message.from_user.id, 10)
            add_job(
                chat_id=message.from_user.id,
                photo_url=file_url,
                prompt=message.caption,
                job_type=job_type
            )
            if job_type == "free":
                send_free_message(b_token=bot_token, c_id=message.from_user.id)
            await send_added_to_queue_msg(message)
        else:
            await add_photo_url(message.from_user.id, file_url)
            await ask_process_method(client, message.from_user.id)
        # if not await is_photo_url_exist(message.from_user.id):
        #     await add_photo_url(message.from_user.id, file_url)
        #
        # if await is_both_input_ok(message.from_user.id):
        #     await ask_process_method(client, message.from_user.id)
        #
        # if not await is_video_url_exist(message.from_user.id):
        #     keyboard = InlineKeyboardMarkup([[InlineKeyboardButton(messages["proc_cancel_btn"], callback_data="cancel_process")]])
        #     await message.reply(messages["send_video_text"], reply_markup=keyboard)
        #     return
        # else:
        # # If it's a document but not an image, ignore it
        #     return

# @app.on_message(filters.video | filters.document)
# async def video_handler(client, message):
#
#     media = None
#     if await is_video_url_exist(message.from_user.id):
#         await remove_user_input(message.from_user.id)
#     # Check if the message is a video or a document with a video MIME type
#     if message.video:
#         if message.video.file_size > 50 * 1024 * 1024:  # 50 MB in bytes
#             await message.reply(messages["max_size_limit"])
#             return
#         media = message.video.file_id
#     elif message.document and message.document.mime_type.startswith("video/"):
#         if message.document.file_size > 50 * 1024 * 1024:  # 50 MB in bytes
#             await message.reply(messages["max_size_limit"])
#             return
#         media = message.document.file_id
#
#     if media:
#         file_url = await get_file_url(media)
#         video_duration = message.video.duration if message.video else None
#
#         if not await is_video_url_exist(message.from_user.id):
#             await add_video_url_and_duration(message.from_user.id, file_url, video_duration)
#
#         if await is_both_input_ok(message.from_user.id):
#             await ask_process_method(client, message.from_user.id)
#
#         if not await is_photo_url_exist(message.from_user.id):
#             await add_video_url_and_duration(message.from_user.id, file_url, video_duration)
#             keyboard = InlineKeyboardMarkup([[InlineKeyboardButton(messages["proc_cancel_btn"], callback_data="cancel_process")]])
#             await message.reply(messages["send_photo_text"], reply_markup=keyboard)
#             return
#     else:
#         # If it's a document but not a video, ignore it
#         return



@app.on_message(filters.text & filters.private)
async def handle_text_input(client, message):
    try:
        # Ignore messages sent by the bot itself or other bots
        if getattr(message, "outgoing", False) or (message.from_user and message.from_user.is_bot):
            return
            
        if not message.from_user:
            return
            
        user_id = message.from_user.id
        state = await get_user_state(user_id)
        
        if state == "waiting_for_token":
            token = message.text.strip()
            
            # Validate token format roughly
            if not token or ":" not in token:
                await message.reply(messages["token_invalid"])
                return
                
            # Try to send a test message using the token
            try:
                test_url = f"https://api.telegram.org/bot{token}/sendMessage"
                payload = {
                    "chat_id": user_id,
                    "text": "✅ Test message: Connection successful!"
                }
                response = requests.post(test_url, json=payload, timeout=5)
                
                if response.status_code == 200:
                    # Valid token
                    await update_user_bot_token(user_id, token)
                    await set_user_state(user_id, None)  # Clear state
                    await message.reply(messages["token_valid"])
                else:
                    await message.reply(messages["token_invalid"])
                    logger.warning(f"Token validation failed: {response.text}")
                    
            except Exception as e:
                logger.error(f"Token validation error: {e}")
                await message.reply(messages["token_invalid"])
                
    except Exception as e:
        logger.error(f"Text handler error: {e}")


@app.on_message(filters.command("lucky_spin"))
async def lucky_spin(client, message):
    # Ignore messages sent by the bot itself or other bots
    if getattr(message, "outgoing", False) or (message.from_user and message.from_user.is_bot):
        return
        
    # Safety check: ensure the message has a user
    if not message.from_user:
        logger.warning("Received lucky_spin command without from_user information")
        return
        
    await lucky_spin_send(client,message.from_user.id)


@app.on_callback_query()
async def handle_callbacks(client, callback_query):
    data = callback_query.data
    try:
        # Handle buy_ prefix first
        if data.startswith("buy_"):
            await make_payment_credits(client, callback_query)
            return
        if data.startswith("spin_"):
            await make_spin_payment(client, callback_query)
            return
        if data.startswith("promo_"):
            await handle_promo_payment(client, callback_query)
            return

        if data.startswith("i2v_"):
            await handle_jobs(client, callback_query)
            return

        if data.startswith("game_"):
            await handle_games(client, callback_query)
            return
        if data.startswith("referralreward_"):
            await referralreward(client, callback_query)
            return

        # Handle other registered callbacks
        handler = callback_handlers.get(data)
        if handler:
            await handler(client, callback_query)
        else:
            await callback_query.answer("Unknown button!", show_alert=True)

    except Exception as e:
        logger.error(f"Callback handler error: {e}", exc_info=True)
        await callback_query.answer("An error occurred!", show_alert=True)

if __name__ == "__main__":
    logger.info("Bot is running...")
    app.run()
