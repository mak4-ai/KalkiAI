# core/task_manager.py
"""
Simple async task manager for Kalki.
Allows scheduling background jobs, tracking progress/status, and cancelling.

Usage:
    from core.task_manager import TaskManager, background_task

    tm = TaskManager()

    # schedule a coroutine
    tid = tm.schedule(my_coro_func, "arg1", kw=val)

    # or wrap a blocking function as background_task
    tid = tm.schedule(background_task(my_blocking_fn), args...)

    # query status
    info = tm.get_task_info(tid)

    # cancel
    tm.cancel_task(tid)
"""

import asyncio
import time
import traceback
import uuid
from typing import Callable, Any, Dict

class TaskInfo:
    def __init__(self, tid: str, coro: asyncio.Task, desc: str):
        self.id = tid
        self.task = coro
        self.desc = desc
        self.created_at = time.time()
        self.started_at = None
        self.ended_at = None
        self.result = None
        self.error = None
        self.status = "pending"  # pending / running / done / cancelled / error

    def to_dict(self):
        return {
            "id": self.id,
            "desc": self.desc,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "ended_at": self.ended_at,
            "status": self.status,
            "result": str(self.result) if self.result is not None else None,
            "error": str(self.error) if self.error is not None else None
        }

class TaskManager:
    def __init__(self, loop: asyncio.AbstractEventLoop = None):
        self.loop = loop or asyncio.get_event_loop()
        self.tasks: Dict[str, TaskInfo] = {}

    def _make_tid(self):
        return uuid.uuid4().hex[:8]

    def schedule(self, func: Callable, *args, desc: str = None, **kwargs) -> str:
        """
        Schedule a coroutine function or coroutine object or a sync function wrapped with background_task.
        Returns a task id.
        """
        if asyncio.iscoroutinefunction(func):
            coro = func(*args, **kwargs)
        elif asyncio.iscoroutine(func):
            coro = func
        else:
            raise ValueError("schedule expects a coroutine function or coroutine object")

        tid = self._make_tid()
        task = self.loop.create_task(self._runner(tid, coro))
        info = TaskInfo(tid, task, desc or getattr(func, "__name__", "job"))
        self.tasks[tid] = info
        return tid

    async def _runner(self, tid: str, coro):
        info = self.tasks.get(tid)
        info.started_at = time.time()
        info.status = "running"
        try:
            res = await coro
            info.result = res
            info.status = "done"
        except asyncio.CancelledError:
            info.status = "cancelled"
            info.error = "cancelled"
        except Exception as e:
            info.status = "error"
            info.error = traceback.format_exc()
        finally:
            info.ended_at = time.time()

    def get_task_info(self, tid: str):
        info = self.tasks.get(tid)
        return info.to_dict() if info else None

    def list_tasks(self):
        return {tid: ti.to_dict() for tid, ti in self.tasks.items()}

    def cancel_task(self, tid: str):
        ti = self.tasks.get(tid)
        if not ti:
            return False, "task-not-found"
        if not ti.task.done():
            ti.task.cancel()
            return True, "cancelled"
        return False, "already-finished"

# Convenience helper to wrap blocking functions as coroutine using loop.run_in_executor
def background_task(sync_fn: Callable, *args, **kwargs):
    async def _wrap():
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, lambda: sync_fn(*args, **kwargs))
    return _wrap()
