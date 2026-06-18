
# 星河事件总线 — 极简异步纸团系统
# 作者：林晞（卢云龙）
# 项目：linxi-yun3
# 特点：纯内存 · 异步并行 · 订阅/发布 · 死信队列 · 零外部依赖

# events/event_bus.py —— 异步版星河
import json
import uuid
import asyncio
import logging
import os
from datetime import datetime
from typing import Callable, Dict, List, Any

logger = logging.getLogger("event_bus")


class EventBus:
    """异步星河 — 纸团来了不排队，每个处理函数独立协程"""

    def __init__(self):
        self._handlers: Dict[str, List[Callable]] = {}
        self._dead_letter: List[dict] = []
        self._max_retries = 3
        self._running = False

    # ==================== 订阅 ====================
    def subscribe(self, event_type: str, handler: Callable):
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)
        logger.info(f"📋 订阅: {event_type} -> {handler.__name__}")

    # ==================== 发布（异步不排队） ====================
    async def publish(self, event: Any):
        event_type = type(event).__name__
        if not hasattr(event, "event_id") or not event.event_id:
            event.event_id = str(uuid.uuid4())

        event_record = {
            "event_id": event.event_id,
            "event_type": event_type,
            "data": event.model_dump(mode='json'),
            "timestamp": datetime.utcnow().isoformat(),
            "status": "pending"
        }

        handlers = self._handlers.get(event_type, [])
        if not handlers:
            logger.warning(f"⚠️ 无订阅者: {event_type} | {event.event_id}")
            return

        # 每个处理函数独立协程，不排队
        tasks = []
        for handler in handlers:
            task = asyncio.create_task(
                self._execute_handler(handler, event_record)
            )
            tasks.append(task)

        # 不等待，立刻返回
        # 如果需要等所有处理完再继续，用 await asyncio.gather(*tasks)

    async def _execute_handler(self, handler: Callable, event_record: dict):
        """独立协程执行单个处理函数"""
        try:
            if asyncio.iscoroutinefunction(handler):
                await handler(event_record["data"])
            else:
                handler(event_record["data"])
            event_record["status"] = "completed"
            logger.info(f"✅ 纸团已处理: {event_record['event_type']} | {event_record['event_id']}")
        except Exception as e:
            event_record["status"] = "failed"
            event_record["error"] = str(e)
            event_record["retries"] = event_record.get("retries", 0) + 1
            logger.error(f"❌ 纸团处理失败: {event_record['event_type']} | {event_record['event_id']} | {e}")
            if event_record["retries"] >= self._max_retries:
                self._dead_letter.append(event_record)
                self._write_dead_letter()
                logger.error(f"💀 纸团移入死信: {event_record['event_type']} | {event_record['event_id']}")

    # ==================== 死信持久化 ====================
    def _write_dead_letter(self):
        try:
            os.makedirs("logs", exist_ok=True)
            with open("logs/dead_letter.json", "w", encoding="utf-8") as f:
                json.dump(self._dead_letter, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"❌ 死信写入失败: {e}")

    # ==================== 健康检查 ====================
    def get_health_status(self) -> dict:
        return {
            "status": "ok",
            "dead_letter_count": len(self._dead_letter),
            "handlers": {k: len(v) for k, v in self._handlers.items()}
        }

    def get_dead_letters(self) -> list:
        return self._dead_letter

    # ==================== 生命周期 ====================
    def start_consuming(self):
        self._running = True
        logger.info("👂 星河开始监听...")

    def shutdown(self):
        self._running = False
        self._write_dead_letter()
        logger.info("👋 星河已关闭")


# 全局唯一星河实例
event_bus = EventBus()