"""
================================================================
Python 锁（Lock）深入教程 —— 从零理解线程同步
================================================================

🎯 什么是锁？

锁是线程同步的核心机制，用于控制多个线程对共享资源的访问。
类比理解：锁就像厕所的门锁——一个人进去了，其他人只能在外面等。

================================================================

🧠 为什么需要锁？

    线程A：读 counter = 0
    线程B：读 counter = 0        ← 同时读到旧值！
    线程A：counter = 0 + 1 = 1，写回
    线程B：counter = 0 + 1 = 1，写回   ← 期望是 2，实际是 1！

这就是"竞争条件"（Race Condition）—— 多个线程同时操作共享数据，导致结果不可预测。

================================================================

📋 Python 锁的类型一览

    ┌──────────────┬─────────────────────────────────────────────┐
    │ 锁类型        │ 用途                                        │
    ├──────────────┼─────────────────────────────────────────────┤
    │ Lock         │ 最基础的互斥锁（一次只能一个线程进入）        │
    │ RLock        │ 可重入锁（同一线程可以多次获取）              │
    │ Semaphore    │ 信号量（允许多个线程同时进入）                │
    │ Event        │ 事件（一个线程通知其他线程）                  │
    │ Condition    │ 条件变量（复杂的等待/通知机制）               │
    │ Barrier      │ 栅栏（所有线程到齐后一起出发）                │
    └──────────────┴─────────────────────────────────────────────┘

================================================================
"""

import time
import threading


# ============================================================
# 第一部分：Lock（互斥锁）—— 最基础的锁
# ============================================================

def demo_basic_lock():
    """
    Lock 是最基本的锁，也叫"互斥锁"（Mutex）。

    核心规则：
    1. 同一时刻只有一个线程能获取锁
    2. 其他线程必须等待，直到锁被释放
    3. 获取锁的线程必须负责释放锁

    类比理解：
    - Lock = 厕所的门锁
    - acquire() = 锁门（进入）
    - release() = 开门（离开）
    - with lock = 自动锁门+开门（推荐用法）
    """
    print("=" * 60)
    print("  演示1：Lock 互斥锁")
    print("=" * 60)

    # ──────────────────────────────────────────────
    # 场景：银行账户（多个线程同时取钱）
    # ──────────────────────────────────────────────
    account = {"balance": 1000}  # 用字典存共享数据

    def withdraw_unsafe(amount: str, n: int):
        """不安全的取款（没有锁）"""
        for _ in range(n):
            # 读取余额
            balance = account["balance"]
            # 模拟处理延迟（让其他线程有机会介入）
            time.sleep(0.0001)
            # 扣减余额
            account["balance"] = balance - amount

    def withdraw_safe(amount: str, n: int, lock: threading.Lock):
        """安全的取款（使用锁）"""
        for _ in range(n):
            with lock:  # ← 获取锁，其他线程在这里等待
                balance = account["balance"]
                time.sleep(0.0001)
                account["balance"] = balance - amount
            # ← 离开 with 块，自动释放锁

    # ──────────────────────────────────────────────
    # 不加锁：结果可能不对
    # ──────────────────────────────────────────────
    print("\n📌 不加锁的取款（10个线程各取10元 × 100次）：")
    account["balance"] = 1000
    threads = []
    for _ in range(10):
        t = threading.Thread(target=withdraw_unsafe, args=(10, 100))
        threads.append(t)
        t.start()
    for t in threads:
        t.join()

    expected = 1000 - 10 * 100 * 10  # 期望：1000 - 10000 = -9000
    print(f"  期望余额: {expected}")
    print(f"  实际余额: {account['balance']}")
    print(f"  ⚠️ 结果可能不等于 {expected}！")

    # ──────────────────────────────────────────────
    # 加锁：结果一定正确
    # ──────────────────────────────────────────────
    print("\n📌 加锁的取款（10个线程各取10元 × 100次）：")
    lock = threading.Lock()
    account["balance"] = 1000
    threads = []
    for _ in range(10):
        t = threading.Thread(target=withdraw_safe, args=(10, 100, lock))
        threads.append(t)
        t.start()
    for t in threads:
        t.join()

    print(f"  期望余额: {expected}")
    print(f"  实际余额: {account['balance']}")
    print(f"  ✅ 结果一定等于 {expected}！")

    # ──────────────────────────────────────────────
    # Lock 的两种写法
    # ──────────────────────────────────────────────
    print("\n📌 Lock 的两种写法：")
    lock = threading.Lock()

    print("  写法1（推荐）：with lock:")
    print("    with lock:")
    print("        # 临界区代码")
    print("    # 离开 with 自动释放锁，即使发生异常也不会死锁")
    print()
    print("  写法2（手动）：acquire/release")
    print("    lock.acquire()")
    print("    try:")
    print("        # 临界区代码")
    print("    finally:")
    print("        lock.release()  # 必须在 finally 中释放！")


