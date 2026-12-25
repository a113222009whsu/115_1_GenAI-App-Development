# AI使用紀錄｜出國旅遊避雷小幫手

- 工具：Claude（claude.ai）
- 做法（規格驅動開發）：先寫`SPEC.md` → 每次都先貼整份SPEC（含第8節給AI的規則），再說這一步要做什麼 → AI產生程式 → 依SPEC第6節測試 → 結果寫進SPEC第10節。
- 以下依**單元**整理；每個單元寫：給AI的指令、AI做了什麼、我們檢查或修改了什麼。

## 1 規格（SPEC）

**給AI的指令**

> 附上原本的專題構想（4個分頁）、第2～13週教材與課程進度表，請AI對照教材修正README草稿。
> 期末說明書公布後，附上說明書與範例組的SPEC、app.py、README，請AI把題目縮成「必做最多3項」的SPEC。

**AI做了什麼**

- 第一版構想（v0，見`docs/v0_原始構想.md`）由＿＿（另一個AI工具）草擬：4個分頁（行程規劃聊天、拍照翻譯、規章問答、官網查核Agent）。
- 請Claude對照第2～13週教材檢查v0，找出3處和課堂做法不一致：

  | v0寫法 | 課堂做法 | v1改成 |
  |---|---|---|
  | 模型用gpt-4o-mini | 教材預設gpt-5.4-mini（Responses API） | 用`OPENAI_MODEL`設定，預設gpt-5.4-mini |
  | 官網查核用爬蟲 | 第13週：內建web_search加官方網域白名單 | 列入「不做」（見下） |
  | 照片「不留存於伺服器」 | 第12週：真實API模式下圖片仍會傳到OpenAI，`store=False`也一樣 | 畫面與README改成如實說明，提醒不要上傳個資 |

- 期末說明書規定「必做最多3項」、只有一週，Claude建議保留規定問答（做成Agent＋RAG）與拍照翻譯（做成Vision分頁），行程聊天與官網查核列入「不做」。

**我們檢查或修改**

- 討論後決定採用兩個分頁的範圍，理由：＿＿（例如：「規定問答」最符合避雷主題，也能同時用到RAG、Function Calling、Agent）。
- ＿＿（老師核可時有沒有刪改範圍，照實寫）
**我們檢查或修改**

- ＿＿（例如：確認兩個分頁的範圍老師是否核可、分工是否調整）

## 2 RAG：規定資料與檢索

**給AI的指令**

> 附上SPEC。整理3份規定到data/（空白行分段，第一段寫來源與日期）；檢索函式沿用範例，不要改。

**AI做了什麼**

- `data/`3份規定初稿：依搜尋到的官方與新聞資料整理（行動電源2026年4月8日新制、液體100毫升、肉品罰則、菸酒免稅額）。
- `load_chunks`、`search_rules`沿用範例，只改工具說明文字。

**我們檢查或修改**

- ＿＿（例如：逐段打開官方網站核對`data/`的每一句，把來源網址改成實際頁面網址、整理日期改成核對當天）

## 3 Function Calling＋Agent：打包清單工具與迴圈

**給AI的指令**

> 附上SPEC與範例app.py。把報修單工具換成draft_packing_list：每個物品要有where與source_id，source_id必須是查到的代號；Agent迴圈與上限照範例。

**AI做了什麼**

- `draft_packing_list`與`check_call`的打包清單檢查（where要在允許清單、source_id要是查到的代號）。
- `INSTRUCTIONS`改成旅遊規定版：搭機與入境要分開查、查不到不可補造重量與金額。

**我們檢查或修改**

- ＿＿

## 4 Vision＋Structured Outputs：拍照看標示

**給AI的指令**

> 附上SPEC與第12週的prepare_image等函式。新增拍照分頁：輸出照SPEC 2-1的欄位，看不清楚填null並寫warnings，台幣由程式換算。

**AI做了什麼**

- `LABEL_SCHEMA`、`read_label`、`run_vision`、`to_twd`；第12週的`prepare_image`、`build_image_content`、`read_answer`原樣沿用。
- `sample_data/`兩張虛構菜單圖（一張清楚、一張價格被遮住）。

**我們檢查或修改**

- ＿＿

## 5 Streamlit畫面與部署

**給AI的指令**

> 依SPEC 2-1的畫面順序做兩個分頁；按送出才呼叫API，結果存在session_state。

**AI做了什麼**

- 兩個分頁、側欄匯率與請求數；`.env.example`、`.gitignore`、`secrets.example.toml`。

**我們檢查或修改**

- 部署：＿＿（日期、負責人、遇到的問題）

## 6 測試

**AI做了什麼**

- `scripts/verify_offline.py`：假client跑20項（Agent迴圈、擋下、打包清單檢查、Vision欄位、台幣換算），全部通過，0次真實API。
- `scripts/ui_test.py`：Streamlit AppTest確認空白問題、缺金鑰、接近上限都不送請求。

**我們檢查或修改**

- 真實API驗收：＿＿（結果寫在SPEC第10節）

## 7 哪些部分是AI寫的

| 部分 | 誰寫的 |
|---|---|
| RAG檢索函式、Agent迴圈架構 | 期末範例沿用（第11、14週），沒有修改 |
| 圖片檢查與content組裝 | 第12週沿用，沒有修改 |
| 打包清單工具、Vision分頁、兩份給模型的規則 | AI初稿，＿＿檢查並修改 |
| `data/`規定內容 | AI初稿，＿＿逐句對照官方網站核對 |
| SPEC、README、測試腳本 | AI初稿，＿＿修改 |
