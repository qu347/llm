"""
================================================================
Redis 基础教程 —— 从零开始理解 Redis
================================================================

🎯 什么是 Redis？

Redis（Remote Dictionary Server）是一个开源的、基于内存的键值数据库。
你可以把它想象成一个超快的"字典"——数据存在内存里，读写速度极快。

================================================================

🧠 为什么 Agent 项目需要 Redis？

在 AI Agent 系统中，Redis 有三大用途：

  ┌─────────────────┬──────────────────────────────────────────┐
  │ 用途             │ 说明                                      │
  ├─────────────────┼──────────────────────────────────────────┤
  │ 会话记忆存储     │ 存储每个用户的对话历史（短期记忆）          │
  │ → 比如用户A和用户B的对话分别存在不同的 key 里               │
  ├─────────────────┼──────────────────────────────────────────┤
  │ 缓存             │ 缓存 LLM 的响应，避免重复调用（省钱）       │
  │ → 相同问题不重复调 API                                      │
  ├─────────────────┼──────────────────────────────────────────┤
  │ 消息队列         │ 多 Agent 之间传递任务和消息                 │
  │ → Agent A 把任务放进队列，Agent B 从队列取出来执行           │
  └─────────────────┴──────────────────────────────────────────┘

================================================================

📦 安装 Redis：

  1. 安装 Redis 服务端（Windows）：
     - 下载：https://github.com/tporadowski/redis/releases
     - 或用 Docker：docker run -d -p 6379:6379 redis

  2. 安装 Python 客户端：
     pip install redis

================================================================
"""

# ============================================================
# 第一部分：Redis 基础概念
# ============================================================
#
# Redis 的核心就是一个超大的"字典"（key-value 存储）
#
#   key（键）   →  就像字典的"词条"
#   value（值） →  就像字典的"释义"
#
# 但 Redis 的 value 不只是字符串，它支持 5 种数据类型：
#
#   ┌────────────┬─────────────────────────────────────────┐
#   │ 数据类型    │ 类比 Python                             │
#   ├────────────┼─────────────────────────────────────────┤
#   │ String     │ str = "hello"                           │
#   │ Hash       │ dict = {"name": "张三", "age": 25}      │
#   │ List       │ list = ["a", "b", "c"]  （有序，可重复） │
#   │ Set        │ set = {"a", "b", "c"}   （无序，不重复） │
#   │ Sorted Set │ 带分数的 set，按分数排序                  │
#   └────────────┴─────────────────────────────────────────┘


# ============================================================
# 第二部分：用 Python 操作 Redis（带详细注释）
# ============================================================

# 注意：以下代码需要先启动 Redis 服务
# 如果没有 Redis，可以看注释理解概念

