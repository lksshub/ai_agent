
import os
import re

from src.llm_model import * 
from src.openrouter_agent import * 
from src.skills import * 


MAX_RETRY = 3   # 最大重试次数

def ask_with_retry(agent, query):
    """
    自动重试问答
    如果失败则重新问同一个问题
    """

    for attempt in range(MAX_RETRY):
        try:
            answer = agent.ask(query)
            return answer

        except Exception as e:
            print(f"第 {attempt+1} 次失败，重试中... 错误:", str(e))

    return "回答失败（已达到最大重试次数）"



def auto_register_anthropic_skills(agent, skills_path="./src/skills"):
    """
    自动注册 anthropic skills
    """

    if not os.path.exists(skills_path):
        print("⚠️ skills 目录不存在")
        return

    for root, dirs, files in os.walk(skills_path):

        if "SKILL.md" not in files:
            continue

        skill_dir = root
        skill_name = os.path.basename(root)

        skill_file = os.path.join(root, "SKILL.md")

        with open(skill_file, encoding="utf-8") as f:
            content = f.read()

        # -----------------------------
        # 提取 Description（简单正则）
        # -----------------------------
        desc_match = re.search(
            r"Description:\s*(.*)",
            content
        )

        description = desc_match.group(1) if desc_match else skill_name

        # 默认参数 schema（简化版）
        parameters = {
            "type": "object",
            "properties": {},
        }

        # -----------------------------
        # 绑定执行函数（动态加载 python skill）
        # -----------------------------

        def skill_executor(**kwargs):

            py_file = os.path.join(skill_dir, skill_name + ".py")

            if os.path.exists(py_file):

                import importlib.util

                spec = importlib.util.spec_from_file_location(
                    skill_name,
                    py_file
                )

                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)

                if hasattr(module, "run"):
                    return module.run(**kwargs)

            return f"{skill_name} skill executed"

        # 注册 skill
        agent.register_skill(
            name=skill_name,
            description=description,
            parameters=parameters,
            func=skill_executor
        )

        print(f"✅ 注册 Skill: {skill_name}")

if __name__ == "__main__":

    api_key = os.getenv("OPENROUTER_API_KEY")


    # llm = OpenRouterLLM(
    #     api_key=api_key
    # )

    # llm.load_prompt("你是一个资深Python架构师")

    # answer = llm.ask("如何设计一个高性能推理系统？")

    # print(answer)


    agent = OpenRouterAgent(api_key)

    # 注册数学计算技能
    agent.register_skill(
        name="calculate",
        description="执行数学计算",
        parameters={
            "type": "object",
            "properties": {
                "expression": {"type": "string"}
            },
            "required": ["expression"]
        },
        func=calculate
    )

    # 注册获取时间技能
    agent.register_skill(
        name="get_time",
        description="获取当前时间",
        parameters={
            "type": "object",
            "properties": {}
        },
        func=lambda: get_time()
    )

    auto_register_anthropic_skills(agent)



    while True:
        try:
            query = input("\nUser > ")

            if query.lower() in ["exit", "quit", "q"]:
                print("服务退出")
                break

            answer = ask_with_retry(agent, query)

            print("AI >", answer)

        except KeyboardInterrupt:
            print("\n检测到终止信号，退出")
            break

    # # try:
    # print(agent.ask("2+3*5 等于多少？"))
    # print(agent.ask("现在几点？"))

