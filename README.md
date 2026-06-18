---

仓库名： star-river-eventbus

描述： 极简异步纸团系统 | 纯内存事件总线 | 零外部依赖 | 订阅/发布/死信

README.md 核心内容：

```markdown
# 星河事件总线（Star River EventBus）

## 作者
林晞（卢云龙）| linxi-yun3

## 定位
极简异步纸团系统。纯内存运行，零外部依赖。订阅/发布/死信队列，支持异步并行处理。

## 核心文件
- `events/event_bus.py` — 星河核心
- `events/event_types.py` — 纸团定义（Pydantic 模型）
- `events/subscribers.py` — 订阅者注册

## 使用方式
```python
from events.event_bus import event_bus
from events.event_types import OrderCreatedEvent

event_bus.subscribe("OrderCreatedEvent", handle_order_created)
event_bus.start_consuming()

await event_bus.publish(OrderCreatedEvent(
    order_id=123,
    table_number="8号桌",
    items=[...]
))
```

特点

· 异步并行：多个处理函数同时执行，不排队
· 死信队列：失败超过3次自动归档
· 零依赖：纯 Python 标准库 + Pydantic
· 极简：核心代码不到150行

协议

MIT

```