try:
    import redis

    # ──────────────────────────────────────────────
    # 1. 连接 Redis
    # ──────────────────────────────────────────────
    # 就像连接数据库一样，先建立连接
    r = redis.Redis(
        host='localhost',    # Redis 服务器地址（本地就是 localhost）
        port=6379,           # Redis 默认端口是 6379
        db=0,                # 数据库编号（Redis 有 0-15 共 16 个数据库）
        decode_responses=True  # 自动把 bytes 解码成字符串（重要！）
    )

    # 测试连接
    r.ping()  # 返回 True 表示连接成功
    print("✅ Redis 连接成功！")

    # ──────────────────────────────────────────────
    # 2. String 类型 —— 最基本的操作
    # ──────────────────────────────────────────────
    #
    # String 就是简单的 key → value
    # 类比 Python：my_dict["key"] = "value"

    # 设置值
    r.set("user:1:name", "张三")          # 设置一个字符串
    r.set("user:1:age", "25")             # Redis 里一切都是字符串
    r.set("counter", 0)                   # 也可以存数字
    r.set("session:abc123", '{"messages": []}', ex=3600)  # ex=3600 表示 1 小时后自动删除

    # 获取值
    name = r.get("user:1:name")           # → "张三"
    age = r.get("user:1:age")             # → "25"（注意：是字符串，不是数字！）
    age_int = int(r.get("user:1:age"))    # → 25（手动转成数字）

    # 自增/自减（常用于计数器）
    r.incr("counter")                     # counter: 0 → 1
    r.incr("counter", 5)                  # counter: 1 → 6
    r.decr("counter")                     # counter: 6 → 5

    # 删除
    r.delete("user:1:age")                # 删除一个 key

    # 检查是否存在
    exists = r.exists("user:1:name")      # → True
    not_exists = r.exists("user:1:age")   # → False（刚删了）

    # 设置过期时间（TTL = Time To Live）
    r.expire("user:1:name", 60)           # 60 秒后自动删除
    ttl = r.ttl("user:1:name")            # 查看剩余秒数

    print("\n📝 String 操作演示：")
    print(f"  user:1:name = {r.get('user:1:name')}")
    print(f"  counter = {r.get('counter')}")
    print(f"  user:1:name 存在？ {r.exists('user:1:name')}")


    # ──────────────────────────────────────────────
    # 3. Hash 类型 —— 存储对象（最像 Python dict）
    # ──────────────────────────────────────────────
    #
    # Hash 就是一个 key 里面嵌套了多个 field → value
    # 类比 Python：users["user:1"] = {"name": "张三", "age": 25, "city": "北京"}
    #
    # 为什么用 Hash 而不是 String + JSON？
    # → Hash 可以只修改某个字段，不用读取/写入整个对象

    # 设置单个字段
    r.hset("user:1", "name", "张三")
    r.hset("user:1", "age", "25")
    r.hset("user:1", "city", "北京")

    # 一次设置多个字段
    r.hset("user:2", mapping={
        "name": "李四",
        "age": "30",
        "city": "上海"
    })

    # 获取单个字段
    name = r.hget("user:1", "name")       # → "张三"

    # 获取所有字段
    user1 = r.hgetall("user:1")           # → {"name": "张三", "age": "25", "city": "北京"}

    # 获取多个字段
    fields = r.hmget("user:1", ["name", "city"])  # → ["张三", "北京"]

    # 删除某个字段
    r.hdel("user:1", "city")

    # 检查字段是否存在
    has_name = r.hexists("user:1", "name")  # → True

    print("\n📝 Hash 操作演示：")
    print(f"  user:1 的所有字段: {r.hgetall('user:1')}")
    print(f"  user:2 的名字: {r.hget('user:2', 'name')}")


    # ──────────────────────────────────────────────
    # 4. List 类型 —— 有序列表（像队列/栈）
    # ──────────────────────────────────────────────
    #
    # List 就是一个有序的列表，可以从两端操作
    # 类比 Python：my_list = ["a", "b", "c"]
    #
    # 常用场景：
    #   - 消息队列（左边进，右边出 = FIFO 队列）
    #   - 最近的历史记录（只保留最近 N 条）

    # 从右边（尾部）推入
    r.rpush("messages", "消息1")
    r.rpush("messages", "消息2")
    r.rpush("messages", "消息3")
    # 现在 messages = ["消息1", "消息2", "消息3"]

    # 从左边（头部）推入
    r.lpush("messages", "消息0")
    # 现在 messages = ["消息0", "消息1", "消息2", "消息3"]

    # 获取所有元素
    all_msgs = r.lrange("messages", 0, -1)  # → ["消息0", "消息1", "消息2", "消息3"]
    # 参数说明：lrange(key, start, stop)
    # 0 = 第一个，-1 = 最后一个，所以 0 到 -1 就是全部

    # 获取指定位置
    first = r.lindex("messages", 0)       # → "消息0"
    last = r.lindex("messages", -1)       # → "消息3"

    # 获取列表长度
    length = r.llen("messages")           # → 4

    # 从左边弹出（取出并删除）—— 像队列一样消费
    item = r.lpop("messages")             # → "消息0"，列表变成 ["消息1", "消息2", "消息3"]

    # 从右边弹出
    item = r.rpop("messages")             # → "消息3"，列表变成 ["消息1", "消息2"]

    # 保留最近 N 条（裁剪列表）
    r.rpush("history", "a", "b", "c", "d", "e")
    r.ltrim("history", -3, -1)            # 只保留最后 3 个 → ["c", "d", "e"]

    print("\n📝 List 操作演示：")
    print(f"  messages: {r.lrange('messages', 0, -1)}")
    print(f"  history（最近3条）: {r.lrange('history', 0, -1)}")


    # ──────────────────────────────────────────────
    # 5. Set 类型 —— 无序集合（不重复）
    # ──────────────────────────────────────────────
    #
    # Set 就是一个不重复的集合
    # 类比 Python：my_set = {"a", "b", "c"}
    #
    # 常用场景：
    #   - 标签系统（给文章打标签）
    #   - 去重（已处理过的 ID）
    #   - 交集/并集/差集运算

    # 添加元素
    r.sadd("tags:article:1", "Python", "AI", "Agent")
    r.sadd("tags:article:2", "Python", "Redis", "数据库")

    # 获取所有元素
    tags1 = r.smembers("tags:article:1")  # → {"Python", "AI", "Agent"}

    # 检查是否是成员
    is_member = r.sismember("tags:article:1", "AI")  # → True

    # 集合运算
    common = r.sinter("tags:article:1", "tags:article:2")   # 交集 → {"Python"}
    all_tags = r.sunion("tags:article:1", "tags:article:2")  # 并集 → {"Python", "AI", "Agent", "Redis", "数据库"}
    diff = r.sdiff("tags:article:1", "tags:article:2")       # 差集 → {"AI", "Agent"}

    # 删除元素
    r.srem("tags:article:1", "AI")

    print("\n📝 Set 操作演示：")
    print(f"  文章1的标签: {r.smembers('tags:article:1')}")
    print(f"  两篇文章的共同标签: {r.sinter('tags:article:1', 'tags:article:2')}")


    # ──────────────────────────────────────────────
    # 6. Sorted Set 类型 —— 带分数的有序集合
    # ──────────────────────────────────────────────
    #
    # Sorted Set = Set + 每个元素有一个分数（score）
    # 元素按分数排序，分数可以相同
    #
    # 常用场景：
    #   - 排行榜
    #   - 带优先级的任务队列
    #   - 时间线（用时间戳做分数）

    # 添加元素（member, score）
    r.zadd("leaderboard", {"张三": 100, "李四": 85, "王五": 92, "赵六": 78})

    # 获取排名（从 0 开始，分数从低到高）
    rank = r.zrank("leaderboard", "张三")        # → 3（第4名，因为是升序）

    # 获取排名（分数从高到低 = 真正的排行榜）
    rank = r.zrevrank("leaderboard", "张三")     # → 0（第1名！）

    # 获取分数
    score = r.zscore("leaderboard", "张三")      # → 100.0

    # 获取前 N 名（分数从高到低）
    top3 = r.zrevrange("leaderboard", 0, 2, withscores=True)
    # → [("张三", 100.0), ("王五", 92.0), ("李四", 85.0)]

    # 增加分数
    r.zincrby("leaderboard", 10, "李四")         # 李四: 85 → 95

    # 获取所有元素（按分数升序）
    all_members = r.zrange("leaderboard", 0, -1, withscores=True)

    print("\n📝 Sorted Set 操作演示：")
    print(f"  排行榜 Top 3: {r.zrevrange('leaderboard', 0, 2, withscores=True)}")


    # ──────────────────────────────────────────────
    # 7. 清理演示数据
    # ──────────────────────────────────────────────
    r.flushdb()  # 清空当前数据库（谨慎使用！）
    print("\n🧹 已清理演示数据")

