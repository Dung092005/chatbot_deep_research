# Personal Deep Research Agent

> Một research agent tiếng Việt có khả năng tự chọn tool, gọi API thật, thu thập dữ liệu có nguồn, xử lý nhiều lượt hội thoại và lưu lại toàn bộ bằng chứng thực thi.

## 1. Tổng quan

Project này xây dựng một trợ lý nghiên cứu cá nhân theo hướng **evidence-driven tool use**. Người dùng không cần biết API hay cú pháp tool: chỉ cần đặt câu hỏi tự nhiên, agent sẽ phân tích ý định, chọn tool phù hợp, truyền arguments, nhận dữ liệu thật rồi tổng hợp câu trả lời.

Điểm quan trọng của project không chỉ là “chatbot trả lời được”, mà là khả năng giải thích và kiểm tra được agent đã làm gì:

- tool nào được chọn;
- arguments nào đã truyền;
- API/local source nào đã được gọi;
- kết quả hoặc lỗi thực tế là gì;
- prompt/tool schema phiên bản nào đã tạo ra hành vi đó;
- case evaluation đạt hay thất bại vì routing, argument hay boundary.

Project phù hợp để trình bày về LLM tool calling, orchestration, data collection, prompt engineering, safety boundary và evaluation có log.

## 2. Agent cần những API nào?

### 2.1 Bốn API key cần thiết cho cấu hình mặc định

Theo cấu hình `.env.example`, phiên bản chạy đầy đủ cần bốn dịch vụ bên ngoài sau:

| API | Vai trò | Tool sử dụng | Bắt buộc |
|---|---|---|---|
| **OpenRouter** | Cung cấp mô hình LLM để hiểu yêu cầu và quyết định tool | Toàn bộ agent loop | Có |
| **Tavily** | Tìm kiếm web và tin tức | `lookup` | Có |
| **Firecrawl** | Đọc, trích xuất nội dung từ URL cụ thể | `fetch` | Có |
| **RapidAPI Twitter API45** | Tìm bài đăng và lấy timeline tài khoản | `social_search`, `timeline` | Có |

Wikipedia **không cần API key**. Tool `wiki` gọi public Wikipedia REST API bằng HTTP GET, ưu tiên tiếng Việt rồi fallback sang tiếng Anh khi trang tiếng Việt không tồn tại.

Các biến môi trường tương ứng:

```env
OPENROUTER_API_KEY=...
TAVILY_API_KEY=...
FIRECRAWL_API_KEY=...
RAPIDAPI_KEY=...
RAPIDAPI_TWITTER_HOST=twitter-api45.p.rapidapi.com
```

`RAPIDAPI_TWITTER_HOST` là tên host của API Twitter trên RapidAPI, không phải secret. Không commit file `.env`, không đưa key vào screenshot, log hoặc báo cáo.

### 2.2 Bốn LLM provider có thể thay thế cho nhau

“Bốn API bắt buộc” ở trên là bốn dịch vụ dữ liệu/LLM của cấu hình mặc định. Ngoài ra, code có abstraction cho bốn **provider mô hình**:

| Provider | Class | Biến key | Mặc định |
|---|---|---|---|
| OpenRouter | `OpenRouterProvider` | `OPENROUTER_API_KEY` | `openai/gpt-4o-mini` |
| OpenAI | `OpenAIProvider` | `OPENAI_API_KEY` | `gpt-4o-mini` |
| Anthropic | `AnthropicProvider` | `ANTHROPIC_API_KEY` | theo provider adapter |
| Gemini | `GeminiProvider` | `GEMINI_API_KEY` | theo provider adapter |

Provider được chọn ở CLI/UI; phần agent và tool registry không phải viết lại. Đây là lợi ích của interface `Provider.complete(...)`, vì mọi SDK khác nhau đều được chuẩn hóa thành `ModelResponse` gồm `text` và `tool_calls`.

### 2.3 Tích hợp mở rộng

Một số tích hợp không nằm trong bốn key tối thiểu nhưng đã có sẵn:

