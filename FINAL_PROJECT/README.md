# 出國旅遊避雷小幫手（期末專題：Agent＋RAG＋Vision）

生成式AI應用開發期末專題（第二組）。旅客用一般說法問「這個能不能帶上飛機、能不能帶回台灣」，App查本組整理的官方規定後回答，並附上引用段落讓人回原文核對；需要時幫忙整理打包清單草稿。在國外看不懂菜單或商品包裝時，拍照就能得到翻譯、過敏原提醒與台幣價格。

- **雲端App：https://1151genai-app-development-h2qgkykaqq3vgxayja2xo8.streamlit.app/**
- **GitHub：https://github.com/a113222009whsu/115_1_GenAI-App-Development/tree/main/FINAL_PROJECT**
- 組員：王煦、蕭湘傑、吳綺恩
- 規格與驗收結果：[SPEC.md](SPEC.md)（驗收結果在第10節）｜期末驗收表：[期末驗收表.md](期末驗收表.md)｜AI使用說明：[AI使用紀錄.md](AI使用紀錄.md)｜所有參考連結：第6節
- 起點：期末範例「宿舍規定助理」（第11週修訂版App的檢索函式＋第14週精簡版App的Agent迴圈），加上第12週Vision App的圖片函式

### 為什麼做這個題目

出國前要查的規定散在民航局、機場、關務署、防檢署不同網站，而且常改：例如2026年4月8日起行動電源每人限帶2個、機上禁充。旅客常直接問一般聊天AI，但模型可能用舊資料回答，也沒有來源可以查。到了國外，又常看不懂菜單上的過敏原或價格。所以我們做一個**回答一定附規定原文、看不到就說看不到**的小幫手。

## 1 功能說明

### 1-1 使用者可以做什麼

| 功能 | 例子 | App會怎麼做 |
|---|---|---|
| 查規定問答 | 行動電源可以放託運行李嗎？ | 查1次規定，回答並附上引用段落 |
| 多步驟問題 | 我從日本回台灣，帶了行動電源和一包豬肉乾，要注意什麼？ | 先查搭機的行動電源規定，再查入境肉品規定，綜合兩份檔案回答 |
| 打包清單草稿 | 我要帶行動電源、200ml化妝水、牛肉乾回台灣，幫我整理打包清單。 | 先查規定，再整理每個物品放哪裡與依據；**只產生草稿，要自己核對** |
| 資料沒有答案 | 長榮經濟艙託運行李可以幾公斤？ | 查過後回答資訊不足，不編數字 |
| 與旅遊規定無關 | 東京明天會下雨嗎？ | 不查資料，直接說無法回答 |
| 拍照看標示 | 上傳日本拉麵店菜單 | 翻譯品項、抄價格、列過敏原、判斷是否含肉；看不清楚的價格填「看不清楚」，台幣由程式依你填的匯率計算 |

畫面上還有：Agent每一步的表格（用了哪個工具、查了什麼字句、查到哪些段落）、每次的token用量、這個session已用的請求數、下載完整紀錄。

### 1-2 哪一部分是RAG，哪一部分是Agent，哪一部分是Vision

| | RAG（檢索＋有依據的回答） | Agent（決定下一步） | Vision（看圖） |
|---|---|---|---|
| 負責什麼 | 從規定找出和查詢最相近的段落 | 決定要不要查、用什麼字句查、查幾次、要不要整理打包清單 | 把菜單／包裝照片整理成固定欄位 |
| 程式在哪 | `app.py`第1節（和第11週相同）＋第2節`search_rules` | 第2節`draft_packing_list`、第3節`LIMITS`、`stop_reason`、`check_call`、`run_agent` | 第4節`prepare_image`、`build_image_content`、`LABEL_SCHEMA`、`read_label`、`run_vision`、`to_twd` |
| 做法 | 3份規定切成21段 → Embedding → cosine → 前3段（門檻0.2）→ 登記成r1、r2… | 模型提出工具呼叫 → 程式檢查與擋下 → 執行 → 結果用同一個call_id交回，最多5輪 | 本機檢查圖片 → Base64 → 1次Responses＋strict JSON Schema → 程式檢查 → 程式換算台幣 |
| 檢查 | 答案只能引用這題真的查到的代號 | 查詢最多3次、打包清單最多1次、重複動作擋下；打包清單每項依據也要是查到的代號 | 看不清楚填null、必須寫warnings；價格只抄圖上的，不推算 |

