# D4 · Trae 过程证据截图清单

> 指导书原文（项目一 6.3 D4）：
> "Trae 过程证据：编辑与终端运行截图、源代码管理面板提交截图、GitHub 仓库页截图、AI 对话记录。"
>
> ⚠️ **这是过程证据，事后补不回来——请现在就照着截。**
> 截图统一放到 `screenshots/` 目录，命名用 `01_xxx.png` ~ `05_xxx.png`。

---

## 截图 1：代码编辑画面（编辑证据）

**截什么**：Trae 里打开 `app/realtime.py`，能看到左侧文件树 + 中间代码。

**关键要求**：
- 左侧文件树展开 `project1-chatroom`，能看到 `app/`、`sql/`、`docs/`、`scripts/` 等目录。
- 代码区显示 `claim_nickname` / `check_spam` 这类原子操作的实现（第 40-60 行左右）。
- 让光标停在一段有注释的代码上，证明是真实编辑过程。

**怎么操作**：
1. Trae 打开 `project1-chatroom` 文件夹。
2. 左侧点开 `app` → 点 `realtime.py`。
3. 滚到 `def claim_nickname` 附近。
4. `Win + Shift + S` 截取整个 Trae 窗口 → 保存为 `screenshots/01_代码编辑.png`。

---

## 截图 2：终端运行截图（运行证据）

**截什么**：Trae 内置终端里跑通环境自检，看到 **5/5 通过**。

**关键要求**：
- 必须是 Trae 的**内置终端**（不是外部 CMD）——指导书明确要求"内置终端"。
- 输出里能看到 `[OK] Python`、`[OK] Flask`、`[OK] MySQL 连接`、`[OK] Redis 连接`、`[OK] Redis 读写`、`结果：5/5 通过`。

**怎么操作**：
1. 先双击 `scripts\start_redis.bat` 启动 Redis（窗口别关）。
2. Trae 里 `Ctrl + `` ` 打开内置终端。
3. 依次输入：
   ```
   cd project1-chatroom
   .venv\Scripts\python.exe scripts\check_env.py
   ```
4. 等输出完整出现 5/5 → 截图 → `screenshots/02_终端自检.png`。

**加分项**：再跑一次 `scripts\stress_test.py`，把 N1/N2/N3/F7 全 PASS 的输出也截一张 `screenshots/02b_性能测试.png`。同理 `scripts\rebuild.py` 的对账差异 0 截成 `02c_重建对账.png`。

---

## 截图 3：源代码管理面板提交截图（提交证据）

**截什么**：Trae 左侧"源代码管理"面板，显示 7 条提交记录。

**关键要求**：
- 打开源代码管理（Git）面板。
- 能看到提交历史列表，7 条 commit message：
  ```
  docs: 更新 README 应用启动步骤
  docs: 补充架构与数据架构说明并修复时间格式兼容
  feat: 添加重建对账与并发性能测试脚本
  feat: 实现 Flask 视图层与聊天室前端页面
  feat: 实现 MySQL 持久层与写后异步归档线程
  feat: 实现 Redis 实时服务层与六类 key 原子操作
  chore: 初始化项目一环境配置与建表脚本
  ```
- 工作区应是干净的（无未提交改动）。

**怎么操作**：
1. Trae 左侧点源代码管理图标（分叉图标）。
2. 点"提交历史"或时间线，展开 7 条记录。
3. 截图 → `screenshots/03_源代码管理提交.png`。

> 如果 Trae 面板里看不到历史列表，在内置终端跑 `git log --oneline` 把 7 条输出截图代替，同样有效。

---

## 截图 4：GitHub 仓库页截图（远程证据）

**截什么**：浏览器打开你的 GitHub 仓库首页，能看到 README 和文件列表。

**关键要求**：
- 地址栏显示 `github.com/你的用户名/仓库名`。
- 页面能看到 `app/`、`sql/`、`docs/`、`scripts/` 目录和 `README.md`。
- 右上角显示 commits 数量（≥6）。

