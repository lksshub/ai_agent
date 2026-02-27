import sqlite3


class MemoryEngine:
    """
    终极 Agent Memory（简化工业版）
    """

    def __init__(self, db_path="memory.db"):

        self.conn = sqlite3.connect(db_path, check_same_thread=False)

        self.short_memory = []
        self.max_short_memory = 30

        self._init_db()

    # -------------------------
    # 初始化数据库
    # -------------------------

    def _init_db(self):

        cursor = self.conn.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS memory(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT,
            content TEXT
        )
        """)

        self.conn.commit()

    # -------------------------
    # Short Memory
    # -------------------------

    def add_short(self, role, content):

        self.short_memory.append({
            "role": role,
            "content": content
        })

        if len(self.short_memory) > self.max_short_memory:
            self.short_memory = self.short_memory[-self.max_short_memory:]

    # -------------------------
    # Long Memory
    # -------------------------

    def save_long(self, role, content):

        cursor = self.conn.cursor()

        cursor.execute(
            "INSERT INTO memory(role,content) VALUES(?,?)",
            (role, content)
        )

        self.conn.commit()

    # -------------------------
    # Memory Retrieval
    # -------------------------

    def get_long_memory(self, limit=20):

        cursor = self.conn.cursor()

        rows = cursor.execute(
            "SELECT role,content FROM memory ORDER BY id DESC LIMIT ?",
            (limit,)
        ).fetchall()

        return [
            {"role": r[0], "content": r[1]}
            for r in rows[::-1]
        ]