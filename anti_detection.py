"""Bot検知回避機能モジュール"""
import random
import asyncio
import math
from typing import Optional
from playwright.async_api import Page, BrowserContext
from config import config
from utils.logger import logger

class AntiDetection:
    """Bot検知を回避するための機能を提供するクラス"""
    
    # User-Agentのリスト（一般的なブラウザのUser-Agent）
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15"
    ]
    
    # 一般的なビューポートサイズ
    VIEWPORT_SIZES = [
        {"width": 1920, "height": 1080},
        {"width": 1366, "height": 768},
        {"width": 1536, "height": 864},
        {"width": 1440, "height": 900},
        {"width": 1280, "height": 720}
    ]
    
    @staticmethod
    async def random_wait(min_seconds: Optional[float] = None, max_seconds: Optional[float] = None):
        """ランダムな待機時間（指数分布を使用してより自然な待機）"""
        min_sec = min_seconds or config.wait_time_min
        max_sec = max_seconds or config.wait_time_max
        
        # 指数分布を使用してより自然な待機時間を生成
        base_wait = random.uniform(min_sec, max_sec)
        # 指数分布の要素を追加（0.5倍から1.5倍の範囲）
        multiplier = random.expovariate(1.0) + 0.5
        multiplier = max(0.5, min(1.5, multiplier))
        
        wait_time = base_wait * multiplier
        await asyncio.sleep(wait_time)
    
    @staticmethod
    async def human_like_mouse_move(page: Page, start_x: int, start_y: int, end_x: int, end_y: int):
        """人間らしいマウス移動（ベジェ曲線を使用）"""
        try:
            # ベジェ曲線の制御点をランダムに生成
            control_points = 2 + random.randint(0, 2)
            points = []
            
            # 開始点
            points.append({"x": start_x, "y": start_y})
            
            # 中間点を生成
            for i in range(1, control_points):
                t = i / control_points
                # ランダムなオフセットを追加
                offset_x = random.randint(-50, 50)
                offset_y = random.randint(-50, 50)
                x = start_x + (end_x - start_x) * t + offset_x
                y = start_y + (end_y - start_y) * t + offset_y
                points.append({"x": int(x), "y": int(y)})
            
            # 終了点
            points.append({"x": end_x, "y": end_y})
            
            # マウスを移動
            for i, point in enumerate(points):
                if i == 0:
                    await page.mouse.move(point["x"], point["y"])
                else:
                    # 前の点から現在の点へ滑らかに移動
                    prev_point = points[i - 1]
                    steps = random.randint(5, 15)
                    for step in range(1, steps + 1):
                        t = step / steps
                        x = prev_point["x"] + (point["x"] - prev_point["x"]) * t
                        y = prev_point["y"] + (point["y"] - prev_point["y"]) * t
                        await page.mouse.move(int(x), int(y))
                        await asyncio.sleep(random.uniform(0.01, 0.03))
            
            # ランダムな待機
            await asyncio.sleep(random.uniform(0.1, 0.3))
        except Exception as e:
            logger.debug(f"マウス移動エラー: {e}")
    
    @staticmethod
    async def human_like_scroll(page: Page, direction: str = "down", distance: Optional[int] = None):
        """人間らしいスクロール動作"""
        try:
            viewport = page.viewport_size
            if not viewport:
                return
            
            scroll_distance = distance or random.randint(200, 800)
            steps = random.randint(5, 15)
            step_size = scroll_distance // steps
            
            for i in range(steps):
                scroll_amount = step_size + random.randint(-20, 20)
                if direction == "down":
                    await page.mouse.wheel(0, scroll_amount)
                else:
                    await page.mouse.wheel(0, -scroll_amount)
                
                # ランダムな待機時間
                await asyncio.sleep(random.uniform(0.05, 0.15))
            
            # スクロール後の待機
            await AntiDetection.random_wait(
                config.scroll_delay_min,
                config.scroll_delay_max
            )
        except Exception as e:
            logger.debug(f"スクロールエラー: {e}")
    
    @staticmethod
    async def human_like_type(page: Page, text: str, element_selector: Optional[str] = None):
        """人間らしいタイピング（速度の変動、誤入力のシミュレーション）"""
        try:
            element = None
            if element_selector:
                element = await page.wait_for_selector(element_selector, timeout=5000)
            
            for char in text:
                # タイピング速度の変動
                typing_delay = random.uniform(0.05, 0.2)
                
                # 5%の確率で誤入力と修正をシミュレート
                if random.random() < 0.05:
                    # 誤入力
                    wrong_char = random.choice('abcdefghijklmnopqrstuvwxyz')
                    if element:
                        await element.type(wrong_char, delay=typing_delay)
                    else:
                        await page.keyboard.type(wrong_char, delay=typing_delay)
                    
                    await asyncio.sleep(random.uniform(0.1, 0.3))
                    
                    # バックスペースで削除
                    if element:
                        await element.press("Backspace")
                    else:
                        await page.keyboard.press("Backspace")
                    
                    await asyncio.sleep(random.uniform(0.1, 0.2))
                
                # 正しい文字を入力
                if element:
                    await element.type(char, delay=typing_delay)
                else:
                    await page.keyboard.type(char, delay=typing_delay)
                
                # 単語の終わりで少し長めの待機
                if char == ' ':
                    await asyncio.sleep(random.uniform(0.2, 0.4))
        except Exception as e:
            logger.debug(f"タイピングエラー: {e}")
    
    @staticmethod
    def get_random_user_agent() -> str:
        """ランダムなUser-Agentを返す"""
        return random.choice(AntiDetection.USER_AGENTS)
    
    @staticmethod
    def get_random_viewport() -> dict:
        """ランダムなビューポートサイズを返す"""
        return random.choice(AntiDetection.VIEWPORT_SIZES)
    
    @staticmethod
    async def setup_browser_context(context: BrowserContext):
        """ブラウザコンテキストに検知回避設定を適用"""
        # User-Agentを設定
        user_agent = AntiDetection.get_random_user_agent()
        await context.set_extra_http_headers({
            "User-Agent": user_agent,
            "Accept-Language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Cache-Control": "max-age=0",
            "Referer": "https://www.tiktok.com/",
            "Origin": "https://www.tiktok.com"
        })
        

        # WebDriver検知を回避するためのJavaScriptを注入（強化版）
        await context.add_init_script("""
            // WebDriver検知の回避
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            
            // Chromeオブジェクトの追加
            window.chrome = {
                runtime: {},
                loadTimes: function() {},
                csi: function() {},
                app: {}
            };
            
            // Pluginsの追加
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            
            // Languagesの設定
            Object.defineProperty(navigator, 'languages', {
                get: () => ['ja-JP', 'ja', 'en-US', 'en']
            });
            
            // Permissionsの設定
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
            
            // WebGLの設定
            const getParameter = WebGLRenderingContext.prototype.getParameter;
            WebGLRenderingContext.prototype.getParameter = function(parameter) {
                if (parameter === 37445) {
                    return 'Intel Inc.';
                }
                if (parameter === 37446) {
                    return 'Intel Iris OpenGL Engine';
                }
                return getParameter.call(this, parameter);
            };
            
            // Canvas Fingerprinting対策
            const originalToDataURL = HTMLCanvasElement.prototype.toDataURL;
            HTMLCanvasElement.prototype.toDataURL = function(type) {
                if (type === 'image/png') {
                    const context = this.getContext('2d');
                    const imageData = context.getImageData(0, 0, this.width, this.height);
                    for (let i = 0; i < imageData.data.length; i += 4) {
                        imageData.data[i] = imageData.data[i] ^ 1;
                    }
                    context.putImageData(imageData, 0, 0);
                }
                return originalToDataURL.apply(this, arguments);
            };
            
            // Automationフラグの削除
            delete navigator.__proto__.webdriver;
            
            // Notification APIの設定
            if (typeof Notification !== 'undefined') {
                Object.defineProperty(Notification, 'permission', {
                    get: () => 'default'
                });
            }
            
            // Battery APIの設定
            if (navigator.getBattery) {
                navigator.getBattery = () => Promise.resolve({
                    charging: true,
                    chargingTime: 0,
                    dischargingTime: Infinity,
                    level: 1
                });
            }
            
            // Connection APIの設定
            if (navigator.connection) {
                Object.defineProperty(navigator, 'connection', {
                    get: () => ({
                        effectiveType: '4g',
                        rtt: 50,
                        downlink: 10,
                        saveData: false
                    })
                });
            }
            
            // DeviceMemoryの設定
            if (navigator.deviceMemory) {
                Object.defineProperty(navigator, 'deviceMemory', {
                    get: () => 8
                });
            }
            
            // HardwareConcurrencyの設定
            Object.defineProperty(navigator, 'hardwareConcurrency', {
                get: () => 8
            });
            
            // Platformの設定
            Object.defineProperty(navigator, 'platform', {
                get: () => 'Win32'
            });
            
            // UserAgentの設定（既に設定されているが、念のため）
            Object.defineProperty(navigator, 'userAgent', {
                get: () => 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            });
        """)
    
    @staticmethod
    async def simulate_post_login_behavior(page: Page):
        """ログイン後の自然な行動をシミュレート"""
        logger.info("ログイン後の自然な行動をシミュレート中...")
        
        try:
            # 1. ログイン直後に5-10秒待機
            await AntiDetection.random_wait(5, 10)
            logger.debug("初期待機完了")
            
            # 2. ホームフィードを自然にスクロール
            for _ in range(random.randint(2, 4)):
                await AntiDetection.human_like_scroll(page, "down")
                await AntiDetection.random_wait(1, 3)
            
            # 3. 動画を数本視聴
            video_count = random.randint(2, 4)
            logger.info(f"{video_count}本の動画を視聴中...")
            
            for i in range(video_count):
                # 動画が表示されるまで待機
                await AntiDetection.random_wait(2, 4)
                
                # 動画を視聴（30秒〜2分）
                watch_time = random.randint(
                    config.video_watch_min,
                    config.video_watch_max
                )
                
                # 視聴中にランダムな動作
                pause_count = random.randint(0, 2)
                pause_times = sorted([random.randint(5, watch_time - 5) for _ in range(pause_count)])
                
                elapsed = 0
                pause_idx = 0
                
                while elapsed < watch_time:
                    if pause_idx < len(pause_times) and elapsed >= pause_times[pause_idx]:
                        # 一時停止
                        await page.keyboard.press("Space")
                        await AntiDetection.random_wait(2, 5)
                        # 再開
                        await page.keyboard.press("Space")
                        pause_idx += 1
                    
                    await asyncio.sleep(5)
                    elapsed += 5
                    
                    # ランダムにコメント欄を開いて閉じる
                    if random.random() < 0.3:
                        try:
                            # コメントボタンを探してクリック
                            comment_button = await page.query_selector('button[data-e2e="comment-icon"]')
                            if comment_button:
                                await comment_button.click()
                                await AntiDetection.random_wait(2, 4)
                                # ESCキーで閉じる
                                await page.keyboard.press("Escape")
                                await AntiDetection.random_wait(1, 2)
                        except Exception:
                            pass
                
                # 次の動画へスクロール
                await AntiDetection.human_like_scroll(page, "down")
                await AntiDetection.random_wait(1, 2)
            
            logger.info("ログイン後の行動シミュレーション完了")
        except Exception as e:
            logger.warning(f"ログイン後の行動シミュレーション中にエラー: {e}")

