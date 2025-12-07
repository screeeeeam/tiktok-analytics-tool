"""セッション管理モジュール"""
import json
import asyncio
import time
from pathlib import Path
from typing import List, Dict, Any, Optional
from playwright.async_api import BrowserContext, Page
from config import config, COOKIES_FILE_PATH
from utils.logger import logger
from utils.helpers import load_json_file, save_json_file, parse_cookies

class SessionManager:
    """Cookie/セッション管理クラス"""
    
    def __init__(self):
        self.cookies_file = COOKIES_FILE_PATH
    
    async def load_cookies(self) -> List[Dict[str, Any]]:
        """保存されたCookieを読み込む"""
        try:
            # ファイルから読み込み
            if self.cookies_file.exists():
                cookies_data = load_json_file(str(self.cookies_file))
                if isinstance(cookies_data, list):
                    return cookies_data
                elif isinstance(cookies_data, dict) and 'cookies' in cookies_data:
                    return cookies_data['cookies']
            
            # .envから読み込み
            if config.tiktok_cookies:
                cookies = parse_cookies(config.tiktok_cookies)
                if cookies:
                    return cookies
            
            logger.warning("Cookieが見つかりませんでした")
            return []
        except Exception as e:
            logger.error(f"Cookieの読み込みエラー: {e}")
            return []
    
    async def save_cookies(self, cookies: List[Dict[str, Any]]):
        """Cookieを保存する"""
        try:
            cookies_data = {
                'cookies': cookies,
                'saved_at': time.time()
            }
            save_json_file(str(self.cookies_file), cookies_data)
            logger.info(f"Cookieを保存しました: {len(cookies)}個")
        except Exception as e:
            logger.error(f"Cookieの保存エラー: {e}")
    
    async def load_cookies_to_context(self, context: BrowserContext) -> bool:
        """Cookieをブラウザコンテキストに読み込む"""
        try:
            cookies = await self.load_cookies()
            if not cookies:
                logger.warning("読み込むCookieがありません")
                return False
            
            # Cookieをコンテキストに追加
            await context.add_cookies(cookies)
            logger.info(f"Cookieをコンテキストに読み込みました: {len(cookies)}個")
            return True
        except Exception as e:
            logger.error(f"Cookieのコンテキストへの読み込みエラー: {e}")
            return False
    
    async def save_cookies_from_context(self, context: BrowserContext):
        """ブラウザコンテキストからCookieを保存する"""
        try:
            cookies = await context.cookies()
            if cookies:
                await self.save_cookies(cookies)
                logger.info(f"コンテキストからCookieを保存しました: {len(cookies)}個")
            else:
                logger.warning("保存するCookieがありません")
        except Exception as e:
            logger.error(f"コンテキストからのCookie保存エラー: {e}")
    
    async def is_session_valid(self, page: Page) -> bool:
        """セッションが有効かどうかをチェック"""
        try:
            # TikTokのホームページに移動
            await page.goto("https://www.tiktok.com/", wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(5)  # ページが完全に読み込まれるまで待機
            
            # 複数の方法でログイン状態を確認
            
            # 方法1: Cookieの存在を確認（重要なCookieが存在するか）
            cookies = await page.context.cookies()
            important_cookies = ['sid_tt', 'sessionid', 'sid_guard', 'uid_tt']
            has_important_cookies = any(cookie['name'] in important_cookies for cookie in cookies)
            
            if not has_important_cookies:
                logger.warning("重要なCookieが見つかりませんでした")
                return False
            
            # 方法2: ページのURLを確認（リダイレクトされていないか）
            current_url = page.url
            if '/login' in current_url or '/signup' in current_url:
                logger.warning(f"ログインページにリダイレクトされました: {current_url}")
                return False
            
            # 方法3: ログインボタンの存在を確認（複数のセレクタを試す）
            login_selectors = [
                'a[href*="/login"]',
                'button[data-e2e="top-login-button"]',
                'a[href*="/signup"]',
                'button:has-text("Log in")',
                'button:has-text("ログイン")'
            ]
            
            login_button_found = False
            for selector in login_selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        # 要素が表示されているか確認
                        is_visible = await element.is_visible()
                        if is_visible:
                            login_button_found = True
                            break
                except Exception:
                    continue
            
            if login_button_found:
                logger.warning("ログインボタンが表示されています")
                # ただし、ログインボタンがあっても、他の指標でログイン済みの可能性があるため、続行
            
            # 方法4: プロフィール関連の要素を確認（複数のセレクタを試す）
            profile_selectors = [
                'a[href*="/@"]',
                'div[data-e2e="user-page-container"]',
                'div[class*="profile"]',
                'div[class*="user-info"]',
                '[data-e2e="recommend-list-item"]',  # フィードコンテンツ
                '[data-e2e="video-feed"]',  # 動画フィード
                'div[class*="video-feed"]'
            ]
            
            for selector in profile_selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        is_visible = await element.is_visible()
                        if is_visible:
                            logger.info(f"セッションは有効です（{selector}が見つかりました）")
                            return True
                except Exception:
                    continue
            
            # 方法5: ページのタイトルやメタ情報を確認
            try:
                title = await page.title()
                if title and 'TikTok' in title and 'login' not in title.lower():
                    # Cookieが存在し、ログインページにリダイレクトされていない場合、有効と判断
                    if has_important_cookies and not login_button_found:
                        logger.info("セッションは有効です（Cookieとページ状態から判断）")
                        return True
            except Exception:
                pass
            
            # 方法6: JavaScriptでログイン状態を確認
            try:
                login_status = await page.evaluate("""
                    () => {
                        // localStorageやsessionStorageからログイン状態を確認
                        try {
                            const userInfo = localStorage.getItem('userInfo') || sessionStorage.getItem('userInfo');
                            if (userInfo) return true;
                        } catch(e) {}
                        
                        // ページにログイン済みの要素があるか確認
                        const profileLinks = document.querySelectorAll('a[href*="/@"]');
                        if (profileLinks.length > 0) return true;
                        
                        // フィードコンテンツがあるか確認
                        const feedItems = document.querySelectorAll('[data-e2e="recommend-list-item"], [class*="video-item"]');
                        if (feedItems.length > 0) return true;
                        
                        return false;
                    }
                """)
                
                if login_status:
                    logger.info("セッションは有効です（JavaScript検証）")
                    return True
            except Exception as e:
                logger.debug(f"JavaScript検証エラー: {e}")
            
            # 重要なCookieが存在し、ログインページにリダイレクトされていない場合、有効と判断（寛容な判定）
            if has_important_cookies and '/login' not in current_url and '/signup' not in current_url:
                logger.info("セッションは有効です（CookieとURLから判断）")
                return True
            
            logger.warning("セッションの状態を確認できませんでした")
            return False
        except Exception as e:
            logger.error(f"セッション有効性チェックエラー: {e}")
            # エラーが発生した場合でも、Cookieが存在すれば有効と判断（寛容な判定）
            try:
                cookies = await page.context.cookies()
                important_cookies = ['sid_tt', 'sessionid', 'sid_guard']
                has_important_cookies = any(cookie['name'] in important_cookies for cookie in cookies)
                if has_important_cookies:
                    logger.info("セッションは有効です（エラー発生時もCookieから判断）")
                    return True
            except Exception:
                pass
            return False
    
    async def refresh_cookies(self, context: BrowserContext):
        """Cookieを更新する"""
        try:
            await self.save_cookies_from_context(context)
            logger.info("Cookieを更新しました")
        except Exception as e:
            logger.error(f"Cookie更新エラー: {e}")
    
    async def clear_cookies(self):
        """保存されたCookieを削除する"""
        try:
            if self.cookies_file.exists():
                self.cookies_file.unlink()
                logger.info("Cookieを削除しました")
        except Exception as e:
            logger.error(f"Cookie削除エラー: {e}")