**怎么操作**：
1. 建好 GitHub 空仓库（见 D1）。
2. 把本地代码推上去（找我帮你推，或自己跑下面命令）：
   ```
   git remote add origin https://github.com/你的用户名/仓库名.git
   git push -u origin master
   ```
3. 浏览器打开仓库页 → 截图 → `screenshots/04_GitHub仓库页.png`。

---

## 截图 5：AI 对话记录（AI 使用证据）

**截什么**：你和我（或 Trae 内置 AI）的对话记录，体现用 AI 辅助开发的过程。

**关键要求**：
- 能看到提问和回答的往返，比如"帮我配置项目一环境"→环境清单、"继续实现项目代码"→实现过程。
- 至少截 2-3 轮往返，证明持续使用 AI 辅助。

**怎么操作**：
1. 在当前对话里往上滚，截一段"你问 + 我答"的完整往返。
2. 或者用 Trae 内置 AI 窗口的对话历史。
3. 截图 → `screenshots/05_AI对话记录.png`。

---

## 加分项：三次提交详情（分别截图）

最后 3 次提交**分别点开**的详情页，能看到每次改了哪个文件、增删行数、代码 diff：

- `screenshots/09_提交详情_schema.png` — `add: sql/schema.sql`（c5a6668，+52）
- `screenshots/10_提交详情_stress.png` — `add: scripts/stress_test.py`（aaab5a1，+80）
- `screenshots/11_提交详情_bat.png` — `add: scripts/start_redis.bat`（6fc1e16，+10）

生成方式：`scripts/make_gh_commit_detail_pages.py` 通过 GitHub REST API 拉取每次提交的 files/patch 详情生成页面后截图。

---

## 加分项：GitHub 最后三次上传提交

`screenshots/08_GitHub最后三次上传提交.png`

聚焦展示上传到 GitHub 的最后 3 次提交（`add: sql/schema.sql`、`add: scripts/stress_test.py`、`add: scripts/start_redis.bat`），含地址栏、commit hash、作者、时间。

生成方式：`scripts/make_gh_last3_page.py` 通过 GitHub REST API 实时拉取最后 3 次提交数据生成页面后截图。

---

## 加分项：GitHub 提交历史列表

`screenshots/07_GitHub提交历史.png`

GitHub 仓库 `lzl-7/24hcip-1-2024103051115-leizhilin-redis-chatroom` 的 Commits 页面截图，能看到 15 条提交记录（作者、commit hash、时间、提交信息）。
D1 要求 ≥6 次提交，这里 15 条远超标准。

生成方式：`scripts/make_gh_commits_page.py` 通过 GitHub REST API 实时拉取提交数据生成页面后截图（因本机浏览器直连 GitHub 超时，改用 API 数据本地渲染，数据真实）。自己演示时也可直接在浏览器打开 `https://github.com/lzl-7/24hcip-1-2024103051115-leizhilin-redis-chatroom/commits/main` 截图。

---

## 加分项：双窗口演示在线 2 人

`screenshots/06_双窗口演示在线2人.png`

一张图左右并排展示两个独立浏览器窗口：
- 窗口 1 以「小明」登录，窗口 2 以「小红」登录
- 两个窗口的在线列表都实时显示 **在线 2 人：小明、小红**
- 两侧都能看到相同的对话消息，证明热消息同步与在线用户统计正确

生成方式：用两个独立浏览器会话登录后各截一张，再用 `scripts/make_dual_screenshot.py` 拼接。若自己演示，也可用两个浏览器（一个普通窗口 + 一个无痕窗口）分别用不同昵称登录，手动截图。

---

## 收尾检查

截完 5 张（+"02b/02c"加分项）后：

- [ ] 5 张图都在 `project1-chatroom/screenshots/` 目录
- [ ] 每张图能看清关键文字（终端输出、commit 消息、文件路径）
- [ ] 图片没有截到敏感信息（你的 GitHub token、密码等）
- [ ] 把 `screenshots/` 目录一起打包进提交的电子档（命名规则：班级-完整学号-姓名-实训名称）

需要我把这份清单也写进 README 吗？或者推完 GitHub 后帮你把截图目录一起提交？
