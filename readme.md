# Telegram Chat Recovery Tools

A comprehensive toolkit for recovering and replaying Telegram chat history from HTML backups. This repository contains two main tools: a backup parser and a Telegram bot for message restoration.

## Features

- **HTML Backup Parser**: Convert Telegram HTML exports into structured JSON format
- **Telegram Restoration Bot**: Replay chat history in any Telegram group or supergroup
- **Media Support**: Handle attachments from downloaded Telegram backups
- **Topic Support**: Works with both regular groups and supergroup topics
- **Adjustable Speed**: Control message sending delay to avoid rate limiting

## Installation

1. Clone this repository:
```bash
git clone https://github.com/yourusername/telegram-chat-recovery-tools.git
cd telegram-chat-recovery-tools
```

2. Install required dependencies:
```bash
pip install -r requirements.txt
```

## Tools Overview

### 1. HTML Backup Parser (`parse_html_backup.py`)

Converts Telegram HTML backups into JSON format for use with the restoration bot.

**Usage:**
```bash
python parse_html_backup.py <path_to_html_backup> <output_json_path>
```

**Arguments:**
- `path_to_html_backup`: Path to your Telegram HTML export file
- `output_json_path`: Path where the JSON backup will be saved

### 2. Telegram Restoration Bot (`backup_bot.py`)

A bot that reads the JSON backup and replays conversations in a Telegram group.

## Bot Setup

1. **Create a Telegram Bot**:
   - Message [@BotFather](https://t.me/BotFather) on Telegram
   - Create a new bot and copy the authentication token

2. **Configure Environment**:
   Create a `.env` file with the following variables:

```ini
TOKEN=your_bot_token_here
TOPIC_ID=None
JSON_BACKUP=path/to/your/backup.json
SENDING_DELAY=0.5
HTML_BACKUP_FOLDER=path/to/your/html_backup_folder
```

3. **Add Bot to Your Group**:
   - Add the bot as an administrator to your target group
   - Ensure it has permissions to send messages and media

## Bot Commands

- `/start` - Initialize the bot in the chat
- `/show <number>` - Send a specific message from the backup
- `/history` - Begin sending all messages from the backup
- `/settopic <id>` - Set target topic ID for supergroups (use `None` for regular groups)
- `/help` - Display help information

## Usage Guide

### Step 1: Export Telegram Data
1. In Telegram Desktop, go to Settings > Advanced > Export Telegram data
2. Select HTML format and include media files
3. Wait for Telegram to prepare your export and download it

### Step 2: Parse Your Backup
```bash
python parse_html_backup.py telegram_export.html chat_backup.json
```

### Step 3: Configure the Bot
1. Update the `.env` file with your bot token and paths
2. For supergroups, get the topic ID by forwarding a message from that topic to @RawDataBot

### Step 4: Run the Bot
```bash
python backup_bot.py
```

### Step 5: Control Restoration
- Use `/settopic <id>` to specify the target topic (if needed)
- Use `/history` to start the restoration process
- Use `/show <number>` to test specific messages

## Configuration Options

| Environment Variable | Description | Default |
|----------------------|-------------|---------|
| `TOKEN` | Your bot token from @BotFather | Required |
| `TOPIC_ID` | Topic ID for supergroups, or `None` for regular chats | `None` |
| `JSON_BACKUP` | Path to your JSON backup file | Required |
| `SENDING_DELAY` | Delay between messages (in seconds) | `0.5` |
| `HTML_BACKUP_FOLDER` | Path to folder containing media from HTML export | Required |

## Important Notes

- The bot must be an administrator in the target group
- For supergroups, enable "Topics" in group settings first
- Adjust `SENDING_DELAY` to avoid rate limiting (1.0+ seconds recommended for large backups)
- Media files must be in the expected folder structure from Telegram's export

## Planned Improvements

- Convert usernames from text to profile links
- Add automation script for parsing and restoration workflow
- Support for message formatting preservation
- Better error handling and resume functionality
- Progress tracking and estimation
- Web interface for configuration

## Frequently Asked Questions

**Q: Why can't the bot send messages?**
A: Ensure the bot has administrator privileges with message sending permissions.

**Q: How do I find the topic ID for a supergroup?**
A: Forward a message from that topic to @RawDataBot, it will show the topic_id in the response.

**Q: Media files aren't being sent, why?**
A: Check that the `HTML_BACKUP_FOLDER` path is correct and contains the media subfolders from your Telegram export.

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Contributing

Contributions, issues, and feature requests are welcome! Feel free to check [issues page](https://github.com/yourusername/telegram-chat-recovery-tools/issues).

## Support

If you encounter any problems or have questions, please open an issue on GitHub.

---

**Note**: This tool is for personal use only. Always respect privacy and terms of service when backing up and restoring chat data..