except ImportError:
    print("⚠️  redis 库未安装，请运行: pip install redis")
    print("   以下用纯 Python 模拟 Redis 的核心概念...\n")

    # ──────────────────────────────────────────────
    # 纯 Python 模拟 Redis 操作（帮助理解概念）
    # ──────────────────────────────────────────────

    class MockRedis:
        """用 Python dict 模拟 Redis 的核心行为"""

        def __init__(self):
            self._store = {}       # 模拟 String/Hash
            self._lists = {}       # 模拟 List
            self._sets = {}        # 模拟 Set
            self._sorted_sets = {} # 模拟 Sorted Set

        # String 操作
        def set(self, key, value):
            self._store[key] = str(value)

        def get(self, key):
            return self._store.get(key)

        def incr(self, key, amount=1):
            val = int(self._store.get(key, 0)) + amount
            self._store[key] = str(val)
            return val

        # List 操作
        def rpush(self, key, *values):
            if key not in self._lists:
                self._lists[key] = []
            self._lists[key].extend(values)

        def lrange(self, key, start, stop):
            lst = self._lists.get(key, [])
            if stop == -1:
                stop = len(lst) - 1
            return lst[start:stop + 1]

        def lpop(self, key):
            lst = self._lists.get(key, [])
            return lst.pop(0) if lst else None

        # Set 操作
        def sadd(self, key, *values):
            if key not in self._sets:
                self._sets[key] = set()
            self._sets[key].update(values)

        def smembers(self, key):
            return self._sets.get(key, set())

        # Sorted Set 操作
        def zadd(self, key, mapping):
            if key not in self._sorted_sets:
                self._sorted_sets[key] = {}
            self._sorted_sets[key].update(mapping)

        def zrevrange(self, key, start, stop, withscores=False):
            data = self._sorted_sets.get(key, {})
            sorted_items = sorted(data.items(), key=lambda x: x[1], reverse=True)
            if stop == -1:
                stop = len(sorted_items) - 1
            result = sorted_items[start:stop + 1]
            if withscores:
                return result
            return [item[0] for item in result]

    # 演示
    r = MockRedis()

    # String
    r.set("counter", 0)
    r.incr("counter")
    r.incr("counter", 5)
    print(f"📝 String: counter = {r.get('counter')}")  # → 6

    # List（消息队列）
    r.rpush("queue", "任务A", "任务B", "任务C")
    print(f"📝 List: queue = {r.lrange('queue', 0, -1)}")
    task = r.lpop("queue")
    print(f"📝 List: 取出任务 = {task}, 剩余 = {r.lrange('queue', 0, -1)}")

    # Set
    r.sadd("users:online", "张三", "李四", "王五")
    print(f"📝 Set: 在线用户 = {r.smembers('users:online')}")

    # Sorted Set（排行榜）
    r.zadd("scores", {"张三": 100, "李四": 85, "王五": 92})
    print(f"📝 Sorted Set: 排行榜 = {r.zrevrange('scores', 0, -1, withscores=True)}")


"""
================================================================
📝 Redis 学习要点总结

1. Redis 本质就是一个超快的"字典"（key-value 存储）
   - 数据存在内存里，读写速度是毫秒级
   - 适合做缓存、会话存储、消息队列

2. 五种数据类型各有用途：
   - String：简单值（计数器、缓存、配置）
   - Hash：对象存储（用户信息、Agent 配置）
   - List：有序列表（消息队列、历史记录）
   - Set：去重集合（标签、已处理ID）
   - Sorted Set：排序集合（排行榜、优先级队列）

3. 在 Agent 项目中的应用：
   - 会话记忆：用 Hash 或 List 存储每个用户的对话历史
   - 响应缓存：用 String 存储 LLM 响应 + TTL 过期
   - 任务队列：用 List 实现 FIFO 队列
   - 用户状态：用 Set 记录在线用户

4. 关键概念：
   - TTL（过期时间）：数据可以自动过期删除
   - 持久化：Redis 可以把内存数据写到磁盘（RDB/AOF）
   - 发布/订阅：Redis 支持消息广播（pub/sub）

================================================================
"""