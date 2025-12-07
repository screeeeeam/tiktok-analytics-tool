"""DM返信処理モジュール"""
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

class DMHandler:
    """DM返信処理クラス"""
    
    def __init__(self):
        self.replied_dms_file = Path("replied_dms.json")
        self.replied_dm_ids: Set[str] = set()
        self.load_replied_dms()
    
    def load_replied_dms(self):
        """返信済みDM IDを読み込む"""
        try:
            if self.replied_dms_file.exists():
                data = load_json_file(str(self.replied_dms_file))
                self.replied_dm_ids = set(data.get('dm_ids', []))
                logger.info(f"返信済みDMを読み込みました: {len(self.replied_dm_ids)}件")
        except Exception as e:
            logger.error(f"返信済みDMの読み込みエラー: {e}")
            self.replied_dm_ids = set()
    
    def save_replied_dms(self):
        """返信済みDM IDを保存する"""
        try:
            data = {
                'dm_ids': list(self.replied_dm_ids),
                'updated_at': time.time()
            }
            save_json_file(str(self.replied_dms_file), data)
        except Exception as e:
            logger.error(f"返信済みDMの保存エラー: {e}")
    
    def add_replied_dm(self, dm_id: str):
        """返信済みDM IDを追加"""
        self.replied_dm_ids.add(dm_id)
        self.save_replied_dms()
    
    async def navigate_to_messages(self, page: Page) -> bool:
        """メッセージページに移動する"""
        try:
            # メッセージアイコンをクリック
            message_icon = await page.wait_for_selector(
                'a[href*="/messages"], a[data-e2e="nav-message-icon"]',
                timeout=10000
            )
            
            if message_icon:
                await message_icon.click()
                await AntiDetection.random_wait(3, 5)
                
                # メッセージページが読み込まれるまで待機
                await page.wait_for_load_state("networkidle", timeout=30000)
                await AntiDetection.random_wait(2, 3)
                return True
            else:
                # 直接URLに移動
                await page.goto("https://www.tiktok.com/messages", wait_until="networkidle", timeout=30000)
                await AntiDetection.random_wait(2, 3)
                return True
        except Exception as e:
            logger.error(f"メッセージページへの移動エラー: {e}")
            return False
    
    async def get_new_dms(self, page: Page) -> List[Dict[str, Any]]:
        """新しいDMを取得する"""
        try:
            new_dms = []
            
            # メッセージページに移動
            if not await self.navigate_to_messages(page):
                return []
            
            # メッセージリストを取得
            # TikTokのメッセージUIは動的に読み込まれるため、複数のセレクタを試す
            message_selectors = [
                '[data-e2e="message-item"]',
                '[class*="message-item"]',
                '[class*="conversation-item"]',
                'div[role="listitem"]'
            ]
            
            message_elements = []
            for selector in message_selectors:
                elements = await page.query_selector_all(selector)
                if elements:
                    message_elements = elements
                    break
            
            if not message_elements:
                logger.debug("メッセージ要素が見つかりませんでした")
                return []
            
            # 各メッセージをチェック
            for element in message_elements[:10]:  # 最新10件をチェック
                try:
                    # 未読バッジを確認
                    unread_badge = await element.query_selector('[class*="unread"], [class*="badge"], [data-e2e="unread-badge"]')
                    if not unread_badge:
                        continue
                    
                    # メッセージIDを取得
                    dm_id = await element.get_attribute('data-message-id')
                    if not dm_id:
                        # リンクからIDを取得
                        link = await element.query_selector('a[href*="/messages/"]')
                        if link:
                            href = await link.get_attribute('href')
                            if href:
                                dm_id = href.split('/')[-1]
                    
                    if not dm_id or dm_id in self.replied_dm_ids:
                        continue
                    
                    # ユーザー名を取得
                    username_elem = await element.query_selector('a[href*="/@"]')
                    username = ""
                    if username_elem:
                        username = await username_elem.inner_text()
                    
                    # 最新メッセージのプレビューを取得
                    message_preview_elem = await element.query_selector('[class*="message-preview"], [class*="last-message"]')
                    message_preview = ""
                    if message_preview_elem:
                        message_preview = await message_preview_elem.inner_text()
                    
                    if dm_id:
                        new_dms.append({
                            'id': dm_id,
                            'username': username.strip(),
                            'preview': message_preview.strip(),
                            'element': element
                        })
                except Exception as e:
                    logger.debug(f"DM取得エラー: {e}")
                    continue
            
            return new_dms
        except Exception as e:
            logger.error(f"新しいDMの取得エラー: {e}")
            return []
    
    async def open_dm_conversation(self, page: Page, dm_element: Any) -> bool:
        """DM会話を開く"""
        try:
            # DM要素をクリック
            await dm_element.click()
            await AntiDetection.random_wait(2, 4)
            
            # 会話が読み込まれるまで待機
            await page.wait_for_load_state("networkidle", timeout=30000)
            await AntiDetection.random_wait(1, 2)
            return True
        except Exception as e:
            logger.error(f"DM会話を開くエラー: {e}")
            return False
    
    async def reply_to_dm(self, page: Page, reply_text: str) -> bool:
        """DMに返信する"""
        try:
            # メッセージ入力欄を探す
            input_selectors = [
                'textarea[data-e2e="message-input"]',
                'textarea[placeholder*="メッセージ"], textarea[placeholder*="Message"]',
                'div[contenteditable="true"][data-e2e="message-input"]',
                'div[contenteditable="true"][role="textbox"]'
            ]
            
            input_element = None
            for selector in input_selectors:
                try:
                    input_element = await page.wait_for_selector(selector, timeout=3000)
                    if input_element:
                        break
                except Exception:
                    continue
            
            if not input_element:
                logger.warning("メッセージ入力欄が見つかりませんでした")
                return False
            
            # 入力欄をクリック
            await input_element.click()
            await AntiDetection.random_wait(0.5, 1)
            
            # メッセージを入力
            # contenteditableの場合はinnerTextを設定
            tag_name = await input_element.evaluate('el => el.tagName')
            if tag_name.lower() == 'div':
                await input_element.fill(reply_text)
            else:
                await AntiDetection.human_like_type(page, reply_text, None)
            
            await AntiDetection.random_wait(1, 2)
            
            # 送信ボタンをクリック
            send_button = await page.query_selector(
                'button[data-e2e="send-button"], button[aria-label*="送信"], button[aria-label*="Send"], button[type="submit"]'
            )
            
            if send_button:
                await send_button.click()
                await AntiDetection.random_wait(2, 3)
                logger.info(f"DMに返信しました: {reply_text[:50]}...")
                return True
            else:
                # Enterキーで送信
                await page.keyboard.press("Enter")
                await AntiDetection.random_wait(2, 3)
                logger.info(f"DMに返信しました（Enterキー）: {reply_text[:50]}...")
                return True
        except Exception as e:
            logger.error(f"DM返信エラー: {e}")
            return False
    
    async def check_and_reply_dms(self, page: Page) -> int:
        """DMをチェックして返信する"""
        if not config.auto_reply_enabled:
            return 0
        
        try:
            logger.info("DMをチェック中...")
            
            # 新しいDMを取得
            new_dms = await self.get_new_dms(page)
            
            if not new_dms:
                logger.debug("新しいDMはありません")
                return 0
            
            logger.info(f"{len(new_dms)}件の新しいDMが見つかりました")
            
            replied_count = 0
            for dm in new_dms:
                try:
                    # 既に返信済みの場合はスキップ
                    if dm['id'] in self.replied_dm_ids:
                        continue
                    
                    # DM会話を開く
                    if not await self.open_dm_conversation(page, dm['element']):
                        continue
                    
                    # 返信テキストを生成
                    reply_text = get_random_template(config.reply_templates)
                    
                    # 返信を実行
                    success = await self.reply_to_dm(page, reply_text)
                    
                    if success:
                        self.add_replied_dm(dm['id'])
                        replied_count += 1
                        
                        # レート制限を避けるために待機
                        await AntiDetection.random_wait(5, 10)
                        
                        # メッセージリストに戻る
                        back_button = await page.query_selector('button[aria-label*="戻る"], button[aria-label*="Back"]')
                        if back_button:
                            await back_button.click()
                            await AntiDetection.random_wait(1, 2)
                except Exception as e:
                    logger.error(f"DM返信処理エラー: {e}")
                    continue
            
            logger.info(f"{replied_count}件のDMに返信しました")
            return replied_count
        except Exception as e:
            logger.error(f"DMチェック・返信エラー: {e}")
            return 0
    
    async def monitor_dms(self, page: Page):
        """DMを継続的に監視する"""
        logger.info("DM監視を開始しました")
        
        while True:
            try:
                await self.check_and_reply_dms(page)
                await asyncio.sleep(config.dm_check_interval)
            except KeyboardInterrupt:
                logger.info("DM監視を停止しました")
                break
            except Exception as e:
                logger.error(f"DM監視エラー: {e}")
                await asyncio.sleep(config.dm_check_interval)