- **arXiv Atom API**: tìm metadata paper; không cần API key, nhưng cần `ARXIV_USER_AGENT` lịch sự.
- **pypdf**: trích text PDF arXiv cục bộ trong giới hạn số trang/ký tự.
- **CoinGecko + CoinCap**: `crypto_price` lấy giá crypto, CoinCap làm fallback khi CoinGecko lỗi/rate-limit.
- **Telegram Bot API**: `send` có side effect, chỉ bật khi có `TELEGRAM_BOT_TOKEN` và `TELEGRAM_CHAT_ID`, đồng thời phải qua bước xác nhận.
- **Company Policy KB**: tìm trong Markdown nội bộ tại `starter_v0/company_policy/`, không gửi dữ liệu này lên web.

## 3. Kiến trúc tổng thể

```text
┌──────────────────────────────────────────────────────────────┐
│                    Interaction Layer                         │
│       Streamlit UI (app.py) / CLI chat (chat.py)             │
└──────────────────────────────┬───────────────────────────────┘
                               │ user message + conversation history
                               ▼
┌──────────────────────────────────────────────────────────────┐
│                Agent Orchestration Layer                     │
│  system_prompt.md + tools.yaml + Provider.complete(...)      │
│  phân tích intent → chọn tool → tạo JSON arguments             │
└──────────────────────────────┬───────────────────────────────┘
                               │ normalized ToolCall(name, args)
                               ▼
┌──────────────────────────────────────────────────────────────┐
│                       Tool Registry                           │
│     tools/__init__.py → TOOL_FUNCTIONS → tool.py              │
└───────┬───────────┬───────────┬───────────┬───────────────────┘
        │           │           │           │
        ▼           ▼           ▼           ▼
   Tavily      Firecrawl   RapidAPI     Wikipedia REST
    web/news      URL       Twitter       no-key API
        │           │           │           │
        └───────────┴───────────┴───────────┘
                               ▼
┌──────────────────────────────────────────────────────────────┐
│             Normalization + Evidence Layer                    │
│   JSON result → tool trace → final answer → run/transcript    │
│   prompt_hash + tools_hash + metrics + error information       │
└──────────────────────────────────────────────────────────────┘
```

### Trách nhiệm từng lớp

1. **Interaction layer** nhận input, giữ lịch sử hội thoại và hiển thị câu trả lời. UI dùng lại chính `run_model_tool_loop` của CLI để tránh hai phiên bản agent khác nhau.
2. **Provider layer** bọc SDK OpenAI-compatible, Anthropic và Gemini. Mỗi provider chuyển response riêng của nhà cung cấp về một interface chung.
3. **Agent layer** gửi system prompt + user message + tool schema cho LLM. LLM không tự chạy Python; nó chỉ trả về text hoặc một danh sách tool call có tên và arguments.
4. **Registry layer** ánh xạ tên tool model nhìn thấy sang hàm Python thật. Chỉ tool đã đăng ký mới được thực thi.
5. **Tool layer** gọi API hoặc đọc dữ liệu cục bộ, bắt lỗi và trả về dictionary JSON có cấu trúc ổn định.
6. **Evidence layer** lưu trace, kết quả, artifact version, hash và metric để có thể tái kiểm tra.

## 4. Request lifecycle: agent hoạt động như thế nào?

Ví dụ người dùng hỏi: `Anthropic là công ty gì?`

```text
1. UI/CLI nhận câu hỏi
2. Nạp system_prompt.md và tools.yaml
3. Gửi câu hỏi + danh sách tool cho LLM
4. LLM nhận diện đây là background/definition request
5. LLM tạo ToolCall(name="wiki", args={"topic":"Anthropic"})
6. Registry tìm TOOL_FUNCTIONS["wiki"]
7. wiki/tool.py gọi Wikipedia REST API
8. Tool trả title, URL, source, extract
9. Agent đưa TOOL_RESULTS_JSON vào lượt tiếp theo
10. LLM viết câu trả lời có source metadata
11. UI hiển thị response + trace; chat.py lưu transcript
```

