
# 林晞标准（Linxi Standard）

版本：v1.0
作者：卢云龙（行业名:林晞）
简介：算命的说我命里缺木缺火，所以我又名林晞，由于英语不好又喜欢简单，因此项目命名习惯用行业名+真名一个云字的拼音组合，以linxi-yun1开始之后的数字递增。
适用范围：FastAPI + SQLModel 异步项目


## 一、核心原则

**谁创建会话，谁负责提交/回滚。服务层只 flush，不 commit。异常向上抛，路由层统一捕获。**

这就是整个架构的宪法。所有分层规则、代码风格，都从这一句话推出来。


## 二、分层架构

### 目录结构

```

linxi-yun1/
├── main.py              # FastAPI 入口
├── config.py            # 配置（Settings）
├── database.py          # 数据库引擎 + get_db 依赖
├── dependencies.py      # 所有服务层依赖注入工厂
├── models.py            # SQLModel 表定义
├── schemas.py           # Pydantic 请求/响应模型
├── security.py          # JWT 认证、密码加密
├── core/                # 日志工具
│   ├── logger.py
│   ├── middleware.py
│   └── sentry_config.py
├── repository/
│   ├── base_repository.py          # 通用仓储（可选）
│   ├── user_repository.py
│   ├── product_repository.py
│   └── order_repository.py
├── service/
│   ├── user_service.py
│   ├── product_service.py
│   └── order_service.py
├── routers/
│   ├── user_router.py
│   ├── product_router.py
│   ├── order_router.py
│   └── kitchen_router.py
├── events/              # 星河总线
│   ├── event_bus.py
│   ├── event_types.py
│   ├── health.py
│   ├── sse_manager.py
│   └── subscribers.py
├── docker-compose.yml   # 工具箱
├── .env
├── Dockerfile           # 建造图纸
├── nginx.conf           # 反向代理
└── requirements.txt     # 依赖

```

### 各层职责

| 层 | 能做什么 | 不能做什么 |
|----|---------|-----------|
| 路由层 | 解析请求参数、调用服务层、提交/回滚事务 | 写业务逻辑、直接调仓储、拼 SQL |
| 服务层 | 业务校验、组合仓储方法、加密/解密、权限判断、丢纸团 | 调用 `session.commit()`、写 SQL |
| 仓储层 | 封装单表查询、提供原子数据操作 | 判断业务规则、调用第三方服务 |
| 基础仓储 | 提供通用 CRUD 模板 | 包含任何业务条件（如 `is_active`） |
| 模型层 | 定义表结构、字段约束、关系 | 包含业务逻辑方法 |

### 依赖方向

```

路由层 → 服务层 → 仓储层 → 模型层
↓
数据库会话（Depends 注入）

```

**规则**：只能向下依赖，不能向上。如果出现循环导入，说明依赖方向反了。


## 三、数据库规范

### 会话管理

- 使用 `AsyncSession`，通过 `get_db` 依赖注入
- 每个请求一个会话，路由注入结束自动关闭
- 仓储实例不持有会话，每个方法接收 `session` 参数

### 事务管理

- 路由层负责 `commit()` 或 `rollback()`
- 服务层只调用 `flush()`（当需要立即拿到数据库生成的 ID 时）
- 异常向上抛，路由层 `except` 里调 `rollback()`

### 关系加载

- 所有模型关系默认设置 `lazy="selectin"`
- 异步环境下绝对不使用懒加载
- 查询时如果需要跨表数据，用 `selectinload` 预加载

### 多商户隔离

- 单库 + `merchant_id` 字段隔离
- 所有业务表加 `merchant_id`
- 查询时通过依赖注入自动过滤当前商户数据
- 不做多数据库切库


## 四、消息队列规范

### 纸团命名

| Stream 名 | 生产者 | 消费者 | 用途 |
|-----------|--------|--------|------|
| `inventory_events` | 订单服务 | 库存消费者 | 同步库存 |
| `payment_events` | 订单服务 | 统计消费者 | 结账后更新营收 |
| `kitchen_events` | 后厨大屏 | 前台消费者 | 上菜通知 |

### 消息格式

```python
{
    "event_type": "OrderCreated",    # 事件类型
    "order_id": 123,                 # 订单 ID
    "items": [                       # 完整明细
        {"product_id": 1, "quantity": 5},
        {"product_id": 2, "quantity": 3}
    ],
    "timestamp": "2026-06-12T..."   # 自动带时间
}
```

消费规则

· 使用消费者组模式（xreadgroup）
· 处理成功后立即 xack
· 如果处理失败，不 xack，消息会重新分配
· 消费者名不能写死，用主机名或随机 ID

五、认证与权限

JWT 认证链

```
oauth2_scheme（刷卡器）→ verify_token（验真机）→ get_current_user（门卫）→ require_admin（包间门卫）
```

Token 里存什么

· sub：用户 ID
· merchant_id：商户 ID（如果是老板/员工）
· exp：过期时间

密码规则

· 注册时 hash_password() 加密
· 登录时 verify_password() 验证
· 统一回复"用户名或密码错误"，不区分是用户不存在还是密码错

六、命名规范

类型 风格 示例
文件名 小写下划线 user_service.py
类名 大驼峰 UserService
函数名 小写下划线 get_by_username
变量名 小写下划线 merchant_id
路由前缀 复数名词 /users、/products、/orders
路由标签 中文 tags=["用户管理"]

七、部署规范

· Docker 容器化，Dockerfile + docker-compose.yml
· Nginx 反向代理，监听 80/443 端口，转发到 FastAPI 8000 端口
· 环境变量通过 .env 文件管理，不写死在代码里
· 修改代码后必须 docker compose down && docker compose up -d --build

八、测试规范

· 小项目：Swagger 手动测
· 大项目：pytest + httpx + pytest-asyncio
· 核心接口必须有测试：注册、登录、权限拦截、事务回滚
· 测试数据库用独立 SQLite，不碰开发库

九、林晞专用术语表

术语 含义
鼻涕泡 消息队列（Redis Stream / RabbitMQ）
纸团 消息队列里的一条消息
星河 自制的消息队列
小偷 星河画像定时器

十、我的代码都要按照上面的指令作为模板来完成。
