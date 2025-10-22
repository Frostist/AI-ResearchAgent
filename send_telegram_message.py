import os
import asyncio
import telegram
import re

def format_research_content(content):
    """Convert markdown content to HTML entities for Telegram formatting."""
    # Convert markdown headers to bold
    content = re.sub(r'^# (.+)$', r'<b>\1</b>', content, flags=re.MULTILINE)
    content = re.sub(r'^## (.+)$', r'<b>\1</b>', content, flags=re.MULTILINE)
    content = re.sub(r'^### (.+)$', r'<b>\1</b>', content, flags=re.MULTILINE)
    
    # Convert markdown bold to HTML bold
    content = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', content)
    
    # Convert markdown italic to HTML italic
    content = re.sub(r'\*(.+?)\*', r'<i>\1</i>', content)
    
    # Convert markdown code blocks to HTML pre
    content = re.sub(r'```([^`]+)```', r'<pre>\1</pre>', content, flags=re.DOTALL)
    
    # Convert inline code to HTML code
    content = re.sub(r'`([^`]+)`', r'<code>\1</code>', content)
    
    # Convert markdown links to HTML links (basic support)
    content = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', content)
    
    # Convert markdown strikethrough to HTML strikethrough
    content = re.sub(r'~~(.+?)~~', r'<s>\1</s>', content)
    
    return content

async def send_telegram_message():
    """Sends a Telegram message with a link to the research file and the research content."""
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    research_file_url = os.environ.get("RESEARCH_FILE_URL")
    research_topic = os.environ.get("RESEARCH_TOPIC", "your topic") # Fallback topic

    if not bot_token or not chat_id or not research_file_url:
        print("Missing Telegram environment variables.")
        return

    bot = telegram.Bot(token=bot_token)
    
    # Send first message with link using HTML formatting
    message = f"<b>Research on {research_topic}</b> has been compiled. 🔬\n\nYou can view it here: {research_file_url}"
    await bot.send_message(chat_id=chat_id, text=message, parse_mode='HTML')
    print("First Telegram message sent.")
    
    # Read and send research.md content as second message
    try:
        with open("research.md", "r", encoding="utf-8") as f:
            research_content = f.read()
        
        # Format research content with HTML entities for better readability
        formatted_content = format_research_content(research_content)
        
        # Telegram has a message length limit of 4096 characters
        if len(formatted_content) <= 4096:
            await bot.send_message(chat_id=chat_id, text=formatted_content, parse_mode='HTML')
            print("Research content sent as second message.")
        else:
            # Split into chunks if content is too long
            chunks = [formatted_content[i:i+4096] for i in range(0, len(formatted_content), 4096)]
            for i, chunk in enumerate(chunks):
                chunk_message = f"<b>Part {i+1}/{len(chunks)}:</b>\n\n{chunk}"
                await bot.send_message(chat_id=chat_id, text=chunk_message, parse_mode='HTML')
            print(f"Research content sent in {len(chunks)} parts.")
    except FileNotFoundError:
        await bot.send_message(chat_id=chat_id, text="❌ <b>research.md</b> file not found.", parse_mode='HTML')
        print("research.md file not found.")
    except Exception as e:
        await bot.send_message(chat_id=chat_id, text=f"❌ <b>Error reading research file:</b> {str(e)}", parse_mode='HTML')
        print(f"Error reading research file: {str(e)}")

if __name__ == "__main__":
    asyncio.run(send_telegram_message())