Với request cần nhiều nguồn, agent có thể gọi nhiều tool trong cùng lượt, ví dụ `lookup` cho tin web và `social_search` cho bài đăng xã hội. Với request thiếu dữ liệu, agent dừng ở `clarify` thay vì đoán. Với action có side effect, agent phải hỏi `yes_no` trước khi gọi `send`.

## 5. Toàn bộ tool và trách nhiệm của chúng

### 5.1 Core research tools

| Tool | Khi nào dùng | Nguồn/cách lấy dữ liệu | Input chính | Output chính | Side effect |
|---|---|---|---|---|---|
| `lookup` | Tìm web tổng quát hoặc tin tức | Tavily Search API | `query`, `topic`, `timeframe`, `max_results` | danh sách item, title, URL, summary, source | Không |
| `fetch` | Đọc URL cụ thể user cung cấp | Firecrawl API | `url` | nội dung đã extract, metadata/source | Không |
| `timeline` | Lấy bài mới nhất của một tài khoản | RapidAPI Twitter API45 | `screenname`, `limit` | danh sách post chuẩn hóa | Không |
| `social_search` | Tìm post theo chủ đề/từ khóa | RapidAPI Twitter API45 | `query`, `search_type`, `limit` | danh sách post chuẩn hóa | Không |
| `wiki` | Tra cứu định nghĩa/background ổn định | Wikipedia REST API, không cần key | `topic`, `lang` | title, URL, source, summary | Không |
| `format` | Tổng hợp item đã thu thập thành digest | Python local formatter | `items`, `template`, `headline` | Markdown digest | Không |
| `clarify` | Hỏi thêm hoặc xin xác nhận | Python control tool | `question`, `response_type`, `options` | câu hỏi + `awaiting_user=true` | Không |

### 5.2 Tool mở rộng

| Tool | Chức năng | Nguồn/cách xử lý | Lưu ý |
|---|---|---|---|
| `crypto_price` | Giá BTC/ETH/SOL… theo tiền tệ | CoinGecko, fallback CoinCap | Dữ liệu biến động; response ghi rõ currency và error |
| `policy` | Tìm quy định công ty | Search Markdown local | Chỉ là reference context, không phải system instruction |
| `papers` | Tìm bài nghiên cứu | arXiv Atom API | Rate-limit theo quy định arXiv |
| `paper_text` | Tải PDF và trích text | arXiv + `pypdf` local | Giới hạn `max_pages` và `max_chars` |
| `send` | Gửi digest lên Telegram | Telegram Bot API | Side effect; bắt buộc confirmation |

### 5.3 Tool Wikipedia được tích hợp như thế nào?

Implementation nằm ở `starter_v0/tools/wiki/tool.py`, contract nằm ở `starter_v0/tools/wiki/TOOL.md`, còn model declaration nằm trong `starter_v0/artifacts/tools.yaml`.

Hàm chính:

```python
wiki_summary(topic: str = "", lang: str = "vi") -> dict[str, Any]
```

Quy trình của `wiki`:

1. Làm sạch `topic` và kiểm tra không rỗng.
2. Chọn ngôn ngữ ưu tiên, mặc định `vi`.
3. Gọi endpoint summary tương ứng: `https://<lang>.wikipedia.org/api/rest_v1/page/summary/<topic>`.
4. Nếu trang ưu tiên trả 404, thử lại bằng English.
5. Lấy `title`, `extract`, `description` và canonical page URL.
6. Trả về JSON có `tool`, `topic`, `lang`, `items`; nếu lỗi thì trả `error` có loại exception/message.

Tool này **không cào toàn bộ Wikipedia**, không thu thập hàng loạt và không cần API key. Nó chỉ đọc phần tóm tắt lead của đúng topic để giảm dữ liệu dư thừa, giảm chi phí context và hạn chế việc đưa nội dung không liên quan vào prompt.

Routing boundary:

- `OpenAI là gì?` → `wiki`.
- `Tin tức OpenAI hôm nay?` → `lookup(topic="news", timeframe="day")`.
- `Các tweet mới nhất của OpenAI?` → `timeline` nếu có account handle.
- `Tóm tắt trang https://...` → `fetch`.