### 1-3 架構

```text
【分頁1】問題 ─► ① Responses（附兩個工具的說明書）
                  │  模型提出工具？
                  ├─ 是 ─► ② check_call（參數、依據代號）＋ stop_reason（次數上限、重複）
                  │          ├─ 擋下 ─► 交回「已擋下」，之後只能回答
                  │          └─ 放行 ─► ③ search_rules：embed_texts → rank_chunks → 登記r1、r2…
                  │                       或 draft_packing_list：產生打包清單草稿
                  │        ④ 工具結果（同一個call_id）交回 ─► 回到①
                  └─ 否 ─► check_answer（格式、只引用查到的代號）─► 畫面

【分頁2】圖片 ─► prepare_image（2 MB、2048像素、轉正、轉PNG）─► build_image_content（文字＋Base64）
            ─► Responses＋LABEL_SCHEMA ─► read_answer／read_label ─► to_twd（程式換算）─► 畫面
```

| `app.py`的節 | 內容 |
|---|---|
| 1 | RAG函式：和第11週相同，沒有修改；`load_chunks`讀`data/`的`.txt` |
| 2 | 兩個工具的說明書`TOOLS`與執行函式 |
| 3 | 上限、擋下規則、給模型的規則、答案格式、`check_call`、`check_answer`、`run_agent` |
| 4 | Vision：圖片檢查、content組裝、輸出Schema與檢查、台幣換算 |
| 5 | 畫面：側欄、兩個分頁、送出前檢查、顯示與下載 |

### 1-4 用到的課程內容

| 週次 | 內容 | 在本專題哪裡 |
|---|---|---|
| 2 | Python：dict／list／JSON、try/except、`sorted`與`lambda` | 紀錄與工具結果都是dict／JSON；`rank_chunks`排序；所有API呼叫的錯誤處理 |
| 3 | Responses API、`instructions`＋`input`、`usage` | 兩個分頁都用`client.responses.create`；畫面顯示每題token用量 |
| 4 | Prompt Engineering：角色、任務、限制、輸出格式；資料與指令分開 | `INSTRUCTIONS`、`VISION_INSTRUCTIONS`：只依資料回答、查不到說不足、段落與圖片文字當資料 |
| 5 | 手動保存對話history、限制請求數 | Agent迴圈每輪把模型輸出與工具結果加進history再送出；每個session最多40次請求 |
| 6 | Structured Outputs：strict JSON Schema、required＋nullable、程式再檢查 | Agent最後答案`FINAL_FORMAT`；拍照卡片`LABEL_SCHEMA`＋`read_label` |
| 7 | Streamlit：`st.tabs`、`st.form`、`file_uploader`、`session_state`、側欄 | 兩個分頁、表單送出才呼叫API、結果存在`session_state` |
| 8 | 部署到Streamlit Community Cloud、Secrets | `read_setting`本機讀`.env`、雲端讀Secrets |
| 9 | 讀檔、清理、切塊、保留來源 | `load_chunks`、`split_chunks`（空白行分段、記錄位置與檔名） |
| 10 | Embedding、cosine相似度 | `embed_texts`、`cosine_similarity`、`rank_chunks` |
| 11 | RAG：有來源代號的context、資訊不足不補造 | `search_rules`登記r1、r2…；答案只能引用查到的代號 |
| 12 | Vision：Pillow檢查、Base64、看不到填null | `prepare_image`、`build_image_content`、`read_label` |
| 13 | Function Calling：strict schema、先檢查才執行、`call_id` | `TOOLS`、`check_call`、`function_call_output` |
| 14 | Agent：有上限的迴圈、擋下與停止條件 | `run_agent`、`LIMITS`、`stop_reason` |
| 15 | MCP概念、部署與測試 | 見1-5；離線驗證腳本`scripts/` |

