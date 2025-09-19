import os
import json
import logging
import asyncio
from telegram import Update
from telegram.ext import Application, CommandHandler, CallbackContext

from config import TOKEN, TOPIC_ID, JSON_BACKUP, SENDING_DELAY ,HTML_BACKUP_FOLDER

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class BackupBot:
    def __init__(self, token: str, backup_folder: str = "ChatExport_2025-09-17", topic_id: int = None):
        self.application = Application.builder().token(token).build()
        self.backup_folder = backup_folder
        self.parsed_messages = []
        self.message_id_map = {}  # Maps parsed message index -> Telegram message ID
        self.topic_id = topic_id  # Topic ID for supergroups
        
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("show", self.show_message))
        self.application.add_handler(CommandHandler("history", self.send_history))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("settopic", self.set_topic_command))
        
    async def set_topic_command(self, update: Update, context: CallbackContext):
        if update.message.reply_to_message:
            self.topic_id = update.message.reply_to_message.message_thread_id
            await update.message.reply_text(
                f"Topic ID set to: {self.topic_id}",
                message_thread_id=self.topic_id
            )
        elif context.args:
            try:
                self.topic_id = int(context.args[0])
                await update.message.reply_text(
                    f"Topic ID set to: {self.topic_id}",
                    message_thread_id=self.topic_id
                )
            except ValueError:
                await update.message.reply_text(
                    "Please provide a valid topic ID number",
                    message_thread_id=self.topic_id
                )
        else:
            await update.message.reply_text(
                "Usage: /settopic <topic_id> or reply to a message in the target topic with /settopic",
                message_thread_id=self.topic_id
            )

    async def start_command(self, update: Update, context: CallbackContext):
        welcome_text = (
            "Welcome to Backup Bot!\n\n"
            "Commands:\n"
            "/start - Welcome message\n"
            "/show <number> - Show specific message (0 to {})\n"
            "/history - Send complete message history\n"
            "/settopic <id> - Set target topic ID\n"
            "/help - Help information\n\n"
            "Current topic ID: {}"
        ).format(len(self.parsed_messages) - 1, self.topic_id or "Not set")

        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=welcome_text,
            message_thread_id=self.topic_id
        )

    async def help_command(self, update: Update, context: CallbackContext):
        help_text = (
            "Backup Bot Help\n\n"
            "Commands:\n"
            "/start - Welcome message\n"
            "/show <number> - Show message with specified index (0 to {})\n"
            "/history - Send complete message history\n"
            "/settopic <id> - Set target topic ID\n"
            "/help - This help message\n\n"
            "Total messages loaded: {}\n"
            "Current topic ID: {}"
        ).format(len(self.parsed_messages) - 1, len(self.parsed_messages), self.topic_id or "Not set")

        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=help_text,
            message_thread_id=self.topic_id
        )

    async def show_message(self, update: Update, context: CallbackContext):
        try:
            message_index = int(context.args[0]) if context.args else 0
            if 0 <= message_index < len(self.parsed_messages):
                message_data = self.parsed_messages[message_index]
                await self.send_complete_message(update, context, message_data, message_index)
            else:
                await update.message.reply_text(
                    f"Invalid message index. Please use 0 to {len(self.parsed_messages) - 1}"
                )
        except (IndexError, ValueError):
            await update.message.reply_text(
                f"Please provide a valid message index: /show 0 to {len(self.parsed_messages) - 1}"
            )

    async def send_history(self, update: Update, context: CallbackContext):
            chat_id = update.effective_chat.id

            if self.topic_id is None:
                await update.message.reply_text(
                    "Please set a topic ID first using /settopic <topic_id>"
                )
                return

            total_messages = len(self.parsed_messages)
            await context.bot.send_message(
                chat_id=chat_id,
                text=f"Sending {total_messages} messages from history. This may take a while.",
                message_thread_id=self.topic_id
            )

            self.message_id_map = {}

            for i, message_data in enumerate(self.parsed_messages):
                try:
                    await asyncio.sleep(SENDING_DELAY)  # Add a delay to avoid hitting Telegram's rate limits

                    await self.send_complete_message(update, context, message_data, i)

                    logger.info(f"Successfully sent message {i+1}/{total_messages}")
                except Exception as e:
                    logger.error(f"Error sending message {i}: {e}")
                    continue

            await context.bot.send_message(
                chat_id=chat_id,
                text="Message history has been successfully sent.",
                message_thread_id=self.topic_id
            )
        

    async def send_complete_message(self, update: Update, context: CallbackContext, message_data: dict, message_index: int):
        chat_id = update.effective_chat.id
        
        reply_to_message_id = self.get_reply_target(message_index)
        
        await self.send_regular_message(update, context, message_data, message_index, reply_to_message_id)

    def get_reply_target(self, current_index: int) -> int:
        message_data = self.parsed_messages[current_index]
        if message_data.get('reply_to'):
            if current_index > 0:
                return self.message_id_map.get(current_index - 1)
        return None

    async def send_regular_message(self, update: Update, context: CallbackContext, message_data: dict, message_index: int, reply_to_message_id: int):
        chat_id = update.effective_chat.id
        has_text = bool(message_data.get('text'))
        has_media = bool(message_data.get('media'))
        has_poll = bool(message_data.get('poll'))
        
        if has_poll:
            message_text = self.format_poll_message(message_data)
            sent_message = await context.bot.send_message(
                chat_id=chat_id,
                text=message_text,
                parse_mode='Markdown',
                reply_to_message_id=reply_to_message_id,
                message_thread_id=self.topic_id
            )
            self.message_id_map[message_index] = sent_message.message_id
            return
        
        if has_media:
            media_list = message_data['media']
            main_media = [m for m in media_list if '_thumb' not in m.get('url', '') and '_thumb' not in m.get('href', '')]
            
            for i, media in enumerate(main_media):
                media_type = media.get('type', 'file')
                file_path = media.get('url', '') or media.get('href', '')
                
                if file_path:
                    full_path = f"{self.backup_folder}/{file_path}"
                    
                    if os.path.exists(full_path):
                        try:
                            caption_text = self.format_caption(message_data) if has_text and i == 0 else None
                            
                            reply_id = reply_to_message_id if i == 0 else None
                            
                            send_kwargs = {
                                'chat_id': chat_id,
                                'reply_to_message_id': reply_id,
                                'message_thread_id': self.topic_id
                            }
                            
                            if media_type in ['image', 'photo']:
                                send_kwargs['photo'] = open(full_path, 'rb')
                                send_kwargs['caption'] = caption_text
                                send_kwargs['parse_mode'] = 'Markdown' if caption_text else None
                                sent_message = await context.bot.send_photo(**send_kwargs)
                                
                            elif media_type == 'video':
                                send_kwargs['video'] = open(full_path, 'rb')
                                send_kwargs['caption'] = caption_text
                                send_kwargs['parse_mode'] = 'Markdown' if caption_text else None
                                sent_message = await context.bot.send_video(**send_kwargs)
                                
                            elif media_type == 'voice':
                                send_kwargs['voice'] = open(full_path, 'rb')
                                send_kwargs['caption'] = caption_text
                                send_kwargs['parse_mode'] = 'Markdown' if caption_text else None
                                sent_message = await context.bot.send_voice(**send_kwargs)
                                
                            elif media_type == 'round_video':
                                send_kwargs['video_note'] = open(full_path, 'rb')
                                sent_message = await context.bot.send_video_note(**send_kwargs)
                                if has_text and i == 0:
                                    await context.bot.send_message(
                                        chat_id=chat_id,
                                        text=self.format_text_only(message_data),
                                        parse_mode='Markdown',
                                        reply_to_message_id=sent_message.message_id,
                                        message_thread_id=self.topic_id
                                    )
                            else:
                                send_kwargs['document'] = open(full_path, 'rb')
                                send_kwargs['caption'] = caption_text
                                send_kwargs['parse_mode'] = 'Markdown' if caption_text else None
                                sent_message = await context.bot.send_document(**send_kwargs)
                            
                            if i == 0:
                                self.message_id_map[message_index] = sent_message.message_id
                            
                        except Exception as e:
                            logger.error(f"ERROR sending media {full_path}: {e}")
        else:
            if has_text:
                sent_message = await context.bot.send_message(
                    chat_id=chat_id,
                    text=self.format_text_only(message_data),
                    parse_mode='Markdown',
                    reply_to_message_id=reply_to_message_id,
                    message_thread_id=self.topic_id  # Add topic ID here
                )
                self.message_id_map[message_index] = sent_message.message_id

    def format_poll_message(self, message_data: dict) -> str:
        lines = []

        if message_data.get('date') and message_data.get('sender'):
            sender = self.escape_sender_name(message_data['sender'])
            lines.append(f"**{message_data['date']}** | **{sender}**")
        elif message_data.get('date'):
            lines.append(f"**{message_data['date']}**")
        elif message_data.get('sender'):
            sender = self.escape_sender_name(message_data['sender'])
            lines.append(f"**{sender}**")

        poll_data = message_data.get('poll', {})
        question = poll_data.get('question', 'Poll')
        lines.append(f"\n**📊 {question}**")

        options = poll_data.get('options', [])
        if options:
            lines.append("\n**Results:**")
            for option in options:
                option_text = option.get('text', '')
                percentage = option.get('percentage')
                voters = option.get('voters')

                if percentage is not None and voters is not None:
                    lines.append(f"• {option_text} - {percentage}% ({voters} votes)")
                elif percentage is not None:
                    lines.append(f"• {option_text} - {percentage}%")
                elif voters is not None:
                    lines.append(f"• {option_text} - {voters} votes")
                else:
                    lines.append(f"• {option_text}")

        total_voters = poll_data.get('total_voters')
        is_quiz = poll_data.get('is_quiz', False)

        poll_type = "Quiz" if is_quiz else "Poll"
        lines.append(f"\n_{poll_type}_")

        if total_voters is not None:
            lines.append(f"**Total voters:** {total_voters}")

        if is_quiz:
            correct_options = [i for i, opt in enumerate(options) if opt.get('is_correct')]
            if correct_options:
                correct_text = ", ".join([f"Option {i+1}" for i in correct_options])
                lines.append(f"**Correct answer:** {correct_text}")

        return "\n".join(lines)

    def escape_sender_name(self, sender_name: str) -> str:
        if not sender_name:
            return ""

        escaped = sender_name
        for char in ['*', '_', '`', '[', ']', '(', ')', '~', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']:
            escaped = escaped.replace(char, f'\\{char}')

        return escaped

    def format_caption(self, message_data: dict) -> str:
        lines = []

        if message_data.get('date') and message_data.get('sender'):
            sender = self.escape_sender_name(message_data['sender'])
            lines.append(f"**{message_data['date']}** | **{sender}**")
        elif message_data.get('date'):
            lines.append(f"**{message_data['date']}**")
        elif message_data.get('sender'):
            sender = self.escape_sender_name(message_data['sender'])
            lines.append(f"**{sender}**")

        if message_data.get('text'):
            text = message_data['text']
            text = text.replace('*', '\\*').replace('_', '\\_').replace('`', '\\`')
            if len(text) > 800:
                text = text[:800] + "..."
            lines.append(f"\n{text}")

        return "\n".join(lines)

    def format_text_only(self, message_data: dict) -> str:
        lines = []

        if message_data.get('date') and message_data.get('sender'):
            sender = self.escape_sender_name(message_data['sender'])
            lines.append(f"**{message_data['date']}** | **{sender}**")
        elif message_data.get('date'):
            lines.append(f"**{message_data['date']}**")
        elif message_data.get('sender'):
            sender = self.escape_sender_name(message_data['sender'])
            lines.append(f"**{sender}**")

        if message_data.get('text'):
            text = message_data['text']
            text = text.replace('*', '\\*').replace('_', '\\_').replace('`', '\\`')
            lines.append(f"\n{text}")

        return "\n".join(lines)

    def load_messages(self, json_file: str):
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                self.parsed_messages = json.load(f)
            logger.info(f"Loaded {len(self.parsed_messages)} messages from {json_file}")
        except Exception as e:
            logger.error(f"Error loading messages: {e}")
            self.parsed_messages = []

    def run(self):
        logger.info("Bot is starting...")
        self.application.run_polling()

if __name__ == "__main__":
    BOT_TOKEN     = TOKEN
    TOPIC_ID      = TOPIC_ID
    JSON_FILE     = JSON_BACKUP
    BACKUP_FOLDER = HTML_BACKUP_FOLDER
    
    bot = BackupBot(BOT_TOKEN, BACKUP_FOLDER, TOPIC_ID)
    bot.load_messages(JSON_FILE)
    bot.run()