# ============================================================
# 第二部分：RLock（可重入锁）—— 同一线程可以多次获取
# ============================================================

def demo_rlock():
    """
    RLock（Reentrant Lock）= 可重入锁

    普通 Lock 的问题：
    - 如果一个线程已经获取了锁，再次获取会死锁（自己等自己）

    RLock 的特点：
    - 同一线程可以多次 acquire()，不会死锁
    - 但必须 release 相同次数才能真正释放
    - 适用于递归调用或嵌套锁的场景

    类比理解：
    - Lock = 你锁了门，再想锁门会卡住（因为门已经锁了）
    - RLock = 你锁了门，再锁一次没关系（记录锁了几次），
             但要开相同次数的锁才能真正开门
    """
    print("\n" + "=" * 60)
    print("  演示2：RLock 可重入锁")
    print("=" * 60)

    # ──────────────────────────────────────────────
    # 场景：递归函数中需要加锁
    # ──────────────────────────────────────────────

    # 用普通 Lock 会死锁！
    # lock = threading.Lock()
    # def recursive(n):
    #     with lock:          # 第一次获取锁 ✅
    #         if n > 0:
    #             recursive(n-1)  # 递归调用，再次 with lock → 死锁！💀

    # 用 RLock 不会死锁
    rlock = threading.RLock()
    results = []

    def recursive_safe(n, depth=0):
        """带锁的递归（用 RLock）"""
        with rlock:  # 同一线程可以多次获取 RLock
            if n <= 0:
                results.append(f"  {'  ' * depth}📦 到达底层 n=0")
                return 0
            results.append(f"  {'  ' * depth}⬇️ 进入 n={n}")
            result = recursive_safe(n - 1, depth + 1) + n
            results.append(f"  {'  ' * depth}⬆️ 返回 n={n}，累计={result}")
            return result

    print("\n📌 RLock 递归示例：")
    result = recursive_safe(4)
    for line in results:
        print(line)
    print(f"  结果: {result}")  # 4+3+2+1 = 10

    # ──────────────────────────────────────────────
    # Lock vs RLock 对比
    # ──────────────────────────────────────────────
    print("\n📌 Lock vs RLock 对比：")
    print("  ┌─────────┬──────────────────────┬──────────────────────┐")
    print("  │         │ Lock                  │ RLock                │")
    print("  ├─────────┼──────────────────────┼──────────────────────┤")
    print("  │ 重复获取 │ 💀 死锁               │ ✅ 允许（计数+1）     │")
    print("  │ 释放要求 │ 释放1次               │ 释放相同次数          │")
    print("  │ 性能     │ 略快                  │ 略慢（有计数开销）     │")
    print("  │ 适用场景 │ 简单互斥              │ 递归/嵌套锁           │")
    print("  │ 推荐     │ ⭐ 大多数场景用这个    │ 只在需要时用          │")
    print("  └─────────┴──────────────────────┴──────────────────────┘")


# ============================================================
# 第三部分：Semaphore（信号量）—— 允许多个线程同时进入
# ============================================================

