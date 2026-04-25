"""
Guardian Agent — 用 OpenAI 官方 SDK 直接做 function calling，
不依賴 LangChain（避免版本相容問題）。

對外介面（保持與 app.py 相容）：
- GuardianAgent.invoke({"input": str, "chat_history": []}) -> {"output": str, "intermediate_steps": [...]}
- intermediate_steps 每個 item 是 (ToolAction, result_str)
- ToolAction 有 .tool 和 .tool_input 兩個屬性
"""
import json
import os
from typing import Any

from openai import OpenAI
from dotenv import load_dotenv

from .tools import TOOL_SCHEMAS, TOOL_DISPATCH
from .prompts import SYSTEM_PROMPT, SCENARIO_PARSER_PROMPT

load_dotenv()


class ToolAction:
    """模擬 LangChain 的 AgentAction，讓 app.py 端不用改。"""
    def __init__(self, tool: str, tool_input: dict):
        self.tool = tool
        self.tool_input = tool_input

    def __repr__(self):
        return f"ToolAction(tool={self.tool}, input={self.tool_input})"


class GuardianAgent:
    def __init__(self, model: str = None, api_key: str = None):
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o")
        api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError(
                "OPENAI_API_KEY not set. Please copy .env.example to .env and fill in your key."
            )
        self.client = OpenAI(api_key=api_key)

    def invoke(self, inputs: Any) -> dict:
        """主要進入點。inputs 可以是 dict (含 'input', 'chat_history') 或字串。"""
        if isinstance(inputs, str):
            user_input = inputs
            chat_history = []
        else:
            user_input = inputs.get("input", "")
            chat_history = inputs.get("chat_history", [])

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        # chat_history 預期是 list of {"role": ..., "content": ...}
        for h in chat_history:
            if isinstance(h, dict) and "role" in h and "content" in h:
                messages.append(h)
        messages.append({"role": "user", "content": user_input})

        intermediate_steps = []
        max_iterations = 6

        for _ in range(max_iterations):
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=TOOL_SCHEMAS,
                tool_choice="auto",
                temperature=0.4,
            )
            msg = response.choices[0].message

            # 把 assistant 訊息塞進 messages（保留 tool_calls 結構）
            assistant_msg = {"role": "assistant", "content": msg.content or ""}
            if msg.tool_calls:
                assistant_msg["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in msg.tool_calls
                ]
            messages.append(assistant_msg)

            # 沒有 tool call → 完成
            if not msg.tool_calls:
                return {
                    "output": msg.content or "",
                    "intermediate_steps": intermediate_steps,
                }

            # 執行所有 tool calls
            for tc in msg.tool_calls:
                tool_name = tc.function.name
                try:
                    tool_args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    tool_args = {}

                fn = TOOL_DISPATCH.get(tool_name)
                if fn is None:
                    tool_result = json.dumps({"error": f"unknown tool: {tool_name}"})
                else:
                    try:
                        tool_result = fn(**tool_args)
                    except Exception as e:
                        tool_result = json.dumps({"error": str(e)}, ensure_ascii=False)

                # 紀錄 step（給 app.py 顯示用）
                intermediate_steps.append((ToolAction(tool_name, tool_args), tool_result))

                # 把 tool 回應加進 messages
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": tool_result,
                })

        # 超過迭代上限
        return {
            "output": "(Agent reached max iterations without final answer.)",
            "intermediate_steps": intermediate_steps,
        }


def parse_scenario(scenario_text: str, model: str = None) -> dict:
    """把自由文字情境解析成結構化 profile JSON。"""
    if not scenario_text or not scenario_text.strip():
        return {}
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return {"raw_scenario": scenario_text, "error": "OPENAI_API_KEY not set"}

    client = OpenAI(api_key=api_key)
    model = model or os.getenv("OPENAI_MODEL", "gpt-4o")

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SCENARIO_PARSER_PROMPT},
                {"role": "user", "content": scenario_text},
            ],
            temperature=0.1,
            response_format={"type": "json_object"},
        )
        text = resp.choices[0].message.content or "{}"
        return json.loads(text)
    except Exception as e:
        return {"raw_scenario": scenario_text, "error": str(e)}


# 方便 app.py 直接用
def build_agent() -> GuardianAgent:
    return GuardianAgent()
