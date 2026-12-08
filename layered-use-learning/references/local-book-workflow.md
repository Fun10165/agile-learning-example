# 本地书库与阅读器衔接参考（可选）

### 6.2 读整本书与缺失领域主动寻源（MarginNote 5 + MinerU 按页书库）
1. **先读 `mn-bridge` 运行时规程**，拉取用户当前学习集的新增摘录、脑图与标红/带 `#gap` 的卡壳页码；
2. 若该书已入 `~/books_md/library.db`，直接用 `uv run --project ~/Developer/mineru_ocrmypdf python ~/Developer/mineru_ocrmypdf/mineru_batch.py page <book_id> <page_no> --context 1` 取精确 LaTeX/代码块上下文；
3. 若该书在本地（MarginNote `MNDocs` / `~/Downloads`）但尚未转换：**直接整本上传解析并入库**（`dual_track.py acquire --ingest-pdf <pdf>`，不要只切几页——MinerU 的瓶颈在传输而非页数，整本转换一次方便永久复用）；
4. 若本地书架确实缺少该领域一手资料：用 `dual_track.py acquire "<主题>"` 主动检索权威免费公开的一手 PDF/标准草案/开源教材，确认后直接 `parse-url` 整份入库；
5. 按上述「当前工作层 + 真实微任务 + 三态归因」消化完卡壳点后，只在用户确认时将精简结论写回 MarginNote 或运行 `dual_track.py cards <slug>` 把真实 `blocks` 推入 Anki（Anki 未开时自动入 `~/learn/_anki_outbox/pending/`，下次打开 Anki 自动导入）。