def demo_semaphore():
    """
    Semaphore（信号量）= 带计数的锁

    Lock 只允许 1 个线程进入（计数=1 的信号量）
    Semaphore 允许 N 个线程同时进入（计数=N 的信号量）

    经典类比：停车场
    - 停车场有 3 个车位（Semaphore(3)）
    - 来一辆车 → 计数 -1（如果满了就等）
    - 走一辆车 → 计数 +1（空出车位，通知等待的车）

    Agent 应用场景：
    - 限制同时调用 LLM API 的数量（避免超出速率限制）
    - 限制同时下载的文件数
    - 限制数据库连接池大小
    """
    print("\n" + "=" * 60)
    print("  演示3：Semaphore 信号量")
    print("=" * 60)

    # ──────────────────────────────────────────────
    # 场景：限制同时调用 API 的 Agent 数量
    # ──────────────────────────────────────────────
    print("\n📌 场景：API 速率限制（最多同时 2 个请求）")

    # 信号量计数 = 2，表示最多 2 个线程同时进入
    api_semaphore = threading.Semaphore(2)
    request_log = []
    log_lock = threading.Lock()

    def call_api_with_limit(agent_name: str):
        """带速率限制的 API 调用"""
        print(f"  🔵 [{agent_name}] 等待获取 API 配额...")

        with api_semaphore:  # 获取信号量（如果满了就等待）
            with log_lock:
                timestamp = time.strftime("%H:%M:%S")
                request_log.append(f"[{timestamp}] {agent_name} 获取配额")

            print(f"  🟢 [{agent_name}] 开始调用 API...")
            time.sleep(2)  # 模拟 API 调用
            print(f"  ✅ [{agent_name}] API 调用完成")

        # 离开 with 块，释放信号量（空出"车位"）
        with log_lock:
            timestamp = time.strftime("%H:%M:%S")
            request_log.append(f"[{timestamp}] {agent_name} 释放配额")

    # 启动 5 个 Agent，但最多同时 2 个调用 API
    print("\n  5 个 Agent 同时请求，但限制最多 2 个并发：")
    start = time.time()

    threads = []
    for i in range(5):
        agent_name = f"Agent-{i+1}"
        t = threading.Thread(target=call_api_with_limit, args=(agent_name,))
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    elapsed = time.time() - start
    print(f"\n  ⏱️ 总耗时: {elapsed:.1f}秒")
    print(f"  📊 如果不限制：约 2 秒（5个同时调用）")
    print(f"  📊 限制 2 个并发：约 {elapsed:.0f} 秒（分 3 批）")

    # ──────────────────────────────────────────────
    # BoundedSemaphore（有界信号量）
    # ──────────────────────────────────────────────
    print("\n📌 BoundedSemaphore vs Semaphore：")
    print("  - Semaphore: release 次数可以超过 acquire（计数会超过初始值）")
    print("  - BoundedSemaphore: release 不能超过初始值（更安全）")
    print("  - 推荐用 BoundedSemaphore，防止误操作导致计数异常")


# ============================================================
# 第四部分：Event（事件）—— 一个线程通知其他线程
# ============================================================

def demo_event():
    """
    Event（事件）= 线程间的信号通知

    一个线程发出信号（set），其他线程等待这个信号（wait）。

    类比理解：
    - Event = 赛跑的发令枪
    - wait() = 选手等待发令
    - set() = 发令枪响了！所有选手一起跑
    - clear() = 重置发令枪（选手需要再次等待）

    Agent 应用场景：
    - 等待配置加载完成后，所有 Agent 才开始工作
    - 等待某个条件满足后，触发后续流程
    - 优雅关闭：通知所有线程停止
    """
    print("\n" + "=" * 60)
    print("  演示4：Event 事件通知")
    print("=" * 60)

    # ──────────────────────────────────────────────
    # 场景：等待系统初始化完成后，所有 Agent 开始工作
    # ──────────────────────────────────────────────
    print("\n📌 场景：系统初始化 → Agent 启动")

    system_ready = threading.Event()  # 创建事件
    work_log = []
    log_lock = threading.Lock()

    def system_initializer():
        """系统初始化（模拟耗时操作）"""
        print("  🔧 [系统] 开始初始化...")
        time.sleep(2)  # 模拟初始化
        print("  ✅ [系统] 初始化完成！")

        system_ready.set()  # ← 发出信号：系统就绪！
        print("  📢 [系统] 已通知所有 Agent 可以开始工作")

    def agent_worker(agent_name: str):
        """Agent 工作线程"""
        print(f"  ⏳ [{agent_name}] 等待系统初始化...")
        system_ready.wait()  # ← 阻塞等待，直到收到信号
        # system_ready.wait(timeout=5)  # 也可以设置超时

        print(f"  🚀 [{agent_name}] 收到信号，开始工作！")
        time.sleep(1)  # 模拟工作
        print(f"  ✅ [{agent_name}] 工作完成")

        with log_lock:
            work_log.append(agent_name)

    # 启动
    start = time.time()

    # 先启动 Agent（它们会等待）
    agent_threads = []
    for i in range(3):
        t = threading.Thread(target=agent_worker, args=(f"Agent-{i+1}",))
        agent_threads.append(t)
        t.start()

    # 再启动初始化
    init_thread = threading.Thread(target=system_initializer)
    init_thread.start()

    # 等待完成
    init_thread.join()
    for t in agent_threads:
        t.join()

    elapsed = time.time() - start
    print(f"\n  ⏱️ 总耗时: {elapsed:.1f}秒")
    print(f"  📋 完成顺序: {', '.join(work_log)}")

    # ──────────────────────────────────────────────
    # Event 的四个方法
    # ──────────────────────────────────────────────
    print("\n📌 Event 的四个方法：")
    print("  event = threading.Event()")
    print("  event.set()      # 设置标志为 True，唤醒所有等待的线程")
    print("  event.clear()    # 重置标志为 False（线程再次 wait 会阻塞）")
    print("  event.wait()     # 阻塞直到标志为 True")
    print("  event.is_set()   # 检查标志是否为 True（不阻塞）")


