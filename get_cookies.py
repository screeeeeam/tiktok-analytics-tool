"""Cookie取得ヘルパースクリプト

このスクリプトを実行すると、ブラウザが開きます。
TikTokに手動でログインすると、Cookieが自動的に保存されます。
"""
import asyncio
from playwright.async_api import async_playwright
from session_manager import SessionManager
from anti_detection import AntiDetection
from utils.logger import logger

async def get_cookies():
    """Cookieを取得して保存する"""
    logger.info("Cookie取得スクリプトを開始します...")
    logger.info("ブラウザが開いたら、TikTokに手動でログインしてください。")
    logger.info("ログインが完了したら、このウィンドウでEnterキーを押してください。")
    
    playwright = None
    browser = None
    context = None
    
    try:
        playwright = await async_playwright().start()
        
        # ブラウザを起動（ヘッドレスモードはOFF）
        viewport = AntiDetection.get_random_viewport()
        browser = await playwright.chromium.launch(
            headless=False,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
                '--disable-setuid-sandbox'
            ]
        )
        
        # ブラウザコンテキストを作成
        context = await browser.new_context(
            viewport=viewport,
            user_agent=AntiDetection.get_random_user_agent(),
            locale='ja-JP',
            timezone_id='Asia/Tokyo',
            geolocation={'latitude': 35.6762, 'longitude': 139.6503},  # 東京の座標
            permissions=['geolocation']
        )
        
        # 検知回避設定を適用
        await AntiDetection.setup_browser_context(context)
        
        # ページを作成
        page = await context.new_page()
        
        # コンソールエラーと警告を抑制（TikTokの内部エラーは無視）
        def suppress_console(msg):
            # 重要なエラーのみログに記録
            text = msg.text
            if any(keyword in text.lower() for keyword in ['network', 'failed to fetch', 'cors', 'authentication']):
                logger.debug(f"コンソール: {text[:100]}")
        
        page.on("console", suppress_console)
        
        # ページエラーを抑制（TikTokの内部エラーは無視）
        def suppress_page_error(error):
            error_text = str(error)
            # 重要なエラーのみログに記録
            if any(keyword in error_text.lower() for keyword in ['network', 'cors', 'authentication']):
                logger.debug(f"ページエラー: {error_text[:100]}")
        
        page.on("pageerror", suppress_page_error)
        
        # リクエスト失敗を抑制（400エラーなどはTikTokの内部的な問題）
        def suppress_request_failed(request):
            # 重要なリクエスト失敗のみログに記録
            if request.url and any(keyword in request.url for keyword in ['/api/user/', '/api/comment/', '/api/message/']):
                logger.debug(f"リクエスト失敗: {request.url[:100]}")
        
        page.on("requestfailed", suppress_request_failed)
        
        # TikTokのホームページに移動（ログインページではなく）
        try:
            await page.goto("https://www.tiktok.com/", wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(2)
            
            # ログインボタンを探してクリック
            try:
                login_button = await page.wait_for_selector(
                    'a[href*="/login"], button[data-e2e="top-login-button"]',
                    timeout=5000
                )
                if login_button:
                    await login_button.click()
                    await asyncio.sleep(2)
            except Exception:
                # ログインボタンが見つからない場合は直接ログインページへ
                await page.goto("https://www.tiktok.com/login", wait_until="domcontentloaded", timeout=30000)
        except Exception as e:
            logger.warning(f"ページ読み込みエラー（続行します）: {e}")
            # エラーが発生しても続行
        
        logger.info("ブラウザが開きました。TikTokにログインしてください。")
        logger.info("注意: リージョンエラーが表示されても、ログインは可能です。")
        logger.info("ログインが完了したら、このターミナルに戻ってEnterキーを押してください。")
        
        # 少し待機してページが安定するのを待つ
        await asyncio.sleep(3)
        
        # ユーザーの入力を待つ
        input("ログインが完了したらEnterキーを押してください: ")
        
        # Cookieを取得して保存
        session_manager = SessionManager()
        await session_manager.save_cookies_from_context(context)
        
        logger.info("Cookieを保存しました！")
        logger.info("これでBotを実行できます: python main.py")
        
    except KeyboardInterrupt:
        logger.info("中断されました")
    except Exception as e:
        logger.error(f"エラーが発生しました: {e}")
    finally:
        if browser:
            await browser.close()
        if playwright:
            await playwright.stop()

if __name__ == "__main__":
    asyncio.run(get_cookies())