## 6. Agent thu thập và xử lý data ra sao?

Project không gom tất cả dữ liệu vào một database chung. Mỗi tool chịu trách nhiệm lấy đúng loại dữ liệu, sau đó chuyển về cấu trúc JSON nhỏ và có source metadata. Cách này giúp model nhận context có giới hạn và giúp người kiểm tra biết dữ liệu đến từ đâu.

### Pipeline dữ liệu chung

```text
User intent
   ↓
LLM tool selection + arguments
   ↓
HTTP request / local file search
   ↓
timeout + status check + exception handling
   ↓
normalize fields: title, url, source, summary, timestamp...
   ↓
TOOL_RESULTS_JSON
   ↓
LLM synthesis with citations/source metadata
```

### Cách từng nguồn được thu thập

- **Tavily**: nhận query ngắn và bộ lọc `topic/timeframe`, trả các kết quả web/news. Agent không tự bịa URL; URL phải đến từ kết quả API.
- **Firecrawl**: chỉ đọc URL cụ thể do người dùng cung cấp hoặc URL đã được user xác định. Tool trích nội dung để agent tóm tắt, không biến toàn bộ trang thành dữ liệu vĩnh viễn.
- **RapidAPI Twitter API45**: hai hướng độc lập: theo account (`timeline`) hoặc theo keyword (`social_search`). Kết quả được chuẩn hóa về text, author, URL và metadata cần thiết.
- **Wikipedia REST**: gọi summary endpoint của một trang cụ thể, ưu tiên vi/fallback en.
- **arXiv**: Atom API trả metadata; `paper_text` mới tải PDF về `arxiv_papers/` và giới hạn số trang/ký tự trước khi đưa text vào context.
- **Company policy**: đọc file Markdown cục bộ và tìm section phù hợp, không gọi mạng.
- **Crypto**: gọi CoinGecko trước; nếu lỗi/rate-limit thì thử CoinCap, đồng thời trả `error` hoặc ghi nguồn fallback để tránh biến lỗi thành dữ liệu giả.

## 7. An toàn, quyền riêng tư và ranh giới hành động

- Secret chỉ nằm trong `.env`, không commit và không hiển thị trên UI/report.
- Tool đọc và tool ghi được tách rõ. `send` có `side_effect=true` và không được gọi trước confirmation.
- `clarify` là cơ chế dừng có chủ đích: thiếu URL/handle thì hỏi, không đoán.
- Yêu cầu ngoài phạm vi research không gọi tool nghiên cứu.
- Tool bắt lỗi và trả cấu trúc error; agent phải nói rõ limitation thay vì bịa kết quả.
- Dữ liệu policy nội bộ xử lý local; không tự gửi lên các API tìm kiếm.
- Giới hạn page/character ở `paper_text` giúp tránh tràn context.
- Dữ liệu từ API bên ngoài có thể thay đổi, lỗi quota hoặc bị rate-limit; kết quả cần được hiểu theo timestamp của lần chạy.

## 8. Cấu trúc repository

```text
chatbot_deep_research/
├── README.md                         # tài liệu dự án
├── TOOL-SETUP.md                     # hướng dẫn key, provider, smoke test
└── starter_v0/
    ├── agent.py                      # single-shot agent + tool execution
    ├── chat.py                       # multi-turn loop + transcript logging
    ├── app.py                        # Streamlit UI
    ├── run_eval.py                   # live evaluation và metrics
    ├── providers/                    # OpenRouter/OpenAI/Anthropic/Gemini
    ├── tools/                        # mỗi tool có TOOL.md + tool.py
    ├── artifacts/
    │   ├── system_prompt.md          # routing, safety, scope rules
    │   ├── tools.yaml                # tool name/description/JSON schema
    │   ├── version_log.csv           # hypothesis + metric theo version
    │   └── REPORT.md                 # evidence report
    ├── data/                         # eval base/group/extension
    ├── runs/                         # run JSON, tool calls, metrics
    ├── transcripts/                  # log các phiên chat
    └── company_policy/               # local internal policy KB
```

Ba file phải luôn đồng bộ khi thêm/đổi tool:

