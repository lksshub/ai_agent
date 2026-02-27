import requests
import json
from typing import Callable, Dict, Any, List


class SkillRegistry:
    """
    技能注册中心
    """

    def __init__(self):
        self.skills: Dict[str, Callable] = {}
        self.tool_specs: List[dict] = []

    def register(self, name: str, description: str, parameters: dict, func: Callable):
        self.skills[name] = func

        self.tool_specs.append({
            "type": "function",
            "function": {
                "name": name,
                "description": description,
                "parameters": parameters
            }
        })

    def execute(self, name: str, arguments: dict):
        if name not in self.skills:
            raise ValueError(f"未注册技能: {name}")
        return self.skills[name](**arguments)


class OpenRouterAgent:

    def __init__(self, api_key: str, temperature: float = 0.7):
        self.api_key = api_key
        self.temperature = temperature
        self.base_url = "https://openrouter.ai/api/v1"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        self.skill_registry = SkillRegistry()
        self.model = self._auto_select_free_model()
        self.system_prompt = self._default_system_prompt()

        print(f"✅ 使用模型: {self.model}")

    # -----------------------------
    # 自动选择免费模型
    # -----------------------------
    def _auto_select_free_model(self):
        response = requests.get(
            f"{self.base_url}/models",
            headers=self.headers
        )

        models = response.json()["data"]
        free_models = [m["id"] for m in models if ":free" in m["id"]]

        if not free_models:
            raise RuntimeError("没有可用免费模型")

        return free_models[0]

    # -----------------------------
    # 默认多 Skills Prompt
    # -----------------------------
    def _default_system_prompt(self):
        return """
你是一个工具驱动型AI助手。

规则：

1. 如果问题可以通过工具更准确地解决，必须调用工具。
2. 禁止编造数据。
3. 禁止在可以调用工具时直接回答。
4. 工具返回结果后，再组织自然语言回答。
5. 不向用户暴露内部调用细节。

如果问题不需要工具，可以直接回答。
"""

    # -----------------------------
    # 注册技能
    # -----------------------------
    def register_skill(self, name: str, description: str, parameters: dict, func: Callable):
        self.skill_registry.register(name, description, parameters, func)

    # -----------------------------
    # 主对话函数
    # -----------------------------
    def ask(self, question: str):

        print(f"system_prompt is {self.system_prompt}")

        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": question}
        ]

        payload = {
            "model": self.model,
            "messages": messages,
            "tools": self.skill_registry.tool_specs,
            "tool_choice": "auto",
            "temperature": self.temperature
        }

        response = requests.post(
            f"{self.base_url}/chat/completions",
            headers=self.headers,
            json=payload
        )
        # print(f"payload: {payload}")

        data = response.json()
        # print(f"data is {data}")
        message = data["choices"][0]["message"]

        # 如果模型调用工具
        if "tool_calls" in message:
            for tool_call in message["tool_calls"]:
                name = tool_call["function"]["name"]
                arguments = json.loads(tool_call["function"]["arguments"])

                result = self.skill_registry.execute(name, arguments)

                # 把工具结果加入消息
                messages.append(message)
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": str(result)
                })

            # 再次请求模型生成最终答案
            final_payload = {
                "model": self.model,
                "messages": messages,
                "temperature": self.temperature
            }

            final_response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=final_payload
            )

            return final_response.json()["choices"][0]["message"]["content"]

        # 如果没有调用工具
        return message["content"]


# ===============================
# 示例 Skills
# ===============================

def calculate(expression: str):
    return eval(expression)


def get_time():
    from datetime import datetime
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
