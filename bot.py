import os
import discord
import aiohttp
import logging
from discord.ext import commands
from dotenv import load_dotenv

# bridge.py, security.py が同じディレクトリにあることを前提としています
from bridge import generate_pyxel_code, refine_pyxel_code
from security import scan_code

# ロギングの設定
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 環境変数の読み込み
load_dotenv()
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")

# 自前の Express バックエンド、または任意の URL を使用可能
PLAYER_URL = os.getenv("PLAYER_URL", "http://localhost:3000")
CREATE_API_URL = os.getenv("CREATE_API_URL", "http://localhost:3000/api/sessions")
DB_API_URL = os.getenv("DB_API_URL", "http://localhost:3000")

# ---------------------------------------------------------
# ボタン付きビューの定義
# ---------------------------------------------------------
class PlayView(discord.ui.View):
    def __init__(self, game_url: str):
        super().__init__(timeout=None)
        # urlが確実に文字列であることを保証
        self.add_item(discord.ui.Button(label="🎮 ゲームをプレイ", url=str(game_url)))

# Botの設定
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.hybrid_command(name="generate", description="究極のロジックで構築されたゲームを生成します")
async def generate(ctx, *, prompt: str):
    async with ctx.typing():
        try:
            logger.info(f"Generating game for prompt: {prompt}")
            msg = await ctx.send("🧠 究極のゲームロジックを構築中... (1/3)")

            # 1. LLMによるコード生成
            game_data = await generate_pyxel_code(prompt)
            code = game_data.get("code", "")
            title = game_data.get("title", "Logic Ultimate")
            logger.info(f"AI generation completed. Title: {title}")
            
            await msg.edit(content="🔍 セキュリティスキャン中... (2/3)")

            # 2. セキュリティスキャン
            is_safe, pattern = scan_code(code)
            if not is_safe:
                logger.warning(f"Security violation detected: {pattern}")
                return await msg.edit(content=f"⚠️ セキュリティ違反検出: `{pattern}` (禁止コマンドが使用されました)")

            # 3. ホスティングサーバー（DB API）への保存
            await msg.edit(content="🚀 クラウドに公開中... (3/3)")
            
            async with aiohttp.ClientSession() as session:
                payload = {"channel_id": str(ctx.channel.id), "code": code}
                async with session.post(CREATE_API_URL, json=payload, timeout=30) as resp:
                    if resp.status != 200:
                        error_text = await resp.text()
                        logger.error(f"API Error: {resp.status} - {error_text}")
                        return await msg.edit(content=f"❌ APIエラーが発生しました (Status: {resp.status})")

            # Activity/Player用のURL (ブラウザでも開けるようにchannel_idを付与)
            game_url = f"{PLAYER_URL}?channel_id={ctx.channel.id}"
            
            # Embedの作成
            title_str = str(title)
            overview_str = str(game_data.get('overview', '純粋なプログラムの力のみで構築されたゲームロジックです。'))
            
            embed = discord.Embed(
                title=f"⚙️ {title_str}", 
                description=f"{overview_str}\n\n**[👉 ブラウザで開く]({game_url})**", 
                color=0x2ecc71
            )
            
            # ボタン付きビューを作成して送信
            view = PlayView(game_url)
            await msg.edit(content="✅ ビルドが完了しました！\n（`/arrange` で改造できます）", embed=embed, view=view)
            logger.info("Response sent successfully.")

        except Exception as e:
            logger.error(f"Error occurred during generate: {e}")
            await ctx.send(f"❌ エラーが発生しました: {e}")

@bot.hybrid_command(name="arrange", description="直前に生成したゲームを改造します")
async def arrange(ctx, *, instruction: str):
    if not DB_API_URL:
        return await ctx.send("❌ データベースAPIが設定されていません。")

    async with ctx.typing():
        try:
            msg = await ctx.send("🔍 過去のコードを検索中...")
            
            # DBから過去のコードを取得
            db_url = f"{DB_API_URL}/api/sessions/{ctx.channel.id}"
            async with aiohttp.ClientSession() as session:
                async with session.get(db_url, timeout=10) as resp:
                    if resp.status == 404:
                        return await msg.edit(content="⚠️ 過去のゲームが見つかりません。まずは `/generate` してください。")
                    
                    data = await resp.json()
                    old_code = data.get("code")

            await msg.edit(content="🧠 コードを改造中... (1/3)")

            # 1. LLMによるコード修正
            game_data = await refine_pyxel_code(old_code, instruction)
            code = game_data.get("code", "")
            title = game_data.get("title", "Arranged Game")
            
            await msg.edit(content="🔍 セキュリティスキャン中... (2/3)")

            # 2. セキュリティスキャン
            is_safe, pattern = scan_code(code)
            if not is_safe:
                return await msg.edit(content=f"⚠️ セキュリティ違反検出: `{pattern}`")

            # 3. ホスティングサーバーへの保存
            await msg.edit(content="🚀 クラウドに公開中... (3/3)")
            async with aiohttp.ClientSession() as session:
                payload = {"channel_id": str(ctx.channel.id), "code": code}
                await session.post(CREATE_API_URL, json=payload, timeout=30)

            game_url = f"{PLAYER_URL}?channel_id={ctx.channel.id}"
            
            title_str = str(title)
            overview_str = str(game_data.get('overview', '改造されたゲームロジックです。'))

            embed = discord.Embed(
                title=f"🛠️ {title_str}", 
                description=f"{overview_str}\n\n**[👉 ブラウザで開く]({game_url})**", 
                color=0x3498db
            )
            
            view = PlayView(game_url)
            await msg.edit(content="✅ アレンジが完了しました！", embed=embed, view=view)

        except Exception as e:
            logger.error(f"Error occurred during arrange: {e}")
            await ctx.send(f"❌ エラーが発生しました: {e}")

@bot.event
async def on_ready():
    logger.info(f"Logged in as {bot.user.name}")
    try:
        await bot.tree.sync()
    except Exception as e:
        logger.warning(f"Tree sync info: {e}")

if __name__ == "__main__":
    if not DISCORD_TOKEN:
        logger.error("Error: DISCORD_TOKEN is missing in the environment.")
    else:
        bot.run(DISCORD_TOKEN)
