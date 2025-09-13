import os
import yt_dlp
import instaloader
from pytube import YouTube
from instaloader import Instaloader, Post, Profile, Story
from telegram import Update
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackContext
import cloudscraper
import re

# تنظیمات مربوط به ربات تلگرام
TOKEN = '8366813665:AAEAOZtEMXCa6ikEi5kCiQq8XiI6Kdl-tjA'

# دانلود ویدیو و MP3 از یوتیوب
def download_youtube(update: Update, context: CallbackContext, download_as_mp3=False):
    url = update.message.text
    try:
        if download_as_mp3:
            ydl_opts = {
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegAudioConvertor',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'quiet': True,
                'outtmpl': 'downloads/%(id)s.%(ext)s',
            }
        else:
            ydl_opts = {
                'format': 'best',
                'quiet': True,
                'outtmpl': 'downloads/%(id)s.%(ext)s',
            }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info_dict = ydl.extract_info(url, download=True)
            file_path = ydl.prepare_filename(info_dict)
            file_type = 'audio' if download_as_mp3 else 'video'
            update.message.reply_text(f"در حال ارسال فایل {file_type}: {info_dict['title']}")
            with open(file_path, 'rb') as f:
                if file_type == 'audio':
                    update.message.reply_audio(f)
                else:
                    update.message.reply_video(f)
            os.remove(file_path)
    except Exception as e:
        update.message.reply_text(f"خطا در دانلود یوتیوب: {str(e)}")

# دانلود ویدیو و MP3 از اینستاگرام
def download_instagram(update: Update, context: CallbackContext, download_as_mp3=False):
    url = update.message.text
    loader = Instaloader()
    try:
        if 'story' in url:
            profile_name = url.split("/")[-2]
            profile = Profile.from_username(loader.context, profile_name)
            stories = loader.get_stories(userids=[profile.userid])
            for story in stories:
                for item in story.get_items():
                    loader.download_storyitem(item, 'downloads/')
                    # فرض کنید که فقط تصاویر و ویدیوها دانلود می‌شوند
                    update.message.reply_text(f"در حال ارسال استوری از {profile_name}")
                    with open(f"downloads/{item.filename}.jpg", 'rb') as f:
                        update.message.reply_photo(f)
        else:
            post = Post.from_shortcode(loader.context, url.split("/")[-2])
            post.download(download_dir="downloads/")
            post_file = os.path.join("downloads", post.shortcode + ".jpg")
            update.message.reply_text(f"در حال ارسال پست اینستاگرام")
            with open(post_file, 'rb') as f:
                update.message.reply_photo(f)
            os.remove(post_file)
    except Exception as e:
        update.message.reply_text(f"خطا در دانلود از اینستاگرام: {str(e)}")

# دانلود MP3 از سندکلود
def download_soundcloud(update: Update, context: CallbackContext):
    url = update.message.text
    scraper = cloudscraper.create_scraper()
    try:
        # استخراج لینک دانلود از سندکلود (بسته به نوع فایل)
        response = scraper.get(url).text
        match = re.search(r'"streaming_url":"(https://.*?\.mp3)', response)
        if match:
            download_url = match.group(1)
            file_name = "downloads/soundcloud.mp3"
            with scraper.get(download_url, stream=True) as r:
                with open(file_name, 'wb') as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        f.write(chunk)
            update.message.reply_text("در حال ارسال فایل صوتی از سندکلود")
            with open(file_name, 'rb') as f:
                update.message.reply_audio(f)
            os.remove(file_name)
        else:
            update.message.reply_text("لینک سندکلود معتبر نیست.")
    except Exception as e:
        update.message.reply_text(f"خطا در دانلود از سندکلود: {str(e)}")

# پردازش لینک‌ها
def handle_message(update: Update, context: CallbackContext):
    url = update.message.text
    if 'youtube.com' in url or 'youtu.be' in url:
        if 'mp3' in url:
            download_youtube(update, context, download_as_mp3=True)
        else:
            download_youtube(update, context)
    elif 'instagram.com' in url:
        if 'story' in url:
            download_instagram(update, context)
        else:
            download_instagram(update, context)
    elif 'soundcloud.com' in url:
        download_soundcloud(update, context)
    else:
        update.message.reply_text("لینک پشتیبانی نشده است!")

def main():
    updater = Updater(TOKEN, use_context=True)
    dispatcher = updater.dispatcher

    dispatcher.add_handler(MessageHandler(Filters.text & ~Filters.command, handle_message))

    updater.start_polling()
    updater.idle()

if __name__ == '__main__':
    main()