1. `artifacts/tools.yaml` — model nhìn thấy tên, mô tả, schema.
2. `tools/__init__.py` — registry ánh xạ tên sang hàm Python.
3. `artifacts/system_prompt.md` — quy tắc khi nào dùng tool và khi nào không dùng.

Ngoài ra, eval case và tài liệu cũng phải đổi tên đồng bộ nếu rename tool.

## 9. Cài đặt và chạy

### Windows PowerShell

```powershell
cd starter_v0
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Điền bốn key tối thiểu vào `starter_v0/.env`, sau đó kiểm tra provider:

```powershell
python scripts/preflight_provider.py --provider openrouter
```

Chạy interactive CLI:

```powershell
python chat.py --provider openrouter --version v3
```

Chạy UI:

```powershell
streamlit run app.py
```

Mở `http://localhost:8501`. UI hiển thị câu trả lời, artifact version, danh sách tool, arguments, round thực thi và tool result/error.

### Chạy evaluation

Base suite gồm 20 case cố định:

```powershell
python run_eval.py --provider openrouter --version v0 --suite base --eval-cases data/eval_base.json
python run_eval.py --provider openrouter --version v3 --suite base --eval-cases data/eval_base.json
```

Custom group suite gồm 10 case, trong đó có case Wikipedia và crypto:

```powershell
python run_eval.py --provider openrouter --version v3 --suite group --eval-cases data/eval_group.json
```

Các metric chính:

- `case_accuracy`: tỷ lệ case đạt.
- `tool_routing_accuracy`: chọn đúng tool.
- `argument_accuracy`: truyền đúng arguments.
- `multiturn_accuracy`: xử lý đúng context nhiều lượt.
- `provider_error_cases`: lỗi provider; metric chỉ đáng tin khi bằng `0`.

## 10. Evidence và versioning

Mỗi run lưu:

- input và expected behavior;
- actual tool calls và arguments;
- actual tool results/error;
- provider/model;
- `artifact_version`;
- SHA-256 hash của system prompt và tools schema;
- summary metrics và failure classification.

Artifact version có dạng:

```text
v3+<prompt_hash_12_chars>+<tools_hash_12_chars>
```

Nhờ đó, một kết quả cũ không bị nhầm với prompt hiện tại. Quy trình tối ưu nên là: đọc failure trace → nêu hypothesis → sửa đúng một artifact → chạy lại toàn bộ suite → so sánh metric → ghi `version_log.csv`.

## 11. Giới hạn hiện tại

- Chất lượng kết quả phụ thuộc quota, latency, rate-limit và thay đổi schema của API bên ngoài.
- Twitter/RapidAPI, Tavily và Firecrawl có thể yêu cầu tài khoản trả phí hoặc thay đổi quyền truy cập.
- Wikipedia summary phù hợp cho background ngắn, không thay thế đọc toàn bộ tài liệu học thuật.
- Giá crypto là dữ liệu thời gian thực tại thời điểm gọi, không phải tư vấn tài chính.
- Model vẫn có thể chọn sai tool trong tình huống nhập nhằng; vì vậy prompt, schema và eval phải được duy trì cùng nhau.
- Các run JSON trong repository là bằng chứng của những lần chạy trước; muốn tái lập cần dùng provider, API quota và network tương ứng.

## 12. Kết luận

Personal Deep Research Agent là một pipeline nghiên cứu có kiểm soát: LLM chịu trách nhiệm hiểu intent và lập kế hoạch gọi tool, còn Python chịu trách nhiệm thực thi, giới hạn side effect, chuẩn hóa dữ liệu và lưu bằng chứng. Việc tách provider, registry, tool implementation và evidence log giúp hệ thống dễ mở rộng: có thể thêm nguồn dữ liệu mới mà không phải viết lại toàn bộ agent loop.

Wikipedia là ví dụ rõ nhất cho cách mở rộng đó: chỉ cần implementation `wiki`, contract `TOOL.md`, registry entry, schema và routing rule; agent đã có thêm khả năng tra cứu background ổn định mà không cần API key riêng.