# ============================================================
# 第五部分：Condition（条件变量）—— 复杂的等待/通知
# ============================================================

def demo_condition():
    """
    Condition（条件变量）= Event 的升级版

    Event 只能通知"所有"线程，Condition 可以：
    - notify() 唤醒一个等待的线程
    - notify_all() 唤醒所有等待的线程
    - 配合 while 循环检查条件（防止虚假唤醒）

    经典场景：生产者-消费者模式
    - 生产者：生产商品 → 通知消费者
    - 消费者：等待商品 → 消费商品 → 通知生产者

    类比理解：
    - Condition = 医院叫号系统
    - wait() = 患者等待叫号
    - notify() = 叫下一个患者
    - notify_all() = 通知所有患者
    """
    print("\n" + "=" * 60)
    print("  演示5：Condition 条件变量")
    print("=" * 60)

    # ──────────────────────────────────────────────
    # 场景：任务调度器（生产者-消费者）
    # ──────────────────────────────────────────────
    print("\n📌 场景：任务调度器")

    task_queue = []
    condition = threading.Condition()  # 创建条件变量（自带一个锁）
    max_tasks = 3  # 队列最多容纳 3 个任务

    def task_producer(producer_name: str, num_tasks: int):
        """生产者：生成任务"""
        for i in range(num_tasks):
            task_name = f"任务-{producer_name}-{i+1}"
            with condition:  # 获取条件变量的锁
                # 如果队列满了，等待消费者消费
                while len(task_queue) >= max_tasks:
                    print(f"  ⏸️  [{producer_name}] 队列满了，等待...")
                    condition.wait()  # 释放锁并等待

                task_queue.append(task_name)
                print(f"  📦 [{producer_name}] 生产: {task_name}（队列: {len(task_queue)}）")

                condition.notify()  # 通知一个等待的消费者
            time.sleep(0.3)

    def task_consumer(consumer_name: str, total: int):
        """消费者：处理任务"""
        consumed = 0
        while consumed < total:
            with condition:  # 获取条件变量的锁
                # 如果队列空了，等待生产者生产
                while len(task_queue) == 0:
                    print(f"  ⏸️  [{consumer_name}] 队列空了，等待...")
                    condition.wait()  # 释放锁并等待

                task = task_queue.pop(0)
                consumed += 1
                print(f"  🔧 [{consumer_name}] 消费: {task}（队列: {len(task_queue)}）")

                condition.notify()  # 通知一个等待的生产者
            time.sleep(0.5)

    # 启动
    print(f"  队列容量: {max_tasks}")
    print()

    producer = threading.Thread(target=task_producer, args=("P1", 5))
    consumer = threading.Thread(target=task_consumer, args=("C1", 5))

    producer.start()
    consumer.start()

    producer.join()
    consumer.join()

    print(f"\n  ✅ 所有任务处理完成")

    # ──────────────────────────────────────────────
    # Condition 的方法
    # ──────────────────────────────────────────────
    print("\n📌 Condition 的方法：")
    print("  condition = threading.Condition(lock=None)")
    print("  # lock=None 时自动创建一个 RLock")
    print()
    print("  condition.wait()        # 释放锁 + 等待通知 + 重新获取锁")
    print("  condition.wait_for(pred) # 等待直到条件函数返回 True")
    print("  condition.notify()      # 唤醒一个等待的线程")
    print("  condition.notify_all()  # 唤醒所有等待的线程")
    print()
    print("  ⚠️ 注意：wait/notify 必须在 with condition 块内调用！")


# ============================================================
# 第六部分：Barrier（栅栏）—— 所有线程到齐后一起出发
# ============================================================

