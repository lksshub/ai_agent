import requests
from typing import List, Optional


class OpenRouterLLM:
    def __init__(self,
                 api_key: str,
                 auto_select_free: bool = True,
                 model: Optional[str] = None,
                 temperature: float = 0.7):

        self.api_key = api_key
        self.base_url = "https://openrouter.ai/api/v1"
        self.temperature = temperature
        self.system_prompt = "You are a helpful assistant."

        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        self.model_info = None  # 存储模型信息

        if auto_select_free:
            self.model = self._select_free_model()
        else:
            if not model:
                raise ValueError("必须提供 model 或开启 auto_select_free")
            self.model = model
            self.model_info = self._get_model_info(model)

        # 打印模型信息
        self._print_model_info()

    # -----------------------------
    # 获取全部模型
    # -----------------------------
    def _get_models(self) -> List[dict]:
        url = f"{self.base_url}/models"
        response = requests.get(url, headers=self.headers)

        if response.status_code != 200:
            raise RuntimeError(f"获取模型失败: {response.text}")

        return response.json()["data"]

    # -----------------------------
    # 获取单个模型信息
    # -----------------------------
    def _get_model_info(self, model_id: str) -> dict:
        models = self._get_models()
        for m in models:
            if m["id"] == model_id:
                return m
        raise RuntimeError(f"未找到模型: {model_id}")

    # -----------------------------
    # 选择免费模型
    # -----------------------------
    def _select_free_model(self) -> str:
        models = self._get_models()

        free_models = [
            m for m in models if ":free" in m["id"]
        ]

        if not free_models:
            raise RuntimeError("没有找到免费模型")

        selected_model = free_models[0]
        self.model_info = selected_model

        return selected_model["id"]

    # -----------------------------
    # 打印模型信息
    # -----------------------------
    def _print_model_info(self):
        if not self.model_info:
            self.model_info = self._get_model_info(self.model)

        info = self.model_info

        print("\n==============================")
        print("   OpenRouter 模型加载成功")
        print("==============================")
        print(f"模型 ID       : {info.get('id')}")
        print(f"模型名称     : {info.get('name')}")
        print(f"上下文长度   : {info.get('context_length')}")
        print(f"是否免费     : {'是' if ':free' in info.get('id','') else '否'}")

        pricing = info.get("pricing", {})
        if pricing:
            print("定价信息:")
            for k, v in pricing.items():
                print(f"  {k}: {v}")

        if info.get("description"):
            print(f"描述         : {info.get('description')}")

        print("==============================\n")

    # -----------------------------
    # 加载提示词
    # -----------------------------
    def load_prompt(self, prompt: str):
        self.system_prompt = prompt

    # -----------------------------
    # 提问
    # -----------------------------
    def ask(self, question: str) -> str:
        url = f"{self.base_url}/chat/completions"

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": question}
            ],
            "temperature": self.temperature
        }

        response = requests.post(url, headers=self.headers, json=payload)

        if response.status_code != 200:
            raise RuntimeError(f"请求失败: {response.text}")

        data = response.json()
        return data["choices"][0]["message"]["content"]

    # -----------------------------
    # 切换模型
    # -----------------------------
    def switch_model(self, model: str):
        self.model = model
        self.model_info = self._get_model_info(model)
        self._print_model_info()