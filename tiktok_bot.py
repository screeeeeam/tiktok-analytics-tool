"""TikTok Botメインクラス"""
import asyncio
from typing import Optional
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from config import config
from utils.logger import logger
from session_manager import SessionManager
from comment_handler import CommentHandler
from dm_handler import DMHandler
from anti_detection import AntiDetection

class TikTokBot:
    """TikTok自動返信Botクラス"""
    
    def __init__(self):
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.session_manager = SessionManager()
        self.comment_handler = CommentHandler()
        self.dm_handler = DMHandler()
        self.is_running = False
    
    async def initialize(self):
        """Botを初期化する"""
        try:
            logger.info("Playwrightを起動中...")
            self.playwright = await async_playwright().start()
            
            # ブラウザを起動（ヘッドレスモードは検知されやすいため通常モード）
            viewport = AntiDetection.get_random_viewport()
            self.browser = await self.playwright.chromium.launch(
                headless=False,  # ヘッドレスモードは検知されやすい
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-dev-shm-usage',
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                    '--disable-web-security',
                    '--disable-features=IsolateOrigins,site-per-process',
                    '--disable-infobars',
                    '--disable-extensions',
                    '--disable-plugins-discovery',
                    '--start-maximized',
                    '--disable-background-timer-throttling',
                    '--disable-backgrounding-occluded-windows',
                    '--disable-renderer-backgrounding'
                ]
            )
            
            # ブラウザコンテキストを作成
            self.context = await self.browser.new_context(
                viewport=viewport,
                user_agent=AntiDetection.get_random_user_agent(),
                locale='ja-JP',
                timezone_id='Asia/Tokyo',
                permissions=['notifications'],
                ignore_https_errors=True,
                java_script_enabled=True,
                bypass_csp=True
            )
            
            # 検知回避設定を適用
            await AntiDetection.setup_browser_context(self.context)
            
            # ページを作成
            self.page = await self.context.new_page()
            
            # コンソールエラーと警告を抑制（TikTokの内部エラーは無視）
            def suppress_console(msg):
                # 重要なエラーのみログに記録
                text = msg.text
                if any(keyword in text.lower() for keyword in ['network', 'failed to fetch', 'cors', 'authentication']):
                    logger.debug(f"コンソール: {text[:100]}")
            
            self.page.on("console", suppress_console)
            
            # ページエラーを抑制（TikTokの内部エラーは無視）
            def suppress_page_error(error):
                error_text = str(error)
                # 重要なエラーのみログに記録
                if any(keyword in error_text.lower() for keyword in ['network', 'cors', 'authentication']):
                    logger.debug(f"ページエラー: {error_text[:100]}")
            
            self.page.on("pageerror", suppress_page_error)
            
            # リクエスト失敗を抑制（400エラーなどはTikTokの内部的な問題）
            def suppress_request_failed(request):
                # 重要なリクエスト失敗のみログに記録
                if request.url and any(keyword in request.url for keyword in ['/api/user/', '/api/comment/', '/api/message/']):
                    logger.debug(f"リクエスト失敗: {request.url[:100]}")
            
            self.page.on("requestfailed", suppress_request_failed)
            
            logger.info("Botの初期化が完了しました")
        except Exception as e:
            logger.error(f"Botの初期化エラー: {e}")
            raise
    
    async def login(self) -> bool:
        """Cookieを使用してログインする"""
        try:
            logger.info("ログイン処理を開始...")
            
            # Cookieを読み込む
            cookies_loaded = await self.session_manager.load_cookies_to_context(self.context)
            
            if not cookies_loaded:
                logger.error("Cookieの読み込みに失敗しました")
                return False
            
            # TikTokのホームページに移動（リトライ機能付き）
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    await self.page.goto("https://www.tiktok.com/", wait_until="domcontentloaded", timeout=30000)
                    await AntiDetection.random_wait(3, 5)
                    
                    # エラーメッセージが表示されているか確認
                    error_found = False
                    error_selectors = [
                        'text="不明なエラーが発生しました"',
                        'text="申し訳ありません"',
                        '[class*="error"]',
                        '[class*="Error"]'
                    ]
                    
                    for selector in error_selectors:
                        try:
                            error_element = await self.page.query_selector(selector)
                            if error_element:
                                is_visible = await error_element.is_visible()
                                if is_visible:
                                    error_found = True
                                    logger.warning(f"ページにエラーメッセージが表示されています（試行 {attempt + 1}/{max_retries}）")
                                    if attempt < max_retries - 1:
                                        # ページをリロード
                                        await self.page.reload(wait_until="domcontentloaded", timeout=30000)
                                        await AntiDetection.random_wait(5, 8)
                                    break
                        except Exception:
                            continue
                    
                    if not error_found:
                        logger.info("ページが正常に読み込まれました")
                        break
                    elif attempt == max_retries - 1:
                        logger.warning("エラーメッセージが表示されていますが、続行します...")
                except Exception as e:
                    logger.warning(f"ページ読み込みエラー（試行 {attempt + 1}/{max_retries}）: {e}")
                    if attempt < max_retries - 1:
                        await AntiDetection.random_wait(5, 8)
                    # 最後の試行でもエラーが発生した場合は続行
            
            # セッションの有効性をチェック
            is_valid = await self.session_manager.is_session_valid(self.page)
            
            if not is_valid:
                logger.warning("セッション検証に失敗しましたが、続行します...")
                # Cookieが存在する場合は続行（より寛容な判定）
                cookies = await self.context.cookies()
                important_cookies = ['sid_tt', 'sessionid', 'sid_guard']
                has_important_cookies = any(cookie['name'] in important_cookies for cookie in cookies)
                if not has_important_cookies:
                    logger.error("重要なCookieが見つかりません。Cookieを更新してください")
                    return False
                logger.info("重要なCookieが存在するため、続行します")
            
            logger.info("ログインに成功しました")
            
            # Cookieを更新（最新の状態を保存）
            await self.session_manager.refresh_cookies(self.context)
            
            # ログイン後の自然な行動をシミュレート
            await AntiDetection.simulate_post_login_behavior(self.page)
            
            return True
        except Exception as e:
            logger.error(f"ログインエラー: {e}")
            return False
    
    async def start_monitoring(self):
        """コメントとDMの監視を開始する"""
        if self.is_running:
            logger.warning("既に監視が実行中です")
            return
        
        self.is_running = True
        logger.info("コメントとDMの監視を開始しました")
        
        try:
            # コメントとDMの監視を並行して実行
            comment_task = asyncio.create_task(
                self.comment_handler.monitor_comments(self.page)
            )
            dm_task = asyncio.create_task(
                self.dm_handler.monitor_dms(self.page)
            )
            
            # 両方のタスクが完了するまで待機
            await asyncio.gather(comment_task, dm_task)
        except KeyboardInterrupt:
            logger.info("監視を停止しました")
        except Exception as e:
            logger.error(f"監視エラー: {e}")
        finally:
            self.is_running = False
    
    async def run_once(self):
        """一度だけコメントとDMをチェックして返信する"""
        try:
            logger.info("コメントとDMをチェック中...")
            
            comment_count = await self.comment_handler.check_and_reply_comments(self.page)
            dm_count = await self.dm_handler.check_and_reply_dms(self.page)
            
            logger.info(f"処理完了: コメント {comment_count}件、DM {dm_count}件")
            return comment_count + dm_count
        except Exception as e:
            logger.error(f"一度限りのチェックエラー: {e}")
            return 0
    
    async def keep_alive(self):
        """セッションを維持するための定期的なアクション"""
        try:
            while self.is_running:
                await asyncio.sleep(300)  # 5分ごと
                
                # ホームページに移動してセッションを維持
                await self.page.goto("https://www.tiktok.com/", wait_until="networkidle", timeout=30000)
                await AntiDetection.random_wait(2, 4)
                
                # 少しスクロール
                await AntiDetection.human_like_scroll(self.page, "down")
                
                # Cookieを更新
                await self.session_manager.refresh_cookies(self.context)
                
                logger.debug("セッション維持アクションを実行しました")
        except Exception as e:
            logger.error(f"セッション維持エラー: {e}")
    
    async def cleanup(self):
        """リソースをクリーンアップする"""
        try:
            logger.info("リソースをクリーンアップ中...")
            
            self.is_running = False
            
            # Cookieを保存
            if self.context:
                await self.session_manager.save_cookies_from_context(self.context)
            
            # ブラウザを閉じる
            if self.browser:
                await self.browser.close()
            
            # Playwrightを停止
            if self.playwright:
                await self.playwright.stop()
            
            logger.info("クリーンアップが完了しました")
        except Exception as e:
            logger.error(f"クリーンアップエラー: {e}")
    
    async def run(self, monitor_mode: bool = True):
        """Botを実行する"""
        try:
            # 初期化
            await self.initialize()
            
            # ログイン
            login_success = await self.login()
            if not login_success:
                logger.error("ログインに失敗しました")
                await self.cleanup()
                return False
            
            # 監視モードまたは一度限りの実行
            if monitor_mode:
                # セッション維持タスクを開始
                keep_alive_task = asyncio.create_task(self.keep_alive())
                
                try:
                    # 監視を開始
                    await self.start_monitoring()
                finally:
                    keep_alive_task.cancel()
                    try:
                        await keep_alive_task
                    except asyncio.CancelledError:
                        pass
            else:
                # 一度だけ実行
                await self.run_once()
            
            return True
        except KeyboardInterrupt:
            logger.info("ユーザーによって停止されました")
            return False
        except Exception as e:
            logger.error(f"Bot実行エラー: {e}")
            return False
        finally:
            await self.cleanup()

