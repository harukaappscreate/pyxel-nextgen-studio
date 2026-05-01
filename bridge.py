import os
import re
import json
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

# API Keys & Configurations
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL_NAME = os.getenv("OPENROUTER_MODEL_NAME", "meta-llama/llama-3.3-70b-instruct:free")

LM_STUDIO_URL = os.getenv("LM_STUDIO_URL", "http://localhost:1234/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "Gemma-4-31B")

# Client initialization (OpenRouter preferred if key exists)
if OPENROUTER_API_KEY:
    print(f"🤖 AI Backend: Using OpenRouter ({OPENROUTER_MODEL_NAME})")
    client = AsyncOpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=OPENROUTER_API_KEY
    )
    CURRENT_MODEL = OPENROUTER_MODEL_NAME
else:
    print(f"🖥️ AI Backend: Using LM Studio ({MODEL_NAME})")
    client = AsyncOpenAI(
        base_url=LM_STUDIO_URL,
        api_key="lm-studio"
    )
    CURRENT_MODEL = MODEL_NAME

PYXEL_TEMPLATE = """
import pyxel

class App:
    def __init__(self):
        pyxel.init(160, 120, title="Pyxel Game")
        self.setup_assets()  # ドット絵の初期化
        self.setup_sounds()  # 効果音の初期化
        # 変数の初期化
        pyxel.run(self.update, self.draw)

    def setup_assets(self):
        # AIがここにドット絵を描き込みます
        pass

    def setup_sounds(self):
        # AIがここに効果音を定義します(MML)
        pass

    def update(self):
        # 更新ロジックをここに記述
        if pyxel.btnp(pyxel.KEY_Q):
            pyxel.quit()

    def draw(self):
        pyxel.cls(0)
        # 描画ロジックをここに記述
        pyxel.text(55, 41, "Hello, AI Pyxel!", pyxel.frame_count % 16)

App()
"""

SYSTEM_PROMPT = f"""あなたは、Pyxelゲームエンジンとドット絵制作のエキスパートです。
ユーザーの要望に基づき、ゲーム構成情報と実行可能なPythonコードを「純粋なJSON形式」で生成してください。

【出力JSONの構成】
{{
  "title": "ゲーム名（10文字以内）",
  "overview": "30文字程度の概要",
  "controls": "操作方法（例: 矢印キーで移動）",
  "image_prompt": "世界観を表す英単語、短い英語フレーズ。ドット絵生成用。",
  "code": "そのまま実行可能なPyxelのPythonコード（テンプレート準拠）"
}}

【Pyxelコード生成の厳守事項】
1. 以下のテンプレートをベースにして構築してください：
{PYXEL_TEMPLATE}

2. アセット生成（画像・音）のルール:
- 画像: `setup_assets(self)` で `pyxel.image(0).set(u, v, ["0123", "4567"])` のように、必ず文字列のリスト（List[str]）を渡してください。
- 音 (SFX): `setup_sounds(self)` で `pyxel.sound(n).set(notes, tones, volumes, effects, speed)` のように【必ず5つの引数】を指定してください。notesはMML文字列であり、オクターブは0〜4のみを使用してください。

【回答における注意点】
- JSON以外のテキスト（解説や挨拶など）は一切含めないでください。
"""

def clean_json(raw_content: str) -> dict:
    """Markdownなどの装飾を除去してJSONオブジェクトを抽出してパースする"""
    content = raw_content.strip()
    if "```" in content:
        matches = re.findall(r"```(?:json)?\s*(.*?)\s*```", content, re.DOTALL)
        if matches:
            content = matches[0].strip()
    
    try:
        return json.loads(content)
    except json.JSONDecodeError as e:
        print(f"JSON Parse Error: {e}")
        raise ValueError(f"AIからのレスポンスをJSONとしてパースできませんでした。")

async def generate_pyxel_code(prompt: str) -> dict:
    try:
        response = await client.chat.completions.create(
            model=CURRENT_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"以下のゲーム案に基づいて情報を生成してください：\n{prompt}"}
            ],
            temperature=0.7,
            max_tokens=4000
        )
        return clean_json(response.choices[0].message.content)
    except Exception as e:
        raise ConnectionError(f"AIバックエンドとの接続または生成に失敗しました: {e}")

async def refine_pyxel_code(old_code: str, instruction: str) -> dict:
    system_prompt_refine = f"""あなたは、Pyxelの熟練ゲーム開発者です。
提供された既存のコードを指示に従って修正・アレンジし、新しいゲーム情報をJSON形式で出力してください。

【出力JSONの構成】
{{
  "title": "新しいゲーム名（10文字以内）",
  "overview": "30文字程度の新しい概要",
  "controls": "操作方法",
  "image_prompt": "新しいドット絵生成用英単語",
  "code": "修正後の全Pythonコード"
}}
"""

    user_prompt = f"""
以下は現在のコードです：
---
{old_code}
---

ユーザーの修正指示：
「{instruction}」

この指示を反映させた、新しいゲーム情報のJSONを生成してください。
"""

    try:
        response = await client.chat.completions.create(
            model=CURRENT_MODEL,
            messages=[
                {"role": "system", "content": system_prompt_refine},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=4000
        )
        return clean_json(response.choices[0].message.content)
    except Exception as e:
        print(f"Error in refine_pyxel_code: {e}")
        raise e