def demo_barrier():
    """
    Barrier（栅栏）= 所有线程到齐后一起出发

    类比理解：
    - Barrier = 团队集合点
    - 所有人到齐后才一起出发
    - 如果有人没到，其他人全部等待

    Agent 应用场景：
    - 多个 Agent 都准备好后，同时开始执行
    - 并行计算的同步点（所有线程完成一轮后再开始下一轮）
    """
    print("\n" + "=" * 60)
    print("  演示6：Barrier 栅栏同步")
    print("=" * 60)

    # ──────────────────────────────────────────────
    # 场景：多 Agent 同时开始执行
    # ──────────────────────────────────────────────
    print("\n📌 场景：3 个 Agent 准备好后同时开始")

    num_agents = 3
    barrier = threading.Barrier(num_agents)  # 3 个线程到齐后一起出发
    log_lock = threading.Lock()

    def agent_with_barrier(agent_name: str):
        """带栅栏同步的 Agent"""
        # 阶段1：准备
        delay = {"Agent-A": 1.0, "Agent-B": 2.0, "Agent-C": 1.5}[agent_name]
        time.sleep(delay)  # 每个 Agent 准备时间不同
        print(f"  ✅ [{agent_name}] 准备完成（耗时 {delay}秒）")

        # 等待所有 Agent 准备好
        print(f"  ⏳ [{agent_name}] 等待其他 Agent...")
        barrier.wait()  # ← 阻塞，直到所有 3 个线程都到达这里

        # 阶段2：同时开始执行
        print(f"  🚀 [{agent_name}] 开始执行！")
        time.sleep(1)
        print(f"  ✅ [{agent_name}] 执行完成")

    start = time.time()
    threads = []
    for name in ["Agent-A", "Agent-B", "Agent-C"]:
        t = threading.Thread(target=agent_with_barrier, args=(name,))
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    elapsed = time.time() - start
    print(f"\n  ⏱️ 总耗时: {elapsed:.1f}秒")
    print(f"  📊 Agent-B 最慢（准备 2 秒），但所有 Agent 同时开始执行")

    # ──────────────────────────────────────────────
    # Barrier 方法
    # ──────────────────────────────────────────────
    print("\n📌 Barrier 的方法：")
    print("  barrier = threading.Barrier(parties)")
    print("  barrier.wait()        # 等待所有线程到齐")
    print("  barrier.reset()       # 重置栅栏（打破等待）")
    print("  barrier.abort()       # 中止栅栏（所有 wait 抛 BrokenBarrierError）")
    print("  barrier.n_waiting     # 当前等待的线程数")
    print("  barrier.parties       # 需要的线程总数")


# ============================================================
# 第七部分：实际应用 —— Agent 中的锁模式
# ============================================================

