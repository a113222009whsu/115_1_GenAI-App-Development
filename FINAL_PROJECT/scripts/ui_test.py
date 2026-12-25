"""畫面離線測試（Streamlit AppTest）：不設金鑰，確認空白、缺金鑰、接近上限都不送請求。
執行：在專案資料夾  python -X utf8 scripts/ui_test.py"""
import os, sys
from streamlit.testing.v1 import AppTest
os.environ.pop("OPENAI_API_KEY", None)
from pathlib import Path
path=sys.argv[1] if len(sys.argv)>1 else str(Path(__file__).resolve().parent.parent/"app.py")
at=AppTest.from_file(path, default_timeout=30).run()
assert not at.exception, at.exception
print("分頁：", [t.label for t in at.tabs])
at.text_input[0].input("").run(); at.button[0].click().run()
print("空白問題：", [w.value for w in at.warning])
at.text_input[0].input("行動電源可以託運嗎？").run(); at.button[0].click().run()
print("缺金鑰：", [e.value for e in at.error], "| used =", at.session_state["used"])
at.session_state["used"]=33; at.button[0].click().run()
print("接近上限：", [w.value for w in at.warning], "| used =", at.session_state["used"])
print("側欄：", [m.value for m in at.sidebar.markdown][:2])
assert not at.exception
