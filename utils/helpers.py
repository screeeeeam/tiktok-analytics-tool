"""ヘルパー関数"""
import random
import json
from typing import List, Dict, Any

def load_json_file(file_path: str) -> Dict[str, Any]:
    """JSONファイルを読み込む"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError:
        return {}

def save_json_file(file_path: str, data: Dict[str, Any]):
    """JSONファイルに保存する"""
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def get_random_template(templates: List[str]) -> str:
    """ランダムなテンプレートを返す"""
    if not templates:
        return "ありがとうございます！"
    return random.choice(templates)

def parse_cookies(cookie_string: str) -> List[Dict[str, Any]]:
    """Cookie文字列をパースする"""
    if not cookie_string:
        return []
    
    try:
        # JSON形式の場合はそのまま返す
        if cookie_string.strip().startswith('['):
            return json.loads(cookie_string)
        
        # セミコロン区切りの場合は変換
        cookies = []
        for item in cookie_string.split(';'):
            item = item.strip()
            if '=' in item:
                key, value = item.split('=', 1)
                cookies.append({
                    'name': key.strip(),
                    'value': value.strip(),
                    'domain': '.tiktok.com',
                    'path': '/'
                })
        return cookies
    except Exception:
        return []

