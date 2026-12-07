# 项目一：用 Redis 开发一个聊天室网站

> 计算机学院 2026-2027-1《酒店卡口基于 NoSQL 数据库检索技术》综合实训
> 数据存储组合：**MySQL 8.0（权威持久层）+ Redis 5.0（实时缓存与状态层）**
> 架构：分层单体 + 旁路缓存（Cache-Aside）+ 热冷分层存储

## 一、环境清单（已配置完成）

| 组件 | 版本 | 状态 | 位置 / 说明 |
|---|---|---|---|
| Python | 3.13.14 | ✅ | `C:\Users\潇潇\.workbuddy\binaries\python\versions\3.13.12` |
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

```python
# MySQL
host=127.0.0.1  port=3306  user=chatapp  password=chatapp_pwd  database=chatroom_project1

# Redis
host=127.0.0.1  port=6379  db=0
```

- root 账号密码为 `123456`（本机已有）；项目统一使用权限受限的 `chatapp` 账号。
- 建表脚本：`sql\schema.sql`（账号表 / 消息表 / 审计表，含唯一约束与索引）。

## 四、目录结构

```
project1-chatroom/
├── app/                  # Flask 应用（视图层 / 服务层）
├── sql/schema.sql        # MySQL 建库建表脚本
├── docs/                 # 架构图、数据流向、表与 key 清单
├── scripts/
│   ├── start_redis.bat   # 一键启动 Redis
│   ├── check_env.bat     # 一键环境自检
│   └── check_env.py
├── tests/                # 并发与恢复测试脚本
├── config.py             # 连接参数与 Redis key 定义
├── requirements.txt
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
