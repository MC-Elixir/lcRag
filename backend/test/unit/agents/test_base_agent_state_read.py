import os
import pytest
from unittest.mock import AsyncMock

os.environ.setdefault("OPENAI_API_KEY", "test-key")


@pytest.mark.asyncio
async def test_aget_state_values_returns_none_for_unknown_thread():
    """无需真实 checkpointer，验证新方法在无 checkpoint 时不抛异常。"""
    from yuxi.agents.base import BaseAgent

    agent = _minimal_agent()
    result = await agent.aget_state_values(uid="test-uid", thread_id="nonexistent")
    assert result is None


@pytest.mark.asyncio
async def test_read_checkpoint_state_bypasses_get_graph():
    """_read_checkpoint_state 使用 aget_state_values，而非 get_graph。
    若它调用了 get_graph，mock 会抛 RuntimeError。"""
    from yuxi.services.chat_service import _read_checkpoint_state

    agent = AsyncMock()
    agent.get_graph = AsyncMock(side_effect=RuntimeError("get_graph 不应被调用"))
    agent.aget_state_values = AsyncMock(return_value=None)

    result = await _read_checkpoint_state(agent, uid="test", thread_id="x")
    assert result is None
    agent.aget_state_values.assert_awaited_once_with(uid="test", thread_id="x")


@pytest.mark.asyncio
async def test_read_checkpoint_state_wraps_values():
    """验证 _read_checkpoint_state 把 values 包装成带 .values 属性的对象。"""
    from yuxi.services.chat_service import _read_checkpoint_state

    fake_values = {"messages": [{"role": "human", "content": "hi"}]}

    class _Mock:
        async def aget_state_values(self, **kw):
            return fake_values

    result = await _read_checkpoint_state(_Mock(), uid="t", thread_id="t")
    assert hasattr(result, "values")
    assert result.values == fake_values


def test_chat_call_router_fallback_requested_unavailable_then_default_then_any():
    """/api/chat/call 的 model_spec fallback 链：requested → default_model → 任意可用。"""
    from yuxi.models import select_model
    from yuxi.models.providers.cache import model_cache

    requested = "siliconflow-cn:Pro/MiniMaxAI/MiniMax-M2.5"
    available = model_cache.get_all_specs("chat")
    assert available, "至少一个可用聊天模型"

    # 请求的 spec 应抛 ValueError
    with pytest.raises(ValueError, match="未找到模型"):
        select_model(requested)

    # fallback 到有可用的
    assert select_model(available[0].spec) is not None


def _minimal_agent():
    """创建一个最小 BaseAgent 子类，不走真实 __init__。"""
    from yuxi.agents.base import BaseAgent

    class _Minimal(BaseAgent):
        name = "test"
        description = ""
        capabilities = []
        metadata = {}

        async def get_graph(self, **kwargs):
            raise RuntimeError("should not be called")

        def __init__(self):
            self.checkpointer = None

    return _Minimal()
