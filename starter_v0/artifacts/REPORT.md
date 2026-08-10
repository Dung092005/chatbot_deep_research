# Personal Research Agent — Evidence Report

## Phần A — Giới thiệu

Đây là một research agent có khả năng nhận yêu cầu tiếng Việt, lựa chọn tool phù hợp, gọi API thật, xử lý kết quả và trả lời kèm source metadata. Agent không chỉ sinh câu trả lời tự do; mỗi quyết định gọi tool được ghi lại trong run JSON/transcript để có thể kiểm tra và đánh giá.

Các năng lực chính gồm tìm web/news, tìm bài đăng mạng xã hội, đọc URL, tra cứu nền tảng Wikipedia, lấy giá crypto, tổng hợp digest Markdown, tìm policy nội bộ và tìm/trích xuất paper arXiv. Hành động gửi Telegram được tách riêng và phải có xác nhận rõ ràng.

## Tool mới và tool nổi bật

- `wiki`: gọi Wikipedia REST API, ưu tiên ngôn ngữ được yêu cầu và fallback sang English. Dùng cho “X là gì/là ai?”, không dùng cho breaking news.
- `crypto_price`: gọi CoinGecko và fallback CoinCap để lấy giá crypto theo symbol/currency.
- `clarify`: kiểm soát thiếu thông tin và confirmation boundary.
- `format`: chỉ định dạng dữ liệu đã thu thập; không tự tạo dữ liệu.

## Phần B — Bằng chứng định lượng

Các run lịch sử trong `runs/` được chạy bằng OpenRouter và ghi lại provider errors, tool calls, arguments, tool results, hashes của prompt/schema và case metrics.

| Version | Base accuracy | Thay đổi chính |
|---|---:|---|
| v0 | 70% (14/20) | Baseline |
| v1 | 95% (19/20) | Boundary thiếu thông tin, xác nhận và out-of-scope |
| v2 | 90% (18/20) | Làm rõ schema; lộ regression multi-turn |
| v3 | 100% (20/20) | Mapping handle, latest-turn rule và Wikipedia |

Tất cả các run trên đều có `provider_error_cases=0`. Các file run là bằng chứng lịch sử; muốn tạo kết quả mới cần chạy lại với API key và điều kiện mạng tương ứng.

## Reflection

Kết quả cho thấy prompt và tool declaration là một phần của giao diện điều khiển model. Mô tả rõ boundary giúp agent hỏi lại đúng lúc, còn schema rõ giúp giảm lỗi argument. Mỗi version nên thay đổi một hypothesis, chạy lại toàn bộ suite và đọc trace thay vì chỉ nhìn câu trả lời cuối.
