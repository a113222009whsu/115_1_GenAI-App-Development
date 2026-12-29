"""離線驗證：假client，不送出任何網路請求、不需要金鑰。
執行：在專案資料夾  python -X utf8 scripts/verify_offline.py"""
import json, sys, io
from pathlib import Path
from types import SimpleNamespace as NS
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import app  # bare mode
from PIL import Image

def fc(name, args, cid="c1"):
    return NS(type="function_call", name=name, arguments=json.dumps(args, ensure_ascii=False), call_id=cid)
def msg(obj):
    return NS(type="message", content=[NS(type="output_text")])
def resp(output, text="", status="completed"):
    return NS(status=status, output=output, output_text=text, usage=NS(input_tokens=10, output_tokens=5))

class FakeEmb:
    def __init__(s): s.calls=0
    def create(s, model, input):
        s.calls+=1
        # vector: keyword-based so ranking is deterministic
        keys=["行動電源","液體","肉","菸","水果"]
        return NS(data=[NS(embedding=[1.0 if k in t else 0.01 for k in keys]) for t in input])
class FakeResp:
    def __init__(s, script): s.script=list(script); s.calls=0; s.inputs=[]
    def create(s, **kw):
        s.calls+=1; s.inputs.append(kw)
        return s.script.pop(0)(kw)
def client(script):
    return NS(embeddings=FakeEmb(), responses=FakeResp(script))
def lib():
    return {"chunks": app.load_chunks(app.APP_DIR/"data"), "vectors": None, "model": "x"}

ok=0
def check(cond, label):
    global ok
    assert cond, label; ok+=1; print("通過：", label)

L=lib(); check(len(L["chunks"])==21, f"3份資料共{len(L['chunks'])}段")

# 情境2 多步驟：查行動電源 → 查肉 → 回答
c=client([lambda kw: resp([fc("search_rules",{"query":"行動電源 規定"},"a")]),
          lambda kw: resp([fc("search_rules",{"query":"肉乾 入境"},"b")]),
          lambda kw: resp([msg(0)], json.dumps({"status":"answered","answer":"x","source_ids":["r1","r4"]}))])
r=app.run_agent(c,"我從日本回台灣，帶了行動電源和一包豬肉乾",  "m", L)
check(r["stop"]=="answered" and r["requests"]==5, f"多步驟：查2次後回答，請求{r['requests']}次（2 Embedding＋3 Responses）")
outs=[h for h in c.responses.inputs[-1]["input"] if isinstance(h,dict) and h.get("type")=="function_call_output"]
check([o["call_id"] for o in outs]==["a","b"], "工具結果用同一個call_id交回")
srcs={s["source"] for s in r["sources"].values()}
check(len(srcs)>=2, f"查到兩份檔案：{sorted(srcs)}")

# 情境3 打包清單：source_id必須是查到的代號
L=lib()
c=client([lambda kw: resp([fc("search_rules",{"query":"行動電源 液體 牛肉乾"})]),
          lambda kw: resp([fc("draft_packing_list",{"items":[{"item":"行動電源","where":"隨身","source_id":"r1"},
                                                              {"item":"自拍棒","where":"查不到規定","source_id":""}]},"p")]),
          lambda kw: resp([msg(0)], json.dumps({"status":"answered","answer":"草稿","source_ids":["r1"]}))])
r=app.run_agent(c,"整理打包清單","m",L)
check(r["stop"]=="answered" and len(r["packing"])==2, "打包清單草稿產生，查不到規定的物品保留")
L=lib()
c=client([lambda kw: resp([fc("search_rules",{"query":"行動電源"})]),
          lambda kw: resp([fc("draft_packing_list",{"items":[{"item":"行動電源","where":"隨身","source_id":"r9"}]})])])
r=app.run_agent(c,"整理","m",L)
check(r["stop"]=="invalid" and r["packing"] is None, "引用沒查到的代號r9：擋下、不執行打包清單")

