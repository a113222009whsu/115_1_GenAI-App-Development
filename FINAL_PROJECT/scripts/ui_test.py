"""畫面離線測試（Streamlit AppTest）：不用金鑰，確認空白、缺金鑰、接近上限都不送請求。
執行：在專案資料夾  python -X utf8 scripts/ui_test.py"""
import os, sys
from pathlib import Path
from streamlit.testing.v1 import AppTest

# 設成空字串（不是刪掉）：load_dotenv預設不覆蓋已存在的環境變數，
# 這樣就算資料夾裡有.env，App也讀不到真的金鑰，測試不會送出請求。
os.environ["OPENAI_API_KEY"] = ""

path = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent.parent / "app.py")
at = AppTest.from_file(path, default_timeout=30).run()
assert not at.exception, at.exception
print("分頁：", [t.label for t in at.tabs])
print("範例問題：", [m.value[:40] for m in at.markdown if m.value.startswith("1.")])

at.text_input[0].input("").run(); at.button[0].click().run()
print("空白問題：", [w.value for w in at.warning])

at.text_input[0].input("行動電源可以託運嗎？").run(); at.button[0].click().run()
used = at.session_state["usage"]["used"]
print("缺金鑰：", [e.value for e in at.error], "| used =", used)
assert used == 0, "缺金鑰時不應送出請求"

at.session_state["usage"] = {"used": 33}; at.button[0].click().run()
used = at.session_state["usage"]["used"]
print("接近上限：", [w.value for w in at.warning], "| used =", used)
assert used == 33, "接近上限時不應送出請求"

assert at.text_input[0].max_chars == 300, "問題應限制300字"
print("問題字數上限：", at.text_input[0].max_chars)
assert not at.exception
print("\n畫面測試全部通過（0次真實API）")
