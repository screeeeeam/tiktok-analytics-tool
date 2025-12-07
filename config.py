"""設定管理モジュール"""
import os
import json
from pathlib import Path
from dotenv import load_dotenv

# .envファイルを読み込む
load_dotenv()

# プロジェクトルートディレクトリ
ROOT_DIR = Path(__file__).parent

# 設定ファイルのパス
CONFIG_JSON_PATH = ROOT_DIR / "config.json"
COOKIES_FILE_PATH = ROOT_DIR / "cookies.json"
ENV_FILE_PATH = ROOT_DIR / ".env"

class Config:
    """アプリケーション設定クラス"""
    
    def __init__(self):
        self.load_config()
    
    def load_config(self):
        """設定ファイルを読み込む"""
        # config.jsonを読み込む
        if CONFIG_JSON_PATH.exists():
            with open(CONFIG_JSON_PATH, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
        else:
            # デフォルト設定
            config_data = self.get_default_config()
            self.save_config(config_data)
        
        # 設定を属性として設定
        self.wait_time_min = config_data.get('wait_time_min', 2)
        self.wait_time_max = config_data.get('wait_time_max', 8)
        self.scroll_delay_min = config_data.get('scroll_delay_min', 1)
        self.scroll_delay_max = config_data.get('scroll_delay_max', 3)
        self.video_watch_min = config_data.get('video_watch_min', 30)
        self.video_watch_max = config_data.get('video_watch_max', 120)
        self.comment_check_interval = config_data.get('comment_check_interval', 30)
        self.dm_check_interval = config_data.get('dm_check_interval', 30)
        self.max_retries = config_data.get('max_retries', 3)
        self.retry_delay = config_data.get('retry_delay', 5)
        
        # .envから読み込む
        self.tiktok_cookies = os.getenv('TIKTOK_COOKIES', '')
        self.reply_templates = json.loads(os.getenv('REPLY_TEMPLATES', '[]'))
        self.auto_reply_enabled = os.getenv('AUTO_REPLY_ENABLED', 'true').lower() == 'true'
    
    def save_config(self, config_data: dict):
        """設定を保存する"""
        with open(CONFIG_JSON_PATH, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, indent=2, ensure_ascii=False)
    
    @staticmethod
    def get_default_config() -> dict:
        """デフォルト設定を返す"""
        return {
            "wait_time_min": 2,
            "wait_time_max": 8,
            "scroll_delay_min": 1,
            "scroll_delay_max": 3,
            "video_watch_min": 30,
            "video_watch_max": 120,
            "comment_check_interval": 30,
            "dm_check_interval": 30,
            "max_retries": 3,
            "retry_delay": 5
        }

# グローバル設定インスタンス
config = Config()

