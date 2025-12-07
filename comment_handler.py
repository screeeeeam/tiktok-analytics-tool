"""コメント返信処理モジュール"""
import asyncio
import json
import time
from pathlib import Path
from typing import List, Dict, Any, Set, Optional
from playwright.async_api import Page
from config import config
from utils.logger import logger
from utils.helpers import get_random_template, load_json_file, save_json_file
from anti_detection import AntiDetection

class CommentHandler:
    """コメント返信処理クラス"""
    
    def __init__(self):
        self.replied_comments_file = Path("replied_comments.json")
        self.replied_comment_ids: Set[str] = set()
        self.load_replied_comments()
    
    def load_replied_comments(self):
        """返信済みコメントIDを読み込む"""
        try:
            if self.replied_comments_file.exists():
                data = load_json_file(str(self.replied_comments_file))
                self.replied_comment_ids = set(data.get('comment_ids', []))
                logger.info(f"返信済みコメントを読み込みました: {len(self.replied_comment_ids)}件")
        except Exception as e:
            logger.error(f"返信済みコメントの読み込みエラー: {e}")
            self.replied_comment_ids = set()
    
    def save_replied_comments(self):
        """返信済みコメントIDを保存する"""
        try:
            data = {
                'comment_ids': list(self.replied_comment_ids),
                'updated_at': time.time()
            }
            save_json_file(str(self.replied_comments_file), data)
        except Exception as e:
            logger.error(f"返信済みコメントの保存エラー: {e}")
    
    def add_replied_comment(self, comment_id: str):
        """返信済みコメントIDを追加"""
        self.replied_comment_ids.add(comment_id)
        self.save_replied_comments()
    
    async def get_new_comments(self, page: Page, video_url: Optional[str] = None) -> List[Dict[str, Any]]:
        """新しいコメントを取得する"""
        try:
            new_comments = []
            
            # ビデオページに移動（URLが指定されている場合）
            if video_url:
                await page.goto(video_url, wait_until="networkidle", timeout=30000)
                await AntiDetection.random_wait(2, 4)
            
            # コメントセクションを開く
            try:
                comment_button = await page.wait_for_selector(
                    'button[data-e2e="comment-icon"], button[data-e2e="comment-button"]',
                    timeout=5000
                )
                if comment_button:
                    await comment_button.click()
                    await AntiDetection.random_wait(2, 3)
            except Exception:
                logger.debug("コメントボタンが見つかりませんでした")
                return []
            
            # コメントリストを取得
            comment_elements = await page.query_selector_all('[data-e2e="comment-item"], [class*="comment-item"]')
            
            for element in comment_elements[:20]:  # 最新20件をチェック
                try:
                    # コメントIDを取得
                    comment_id = await element.get_attribute('data-comment-id')
                    if not comment_id:
                        # 別の方法でIDを取得
                        comment_link = await element.query_selector('a[href*="/comment/"]')
                        if comment_link:
                            href = await comment_link.get_attribute('href')
                            if href:
                                comment_id = href.split('/')[-1]
                    
                    if not comment_id or comment_id in self.replied_comment_ids:
                        continue
                    
                    # コメントテキストを取得
                    comment_text_elem = await element.query_selector('[data-e2e="comment-level-1"], [class*="comment-text"]')
                    comment_text = ""
                    if comment_text_elem:
                        comment_text = await comment_text_elem.inner_text()
                    
                    # ユーザー名を取得
                    username_elem = await element.query_selector('a[href*="/@"]')
                    username = ""
                    if username_elem:
                        username = await username_elem.inner_text()
                    
                    if comment_id and comment_text:
                        new_comments.append({
                            'id': comment_id,
                            'text': comment_text.strip(),
                            'username': username.strip(),
                            'element': element
                        })
                except Exception as e:
                    logger.debug(f"コメント取得エラー: {e}")
                    continue
            
            return new_comments
        except Exception as e:
            logger.error(f"新しいコメントの取得エラー: {e}")
            return []
    
    async def reply_to_comment(self, page: Page, comment_element: Any, reply_text: str) -> bool:
        """コメントに返信する"""
        try:
            # 返信ボタンを探す
            reply_button = await comment_element.query_selector('button[data-e2e="reply-button"], button[aria-label*="返信"], button[aria-label*="Reply"]')
            
            if not reply_button:
                # コメント要素をクリックして返信オプションを表示
                await comment_element.click()
                await AntiDetection.random_wait(0.5, 1)
                reply_button = await page.query_selector('button[data-e2e="reply-button"], button[aria-label*="返信"], button[aria-label*="Reply"]')
            
            if not reply_button:
                logger.warning("返信ボタンが見つかりませんでした")
                return False
            
            # 返信ボタンをクリック
            await reply_button.click()
            await AntiDetection.random_wait(1, 2)
            
            # 返信入力欄を探す
            reply_input = await page.wait_for_selector(
                'textarea[data-e2e="reply-input"], textarea[placeholder*="返信"], textarea[placeholder*="Reply"]',
                timeout=5000
            )
            
            if not reply_input:
                logger.warning("返信入力欄が見つかりませんでした")
                return False
            
            # 返信テキストを入力
            await AntiDetection.human_like_type(page, reply_text, None)
            await AntiDetection.random_wait(1, 2)
            
            # 送信ボタンをクリック
            send_button = await page.query_selector('button[data-e2e="reply-send"], button[aria-label*="送信"], button[aria-label*="Send"]')
            if send_button:
                await send_button.click()
                await AntiDetection.random_wait(2, 3)
                logger.info(f"コメントに返信しました: {reply_text[:50]}...")
                return True
            else:
                # Enterキーで送信
                await page.keyboard.press("Enter")
                await AntiDetection.random_wait(2, 3)
                logger.info(f"コメントに返信しました（Enterキー）: {reply_text[:50]}...")
                return True
        except Exception as e:
            logger.error(f"コメント返信エラー: {e}")
            return False
    
    async def check_and_reply_comments(self, page: Page) -> int:
        """コメントをチェックして返信する"""
        if not config.auto_reply_enabled:
            return 0
        
        try:
            logger.info("コメントをチェック中...")
            
            # 現在のページのURLを取得
            current_url = page.url
            
            # 新しいコメントを取得
            new_comments = await self.get_new_comments(page, current_url if 'tiktok.com' in current_url else None)
            
            if not new_comments:
                logger.debug("新しいコメントはありません")
                return 0
            
            logger.info(f"{len(new_comments)}件の新しいコメントが見つかりました")
            
            replied_count = 0
            for comment in new_comments:
                try:
                    # 既に返信済みの場合はスキップ
                    if comment['id'] in self.replied_comment_ids:
                        continue
                    
                    # 返信テキストを生成
                    reply_text = get_random_template(config.reply_templates)
                    
                    # 返信を実行
                    success = await self.reply_to_comment(page, comment['element'], reply_text)
                    
                    if success:
                        self.add_replied_comment(comment['id'])
                        replied_count += 1
                        
                        # レート制限を避けるために待機
                        await AntiDetection.random_wait(5, 10)
                except Exception as e:
                    logger.error(f"コメント返信処理エラー: {e}")
                    continue
            
            logger.info(f"{replied_count}件のコメントに返信しました")
            return replied_count
        except Exception as e:
            logger.error(f"コメントチェック・返信エラー: {e}")
            return 0
    
    async def monitor_comments(self, page: Page):
        """コメントを継続的に監視する"""
        logger.info("コメント監視を開始しました")
        
        while True:
            try:
                await self.check_and_reply_comments(page)
                await asyncio.sleep(config.comment_check_interval)
            except KeyboardInterrupt:
                logger.info("コメント監視を停止しました")
                break
            except Exception as e:
                logger.error(f"コメント監視エラー: {e}")
                await asyncio.sleep(config.comment_check_interval)

