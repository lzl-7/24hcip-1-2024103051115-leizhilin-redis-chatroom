# 项目一：用 Redis 开发一个聊天室网站

> 计算机学院 2026-2027-1《酒店卡口基于 NoSQL 数据库检索技术》综合实训
> 数据存储组合：**MySQL 8.0（权威持久层）+ Redis 5.0（实时缓存与状态层）**
> 架构：分层单体 + 旁路缓存（Cache-Aside）+ 热冷分层存储

## 一、环境清单（开发机已配置完成；换机器见第六节）

| 组件 | 版本 | 状态 | 位置 / 说明 |
|---|---|---|---|
| Python | 3.13.12 | ✅ | `C:\Users\潇潇\.workbuddy\binaries\python\versions\3.13.12` |
| MySQL Server | 8.0.44 | ✅ | 系统已装，随 Windows 服务运行，端口 3306 |
| Redis | 5.0.14.1 | ✅ | `C:\Users\潇潇\.workbuddy\binaries\redis`，端口 6379 |
| Trae CN | 3.4.28 | ✅ | 系统已装（AI IDE） |
| Git | 2.55.0 | ✅ | 系统已装 |
| Flask | 3.1.3 | ✅ | 项目虚拟环境内 |
| PyMySQL | 1.2.4 | ✅ | 项目虚拟环境内 |
| redis-py | 8.2.0 | ✅ | 项目虚拟环境内 |
| pipenv | 2026.12.4 | ✅ | 项目虚拟环境内 |

## 二、日常启动（每次开发前）

MySQL 是系统服务，开机自启，无需操作。**Redis 需要手动启动一次**：

1. 双击 `scripts\start_redis.bat`，保持窗口开启（关掉窗口 = 停 Redis）。
2. 双击 `scripts\check_env.bat` 验证，看到 `5/5 通过` 即可开工。
3. 启动应用：`run.py`（或 `.venv\Scripts\python.exe run.py`），浏览器打开 `http://127.0.0.1:5000`。

> 也可以让 Redis 常驻：以管理员身份运行一次
> `"C:\Users\潇潇\.workbuddy\binaries\redis\redis-server.exe" --service-install "C:\Users\潇潇\.workbuddy\binaries\redis\redis-project1.conf" --service-name RedisProject1`
> 然后 `net start RedisProject1`，即开机自启。（本机安全策略禁止我代为注册服务，故提供脚本由你决定。）

## 三、数据库连接参数

连接参数统一放在 `.env`（已被 `.gitignore` 忽略，**不会提交到仓库**）。
首次使用：`copy .env.example .env`，然后按本机实际值填写口令。

```python
# .env 中的键（.env.example 为占位模板，不含真实口令）
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=chatapp
MYSQL_PASSWORD=<你的 MySQL 口令>
MYSQL_DB=chatroom_project1
REDIS_HOST=127.0.0.1
REDIS_PORT=6379
REDIS_DB=0
```

- 项目统一使用权限受限的 `chatapp` 账号，不使用 root。
- 本仓库仅含 `.env.example` 占位文件，不含任何真实口令或密钥。
- 建表脚本：`sql\schema.sql`（账号表 / 消息表 / 审计表，含唯一约束与索引）。

## 四、目录结构

```
project1-chatroom/
├── app/                      # Flask 应用（视图层 / 实时服务层 / 持久层）
│   ├── views.py
│   ├── realtime.py
│   ├── persistent.py
│   └── templates/            # login / chat / history 页面
├── sql/schema.sql            # MySQL 建库建表脚本
├── docs/                     # ARCHITECTURE / DEFENSE / SCREENSHOTS
├── scripts/
│   ├── start_redis.bat       # 一键启动 Redis
│   ├── check_env.bat         # 一键环境自检（5/5）
│   ├── check_env.py
│   ├── rebuild.py            # Redis 清空后的重建与对账
│   └── stress_test.py        # 并发与性能测试（N1–N3、F7）
├── config.py                 # 从 .env 读取连接参数 + Redis key 定义
├── run.py                    # 应用入口（127.0.0.1:5000）
├── requirements.txt
├── .env.example              # 连接参数占位模板（不含真实口令）
└── .gitignore
```

## 五、Redis 六类 key（指导书 5.2 要求，统一前缀 `p1:chat:`）

| key 语义 | 类型 | 过期策略 | 能否重建 |
|---|---|---|---|
| 昵称占用集合 | Set | 不过期 | 能，从账号表全量重建 |
| 会话令牌 | String | 1800 秒 | 不能，需重新登录 |
| 热消息窗口 | List | 靠裁剪控长(200) | 能，从消息表最近 200 条重建 |
| 在线集合 | Set | 靠定时清理 | 不能，易失状态 |
| 活跃时间映射 | Hash | 靠定时清理 | 不能，易失状态 |
| 刷屏限制标记 | String | 120 秒 | 不需要 |

Redis 配置已开启 RDB + AOF 双持久化，`maxmemory 256mb`、`allkeys-lru` 淘汰策略，契合指导书对内存上限与淘汰策略的要求。

## 六、从零部署（拿到源码压缩包 / 换一台机器时）

压缩包不含 `.venv`、`.env` 与任何真实口令，按以下步骤即可运行：

1. **建虚拟环境、装依赖**
   ```
   python -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
2. **建库建表**：用有权限的 MySQL 账号执行 `sql\schema.sql`（创建 `chatroom_project1` 库与三张表）。脚本不含建账号语句，需另建专用账号并授权：
   ```sql
   CREATE USER 'chatapp'@'127.0.0.1' IDENTIFIED BY '<自行设定口令>';
   GRANT ALL ON chatroom_project1.* TO 'chatapp'@'127.0.0.1';
   ```
3. **配置连接参数**：`copy .env.example .env`，按上一步设定的账号口令填写 `MYSQL_PASSWORD` 等键。
4. **启动 Redis 5.x**（端口 6379）：本机可双击 `scripts\start_redis.bat`，换机器用任意 Redis 5.x 服务即可。
5. **环境自检**：`.venv\Scripts\python.exe scripts\check_env.py` → 应输出 `5/5 通过`。
6. **启动应用**：`.venv\Scripts\python.exe run.py` → 浏览器打开 `http://127.0.0.1:5000`。
7. **Redis 数据被清空后**：`.venv\Scripts\python.exe scripts\rebuild.py` 从 MySQL 重建昵称集合与热窗口，并输出对账差异（应为 0）。
8. **可选压测**：`.venv\Scripts\python.exe scripts\stress_test.py` 复现 N1–N3 与 F7 实测项。