# 範圍外：不用工具直接回答
c=client([lambda kw: resp([msg(0)], json.dumps({"status":"insufficient","answer":"無法回答","source_ids":[]}))])
r=app.run_agent(c,"東京明天會下雨嗎","m",lib())
check(r["stop"]=="insufficient" and r["requests"]==1, "範圍外：1次請求、沒有工具")

# 引用沒查到的代號
c=client([lambda kw: resp([msg(0)], json.dumps({"status":"answered","answer":"x","source_ids":["r1"]}))])
r=app.run_agent(c,"q","m",lib())
check(r["stop"]=="invalid", "最後答案引用沒查到的段落：判為不合規格")

# 重複動作與次數上限
q=lambda kw: resp([fc("search_rules",{"query":"行動電源"})])
c=client([q,q, lambda kw: resp([msg(0)], json.dumps({"status":"answered","answer":"x","source_ids":["r1"]}))])
r=app.run_agent(c,"q","m",lib())
check(r["steps"][1].get("blocked")=="repeated_action" and c.responses.inputs[2]["tools"]==[], "重複動作擋下，之後只能回答")
c=client([lambda kw,i=i: resp([fc("search_rules",{"query":f"查詢{i}"})]) for i in range(4)] +
         [lambda kw: resp([msg(0)], json.dumps({"status":"insufficient","answer":"x","source_ids":[]}))])
r=app.run_agent(c,"q","m",lib())
check(r["steps"][3].get("blocked")=="tool_limit" and c.embeddings.calls==3, "第4次查詢擋下，Embedding最多3次")

# 參數不合格
c=client([lambda kw: resp([fc("search_rules",{"query":"x"*60})])])
r=app.run_agent(c,"q","m",lib())
check(r["stop"]=="invalid" and c.embeddings.calls==0, "查詢超過50字：不執行工具")

# 回應未完成
c=client([lambda kw: resp([], status="incomplete")])
check(app.run_agent(c,"q","m",lib())["stop"]=="invalid", "回應未完成：不採用")

# Vision
buf=io.BytesIO(); Image.new("RGB",(40,30),"white").save(buf,"JPEG"); img=app.prepare_image(buf.getvalue())
check(img["mime_type"]=="image/png", "圖片檢查並轉成PNG")
for bad,label in [(b"not image","非圖片"),(b"x"*(2*1024*1024+1),"超過2MB")]:
    try: app.prepare_image(bad); raise SystemExit("應該失敗")
    except ValueError: check(True, f"{label}：本機拒絕，0次API")
content=app.build_image_content(img,"q")
check(content[1]["image_url"].startswith("data:image/png;base64,"), "content是文字＋Base64 data URL")
good={"image_type":"菜單","items":[{"original":"ラーメン","translation":"拉麵","price":980},
      {"original":"餃子","translation":"煎餃","price":None}],"currency":"JPY","allergens":["小麥"],
      "contains_meat":"是","visible_text":["ラーメン 980"],"warnings":["餃子價格看不清楚"]}
check(app.read_label(json.dumps(good))["currency"]=="JPY", "辨識卡片欄位檢查通過")
bad=dict(good, warnings=[])
try: app.read_label(json.dumps(bad)); raise SystemExit("應該失敗")
except ValueError: check(True, "有null卻沒寫warnings：判為不合格")
rows,total=app.to_twd(good["items"],0.21)
check(rows[0]["約台幣"]==206 and rows[1]["約台幣"]=="—" and total==206, "台幣換算由程式計算，看不清楚的價格不算")
c=client([lambda kw: resp([msg(0)], json.dumps(good))])
v=app.run_vision(c,"m",img)
check(v["result"] is not None and v["requests"]==1 and c.responses.inputs[0]["store"] is False, "Vision 1次請求、store=False")
print(f"\n全部{ok}項通過（0次真實API）")
