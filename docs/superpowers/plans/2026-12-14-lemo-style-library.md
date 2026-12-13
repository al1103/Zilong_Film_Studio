# Lemo-Opuscar Style Library Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Đưa 99 hướng dẫn style Lemo-Opuscar vào repo Opuscraft với attribution/giấy phép đúng, rồi push `main`.

**Architecture:** Lưu các `STYLE.md` nguyên văn trong `shotcraft/lemo-opuscar/styles/<slug>/`, kèm mục lục nguồn và README giấy phép riêng. Không gộp giấy phép CC BY-NC vào MIT ở repo gốc; giữ và đẩy các thay đổi video đang có.

**Tech Stack:** Git/GitHub CLI, upstream GitHub API, Markdown tĩnh; không thêm dependency.

**Spec:** `docs/superpowers/specs/2026-12-14-lemo-opuscar-style-library-design.md`

## Global Constraints

- Chỉ đưa 99 `STYLE.md` của style thật, loại trừ `styles/_template/`.
- Không chép `DEMO.md`, code demo, hình, âm thanh, video hay dependency upstream.
- Giữ nguyên văn bản các `STYLE.md`; ghi nguồn upstream revision `439b98af08b04400f8fd8a8dd19cd773c0c96532`.
- Các tệp upstream thuộc CC BY-NC 4.0; giấy phép MIT gốc không bao phủ chúng.
- Chỉ tiếp tục với điều kiện chia sẻ tài liệu phi thương mại đã được người dùng xác nhận; filmmaking thương mại được upstream cho phép theo điều khoản bổ sung.
- Giữ các thay đổi hiện có trong `src/Teardown.jsx` và `out/shazam-lemo-opuscar.mp4`; không viết lại lịch sử Git.

## Review Focus

- Có đủ 99 style thật, không sót style hoặc thêm `_template` — kiểm tra số lượng và slug.
- Nội dung hướng dẫn không bị sửa hoặc cắt khi nhập — so sánh hash từng tệp với đúng upstream revision.
- README không tạo ấn tượng rằng MIT áp dụng lên hướng dẫn CC BY-NC — kiểm tra ranh giới giấy phép và attribution.
- Không vô tình kéo theo tệp demo hoặc tài nguyên bên thứ ba — kiểm tra danh sách file được stage.
- Push không ghi đè commit upstream của repo Opuscraft — kiểm tra `origin/main` là tổ tiên trước khi push fast-forward.

---

### Task 1: Import và xác minh 99 hướng dẫn

**Files:**
- Create: `shotcraft/lemo-opuscar/README.md` — nguồn, attribution, CC BY-NC 4.0, điều kiện phi thương mại và phạm vi giấy phép riêng.
- Create: `shotcraft/lemo-opuscar/styles/README.md` — mục lục upstream để các liên kết tương đối tới style hoạt động trong repo mới.
- Create: `shotcraft/lemo-opuscar/styles/<slug>/STYLE.md` — đúng 99 hướng dẫn từ revision đã ghim.
- Existing: `src/Teardown.jsx`, `out/shazam-lemo-opuscar.mp4` — giữ nguyên thay đổi video hiện có.

**Interfaces:**
- Consumes: upstream `lemomo-ai/lemo-opuscar` commit `439b98af08b04400f8fd8a8dd19cd773c0c96532`, `styles/README.md`, `styles/<slug>/STYLE.md`.
- Produces: một cây style tra cứu dưới `shotcraft/lemo-opuscar/styles/` và một notice giấy phép cục bộ.

- [ ] Lấy đúng revision upstream vào thư mục tạm ngoài repo và chọn tệp `styles/README.md` cùng `styles/<slug>/STYLE.md`, bỏ `_template`.
- [ ] Nhập các tệp đã chọn vào đường dẫn đích; tạo `shotcraft/lemo-opuscar/README.md` ghi holder, attribution, liên kết CC BY-NC 4.0, commit nguồn, phạm vi giấy phép và rằng MIT gốc không áp dụng cho thư mục này.
- [ ] Kiểm tra đủ 99 `STYLE.md`, mục lục trỏ được tới từng file, không có DEMO/code/assets, và so sánh SHA-256 từng `STYLE.md` với nguồn.
- [ ] Chạy `git diff --check`.

**Expected:** 99 hướng dẫn nguyên văn và một mục lục tương ứng; không có `_template` hay tài nguyên demo; mọi hash trùng nguồn; `git diff --check` sạch.

### Task 2: Commit và push

**Files:**
- Stage chỉ: `shotcraft/lemo-opuscar/`, `src/Teardown.jsx`, `out/shazam-lemo-opuscar.mp4`, spec và plan này.

**Interfaces:**
- Consumes: cây style đã kiểm chứng từ Task 1; repo `origin/main` hiện ở `ccf15b2c74e868a1ac03235075e479e70013e641`.
- Produces: commit trên `origin/main` chứa style docs và thay đổi video đang chờ.

- [ ] Xác nhận `origin/main` vẫn là tổ tiên của `HEAD`; kiểm tra `git status`/staged list để không kèm file khác.
- [ ] Commit với thông điệp mô tả nhập style Lemo-Opuscar và bản video Shazam.
- [ ] Push fast-forward `main` lên `origin`.
- [ ] So sánh `git rev-parse HEAD` với `git ls-remote origin refs/heads/main` và kiểm tra trạng thái working tree.

**Expected:** hash local/remote trùng nhau, `origin/main` được cập nhật, không có thay đổi ngoài phạm vi đã nêu.
