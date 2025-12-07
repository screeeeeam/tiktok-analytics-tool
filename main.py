"""TikTok自動返信Bot - エントリーポイント"""
import asyncio
import sys
import argparse
from tiktok_bot import TikTokBot
from utils.logger import logger

def print_banner():
    """バナーを表示"""
    banner = """
    ╔═══════════════════════════════════════════════════╗
    ║      TikTok自動返信Bot                            ║
    ║      Bot検知回避機能付き                          ║
    ╚═══════════════════════════════════════════════════╝
    """
    print(banner)

async def main():
    """メイン関数"""
    parser = argparse.ArgumentParser(description='TikTok自動返信Bot')
    parser.add_argument(
        '--mode',
        choices=['monitor', 'once'],
        default='monitor',
        help='実行モード: monitor（継続監視）またはonce（一度だけ実行）'
    )
    parser.add_argument(
        '--headless',
        action='store_true',
        help='ヘッドレスモードで実行（推奨しません）'
    )
    
    args = parser.parse_args()
    
    print_banner()
    
    # 警告表示
    if args.headless:
        logger.warning("ヘッドレスモードは検知されやすいため推奨しません")
    
    logger.info(f"実行モード: {args.mode}")
    
    # Botインスタンスを作成
    bot = TikTokBot()
    
    try:
        # Botを実行
        monitor_mode = args.mode == 'monitor'
        success = await bot.run(monitor_mode=monitor_mode)
        
        if success:
            logger.info("Botの実行が正常に完了しました")
            return 0
        else:
            logger.error("Botの実行に失敗しました")
            return 1
    except KeyboardInterrupt:
        logger.info("ユーザーによって中断されました")
        return 0
    except Exception as e:
        logger.error(f"予期しないエラー: {e}")
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        logger.info("プログラムを終了します")
        sys.exit(0)