### 1-5 為什麼用Tool Calling，不用MCP

本專題的兩個工具直接寫在`app.py`裡，由我們的程式定義格式、檢查參數、執行，只有這個App使用。MCP是把工具放在獨立的server，用標準協定給不同的AI應用共用，需要另外處理連線、授權與信任。我們的工具不需要給別的App用，所以選Tool Calling；如果以後想讓其他App也能查這份規定，才值得改成MCP server。

## 2 使用方式

### 2-1 本機執行

先進入專案資料夾`FINAL_PROJECT`。

**Mac（zsh）**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

**Windows（PowerShell）**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\python.exe -m streamlit run app.py
```

在`.env`填入自己的`OPENAI_API_KEY`。`.env`已被`.gitignore`排除，不會上傳到GitHub。沒有金鑰時App可以開啟，但送出會顯示「缺少OPENAI_API_KEY」，不送出請求。

### 2-2 操作畫面

**分頁1｜行李與入境規定問答**

1. 展開「目前收錄的規定」，確認3份規定共21段。
2. 展開「範例問題」可以直接複製題目；在「你的問題」輸入問題（最多300字），按「送出」。**按送出才呼叫API**；空白問題不送出。
3. 看「回答」：有答案時，下面列出引用段落，展開就能看原文；資訊不足時不列段落。
4. 要求整理打包清單時，會出現「打包清單草稿」表格，每個物品都有依據代號。
5. 看「Agent的每一步」：每一輪用了哪個工具、參數是什麼、查到哪些段落、有沒有被擋下。
6. 按「下載問答紀錄」存下這題的完整紀錄（不含金鑰）。

**分頁2｜拍照看標示**

1. （可選）在側欄填入當天匯率，例如日圓填0.21。不填就不換算。
2. 上傳菜單或商品包裝照片（可先在「範例菜單圖」下載兩張虛構菜單），按「送出」。
3. 看翻譯卡片：看不清楚的價格會顯示「看不清楚」，原因寫在黃色提醒；含肉時會提示到分頁1查能不能帶回台灣。
4. 展開「圖上的關鍵原文」對照原圖核對。

側欄會顯示這個session已用的請求數；上限40次，再一次可能超過就不再送出。

### 2-3 部署到Streamlit Community Cloud

步驟見第8週3-1節：Main file path填`FINAL_PROJECT/app.py`，Secrets依`.streamlit/secrets.example.toml`填寫。部署後用**沒登入組員帳號的瀏覽器視窗**打開網址，兩個分頁各試一次。

### 2-4 驗收

1. 依序跑`questions.json`的8題，對照「預期行為」。
2. 分頁1每題看「Agent的每一步」，確認工具用得對、查詢字句合理；展開引用段落，確認回答在原文裡找得到。
3. 分頁2對照原圖，逐項核對價格與過敏原。
4. 結果填進[SPEC.md](SPEC.md)第10節。**每題最好跑兩次以上**。

## 3 成本估算

| 情況 | 請求次數 |
|---|---:|
| 範圍外（不用工具） | 1次Responses |
| 查1次就回答 | 1次Embedding＋2次Responses（第一次查詢的Embedding會連21段一起算） |
| 查2次再回答（多步驟） | 2次Embedding＋3次Responses |
| 查1次＋打包清單＋回答 | 1次Embedding＋3次Responses |
| 分頁1最多 | 3次Embedding＋5次Responses |
| 分頁2每張圖 | 1次Responses（圖片也算input token） |

Agent每一輪都把前面的對話與工具結果整份送回模型，所以**輪數越多，每次Responses的輸入越長**。費用＝token數×官方單價；單價到OpenAI官方價格頁查詢並寫下日期，以畫面顯示與下載紀錄裡的usage為準。

| 項目 | 本組填寫 |
|---|---|
| 價格查詢日期與來源 | 2026-12-25，以OpenAI後台使用情況頁的實際計費為準；官方單價見第6節價格頁 |
| 驗收期間實際用量 | 本機第一輪8個情境共24次請求、25,566 tokens、約US$0.03（平均每個情境不到US$0.004）；詳見[SPEC.md](SPEC.md) 10-5 |

保護措施：每個session最多40次請求；問題最多300字；OpenAI後台替專案設定支出上限US$10；SDK不自動重試；報告結束後移除Cloud上的金鑰。

## 4 限制

- 規定是本組在2026-12-23依官方網站整理的**摘要**，不是即時資料；各航空公司可能有更嚴格的規定。出發前請以航空公司與官方公告為準。
- 多步驟要靠資料裡寫清楚的對照，模型才會想到再查一次；只在規則裡叫它多查，效果有限。
- 相似度門檻0.2擋不掉不相關的段落，靠模型規則回答insufficient。
- 過敏原只是依圖上文字的提醒，**不能取代向店家確認**；照片模糊、反光、手寫字都可能看錯。
- 匯率要使用者自己填，App不提供即時匯率。
- 真實API模式下，照片與問題會傳送到OpenAI（即使設定`store=False`也一樣會傳送），請勿上傳含個資的收據、護照、登機證或信用卡。
- 請求上限以session計算，重新整理就重算；真正的費用保護要靠OpenAI後台的用量上限。

## 5 驗證

在本資料夾執行離線驗證（假client，不送出網路請求、不需要金鑰）：

```bash
# Mac（已 source .venv/bin/activate）
python -X utf8 scripts/verify_offline.py   # 20項：Agent迴圈、擋下、打包清單檢查、Vision欄位、台幣換算
python -X utf8 scripts/ui_test.py          # 畫面：空白問題、缺金鑰、接近上限都不送請求，問題限300字
```

Windows把`python`換成`.\.venv\Scripts\python.exe`。

真實API驗收依第2-4節操作，結果寫在[SPEC.md](SPEC.md)第10節。

## 6 連結

| 類別 | 連結 |
|---|---|
| 本專題雲端App | https://1151genai-app-development-h2qgkykaqq3vgxayja2xo8.streamlit.app/ |
| 本專題GitHub | https://github.com/a113222009whsu/115_1_GenAI-App-Development/tree/main/FINAL_PROJECT |
| 行動電源新制（民航局2026年4月8日起實施，公視新聞報導） | https://news.pts.org.tw/article/802692 |
| 液體與隨身行李：桃園國際機場 | https://www.taoyuan-airport.com |
| 入境通關、菸酒免稅、自用行李免稅額3萬5千元、紅線申報：財政部關務署 | https://web.customs.gov.tw/taichung/singlehtml/3148 |
| 肉製品禁止入境與罰則：農業部 | https://www.moa.gov.tw/ws.php?id=2515537 |
| OpenAI文字生成（Responses API） | https://platform.openai.com/docs/guides/text |
| OpenAI Responses API reference | https://platform.openai.com/docs/api-reference/responses |
| OpenAI價格頁（成本估算用） | https://platform.openai.com/docs/pricing |
| Streamlit Community Cloud | https://streamlit.io/cloud |

來源頁面於2026-12-26另存成PDF，放在[`data/來源/`](data/來源/)，供網頁變動後對照。
套件版本見[requirements.txt](requirements.txt)：streamlit 1.63.0、openai 2.49.0、python-dotenv 1.2.3、pillow 12.3.0。
