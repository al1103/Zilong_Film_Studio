# Project memory — Zilong_Film_Studio

## Quy tắc bắt buộc với MỌI model (chủ repo, 21/12/2026)

**Bất kể dùng model nào (Claude, WorkBuddy, Codex, model khác), mọi dự án video trong repo này đều PHẢI đi qua bộ studio-agent. Không được tự làm trọn một video một mình.**

- Đọc trước: `docs/studio-agents.md`, `CLAUDE.md` (mục "Luôn chia việc cho agent"), `.claude/agents/*.md`.
- Phiên chính đóng vai **đạo diễn**: mở sổ bằng `node tools/studio.mjs intake <thư mục> --brief|--genre [--dimension 3d]`.
- Gọi đúng vai: `studio-a0-facts` … `studio-a10-qc`; `video-reviewer` + `video-approver` ở cổng A8 và A10.
- Ghi cổng bằng `node tools/studio.mjs gate <dir> <A0..A10> pass|fail --done "..." --measure "..." --blocked "..." [--to A2]`.
- A0 và A1 chạy song song; A2 chờ cả hai. Trượt thì trả về đúng agent sở hữu; **không ai sửa bài của agent khác**.
- Quá 3 vòng sửa: đạo diễn tự quyết (`studio.afterMaxRounds: "director"`), không hạ ngưỡng, không hỏi chủ repo trừ các việc được liệt kê riêng (YouTube, tiền, tài khoản/bảo mật, xoá không undo).
- Báo cáo 3 dòng sau mỗi cổng: Xong / Số đo / Vướng.
- `video-approver` DUYỆT xong thì A8 dựng bản đầy đủ ngay, không chờ chủ repo.

### Lỗi đã từng mắc (21/12/2026) — không lặp lại

- Đã clone/merge/render/sửa brief/SRT và dùng **một agent generic** để phản biện kịch bản, **không mở sổ studio, không chạy A0–A10, không dùng `video-reviewer`/`video-approver`**.
- Lý do kỹ thuật từng gặp: thể thức `town` chưa có profile trong `shotcraft/studio-profiles.json`; `profileFor` trả `story` → pipeline `make-comic.sh` (sai, phải `make-blocky.sh`). Cách đúng: A1 đo ≥3 mẫu, thêm profile `town`, đạo diễn soát, rồi mới `intake`.
- Công cụ Agent có thể không expose tên `studio-a2-script`...; khi đó **đọc file `.claude/agents/<tên>.md` và giao đúng vai cho agent generic**, không được bỏ qua cổng.

## Thói quen khác của chủ repo

- Không render lại khi chưa dặn; lưu config là lưu config, không tự dựng.
- Muốn push thì push thẳng nhánh được chỉ định; PR #69 đã merge lúc 17:07, các commit sau lên `main` trực tiếp.
- Đây là repo tiếng Việt: trả lời và viết docs/brief bằng tiếng Việt.
