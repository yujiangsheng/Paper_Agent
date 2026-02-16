"""
Ollama LLM 客户端封装
=====================

封装与 Ollama REST API 的所有交互，提供:
  - ``chat()``:         多轮对话（支持 JSON 模式）
  - ``generate()``:     单轮文本生成
  - ``generate_json()``: 单轮生成并自动解析为 Python 对象
  - ``is_available()``:  检测 Ollama 服务是否可达
  - ``list_models()``:   获取可用模型列表

内置重试机制（指数退避）和 Qwen3 ``<think>`` 标签清理。

依赖: ``httpx``
"""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Any

import httpx

from .config import OllamaConfig

logger = logging.getLogger(__name__)

__all__ = ["LLMClient"]


class LLMClient:
    """与 Ollama 交互的 HTTP 客户端。

    使用 ``httpx.Client`` 保持长连接，减少 TCP 握手开销。
    支持上下文管理器协议（``with LLMClient() as llm: ...``）。
    """

    def __init__(self, config: OllamaConfig | None = None):
        self.cfg = config or OllamaConfig()
        self._client = httpx.Client(
            base_url=self.cfg.base_url,
            timeout=httpx.Timeout(self.cfg.timeout, connect=30.0),
        )

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        temperature: float | None = None,
        json_mode: bool = False,
    ) -> str:
        """发送聊天请求并返回助手回复文本。

        Args:
            messages: 消息列表，格式 ``[{"role": "user", "content": "..."}]``。
            temperature: 覆盖配置中的温度（可选）。
            json_mode: 是否要求 Ollama 以 JSON 格式返回。

        Returns:
            助手回复的文本内容（已清除 ``<think>`` 标签）。

        Raises:
            RuntimeError: 所有重试均失败时抛出。
        """
        payload: dict[str, Any] = {
            "model": self.cfg.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature if temperature is not None else self.cfg.temperature,
                "top_p": self.cfg.top_p,
                "num_ctx": self.cfg.num_ctx,
            },
        }
        if json_mode:
            payload["format"] = "json"

        for attempt in range(1, self.cfg.max_retries + 1):
            try:
                resp = self._client.post("/api/chat", json=payload)
                resp.raise_for_status()
                data = resp.json()
                content = data["message"]["content"]
                content = re.sub(
                    r"<think>.*?</think>", "", content, flags=re.DOTALL
                ).strip()
                return content
            except KeyError as exc:
                # 响应格式异常——不应重试
                raise RuntimeError(
                    f"Ollama 响应格式异常，缺少字段: {exc}"
                ) from exc
            except (httpx.HTTPStatusError, httpx.ReadTimeout) as exc:
                logger.warning("Ollama 请求失败 (第 %d 次): %s", attempt, exc)
                if attempt < self.cfg.max_retries:
                    time.sleep(2 ** attempt)
                else:
                    raise RuntimeError(
                        f"Ollama 请求在 {self.cfg.max_retries} 次重试后仍失败"
                    ) from exc
        # 不会到达此处，但别人删改上面的循环内容时提供安全网
        raise RuntimeError("Ollama 请求失败")  # pragma: no cover

    def generate(self, prompt: str, *, temperature: float | None = None) -> str:
        """单轮文本生成 — 便捷方法，内部调用 ``chat()``。"""
        return self.chat(
            [{"role": "user", "content": prompt}],
            temperature=temperature,
        )

    def generate_json(self, prompt: str, *, temperature: float | None = None) -> Any:
        """单轮生成并自动解析为 Python 对象（dict / list）。

        内部使用 JSON 模式调用 Ollama，并通过多层容错解析 LLM 输出。

        Raises:
            ValueError: 无法从 LLM 输出中解析出有效 JSON。
        """
        raw = self.chat(
            [{"role": "user", "content": prompt}],
            temperature=temperature,
            json_mode=True,
        )
        return self._parse_json(raw)

    @staticmethod
    def _parse_json(text: str) -> Any:
        """多层容错 JSON 解析。

        依次尝试:
          1. 直接解析整个文本
          2. 提取 Markdown 代码块中的 JSON
          3. 寻找最外层 ``{}`` 或 ``[]`` 并解析
        """
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
        m = re.search(r"```(?:json)?\s*\n?(.*?)```", text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group(1).strip())
            except json.JSONDecodeError:
                pass
        for start_char, end_char in [("{", "}"), ("[", "]")]:
            idx = text.find(start_char)
            if idx != -1:
                depth = 0
                for i in range(idx, len(text)):
                    if text[i] == start_char:
                        depth += 1
                    elif text[i] == end_char:
                        depth -= 1
                    if depth == 0:
                        try:
                            return json.loads(text[idx : i + 1])
                        except json.JSONDecodeError:
                            break
        raise ValueError(f"无法从 LLM 输出中解析 JSON:\n{text[:500]}")

    def is_available(self) -> bool:
        """检测 Ollama 服务是否可达。"""
        try:
            resp = self._client.get("/api/tags")
            return resp.status_code == 200
        except Exception:
            return False

    def list_models(self) -> list[str]:
        """获取 Ollama 中已安装的模型列表。"""
        try:
            resp = self._client.get("/api/tags")
            resp.raise_for_status()
            return [m["name"] for m in resp.json().get("models", [])]
        except Exception:
            return []

    def close(self) -> None:
        """关闭底层 HTTP 客户端连接。"""
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
