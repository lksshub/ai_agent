# ===============================
# 示例 Skills
# ===============================

def calculate(expression: str):
    return eval(expression)


def get_time():
    from datetime import datetime
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