def demo_agent_lock_patterns():
    """
    在 Agent 项目中常见的锁使用模式
    """
    print("\n" + "=" * 60)
    print("  演示7：Agent 项目中的锁模式")
    print("=" * 60)

    # ──────────────────────────────────────────────
    # 模式1：共享记忆的读写锁
    # ──────────────────────────────────────────────
    print("\n📌 模式1：共享记忆的读写保护")

    shared_memory = {
        "conversation_history": [],
        "user_preferences": {}
    }
    memory_lock = threading.Lock()

    def agent_read_memory(agent_name: str):
        """读取共享记忆"""
        with memory_lock:
            history = shared_memory["conversation_history"].copy()
            prefs = shared_memory["user_preferences"].copy()
        print(f"  📖 [{agent_name}] 读取记忆: {len(history)} 条记录")
        return history, prefs

    def agent_write_memory(agent_name: str, message: str):
        """写入共享记忆"""
        with memory_lock:
            shared_memory["conversation_history"].append(f"[{agent_name}] {message}")
        print(f"  ✏️  [{agent_name}] 写入记忆: {message}")

    # 模拟多 Agent 同时读写
    threads = []

    # 写入线程
    for i in range(3):
        t = threading.Thread(target=agent_write_memory, args=(f"Agent-{i+1}", f"消息{i+1}"))
        threads.append(t)

    # 读取线程
    for i in range(2):
        t = threading.Thread(target=agent_read_memory, args=(f"Reader-{i+1}",))
        threads.append(t)

    for t in threads:
        t.start()
    for t in threads:
        t.join()

    print(f"  📊 最终记忆: {shared_memory['conversation_history']}")

    # ──────────────────────────────────────────────
    # 模式2：限速器（Semaphore）
    # ──────────────────────────────────────────────
    print("\n📌 模式2：API 限速器")

    class RateLimiter:
        """速率限制器：限制 N 个并发请求"""
        def __init__(self, max_concurrent: int):
            self.semaphore = threading.Semaphore(max_concurrent)
            self.request_count = 0
            self.count_lock = threading.Lock()

        def call(self, func, *args, **kwargs):
            with self.semaphore:
                with self.count_lock:
                    self.request_count += 1
                return func(*args, **kwargs)

    def fake_api_call(query: str) -> str:
        time.sleep(0.5)
        return f"回答: {query}"

    limiter = RateLimiter(max_concurrent=2)  # 最多 2 个并发

    print(f"  限制最多 2 个并发请求：")
    start = time.time()

    threads = []
    for i in range(5):
        t = threading.Thread(target=lambda q=f"问题{i+1}": print(f"  ✅ {limiter.call(fake_api_call, q)}"))
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    elapsed = time.time() - start
    print(f"  ⏱️ 总耗时: {elapsed:.1f}秒（5个请求，分 3 批）")
    print(f"  📊 总请求数: {limiter.request_count}")

    # ──────────────────────────────────────────────
    # 模式3：优雅关闭（Event）
    # ──────────────────────────────────────────────
    print("\n📌 模式3：优雅关闭")

    shutdown_event = threading.Event()

    def agent_worker_with_shutdown(agent_name: str):
        """可优雅关闭的 Agent"""
        while not shutdown_event.is_set():
            print(f"  🔄 [{agent_name}] 工作中...")
            # wait 返回 True 如果是被 set() 唤醒，False 如果超时
            stopped = shutdown_event.wait(timeout=1.5)  # 每 1.5 秒检查一次
            if stopped:
                break
        print(f"  🛑 [{agent_name}] 收到关闭信号，正在清理...")
        time.sleep(0.3)
        print(f"  ✅ [{agent_name}] 已关闭")

    # 启动 2 个 Agent
    workers = []
    for i in range(2):
        t = threading.Thread(target=agent_worker_with_shutdown, args=(f"Agent-{i+1}",))
        workers.append(t)
        t.start()

    time.sleep(3)  # 运行 3 秒
    print("\n  📢 [系统] 发送关闭信号...")
    shutdown_event.set()  # ← 通知所有 Agent 停止

    for t in workers:
        t.join()

    print("  ✅ [系统] 所有 Agent 已安全关闭")


# ============================================================
# 运行所有演示
# ============================================================

if __name__ == "__main__":
    print("🔒 Python 锁（Lock）深入教程\n")

    demo_basic_lock()           # 互斥锁
    demo_rlock()                # 可重入锁
    demo_semaphore()            # 信号量
    demo_event()                # 事件
    demo_condition()            # 条件变量
    demo_barrier()              # 栅栏
    demo_agent_lock_patterns()  # Agent 实战模式

    print("\n" + "=" * 60)
    print("  所有演示完成！")
    print("=" * 60)


"""
================================================================
📝 锁学习要点总结

1. Lock（互斥锁）—— 最常用
   - 同一时刻只有一个线程能进入
   - with lock:  推荐写法，自动释放
   - 适用：保护共享变量

2. RLock（可重入锁）—— 递归场景
   - 同一线程可以多次获取
   - 适用：递归函数、嵌套锁

3. Semaphore（信号量）—— 限流
   - 允许 N 个线程同时进入
   - 适用：API 限速、连接池、资源限制

4. Event（事件）—— 通知
   - set() 通知所有 wait() 的线程
   - 适用：系统初始化、优雅关闭

5. Condition（条件变量）—— 生产者消费者
   - wait() + notify() 精确控制
   - 适用：任务调度、消息队列

6. Barrier（栅栏）—— 同步点
   - 所有线程到齐后一起出发
   - 适用：并行计算同步、同时开始执行

7. Agent 项目中的锁模式：
   ┌─────────────────────┬──────────────┐
   │ 场景                 │ 推荐锁类型    │
   ├─────────────────────┼──────────────┤
   │ 保护共享变量          │ Lock         │
   │ 递归/嵌套锁           │ RLock        │
   │ API 限速             │ Semaphore    │
   │ 系统初始化/关闭       │ Event        │
   │ 任务调度             │ Condition    │
   │ 并行计算同步          │ Barrier      │
   └─────────────────────┴──────────────┘

8. 黄金法则：
   ✅ 优先用 with lock: 写法（自动释放，异常安全）
   ✅ 锁的粒度要小（临界区代码越少越好）
   ✅ 避免嵌套锁（容易死锁）
   ✅ 用超时防止死锁（condition.wait(timeout=5)）

================================================================
"""