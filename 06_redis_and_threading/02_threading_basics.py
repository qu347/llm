"""
================================================================
Python 线程（threading）基础教程 —— 从零开始理解多线程
================================================================

🎯 什么是线程？

线程是程序执行的最小单位。一个程序至少有一个线程（主线程）。
多线程就是让程序同时做多件事——就像一个人同时炒两个菜。

================================================================

🧠 为什么 Agent 项目需要多线程？

在 AI Agent 系统中，多线程有三大用途：

  ┌─────────────────┬──────────────────────────────────────────┐
  │ 用途             │ 说明                                      │
  ├─────────────────┼──────────────────────────────────────────┤
  │ 并行调用 LLM    │ 多个 Agent 同时调用 API，不用排队等待       │
  │ → Agent A 和 Agent B 同时思考，速度翻倍                     │
  ├─────────────────┼──────────────────────────────────────────┤
  │ 异步工具执行     │ 工具执行耗时操作时，主程序不被阻塞           │
  │ → 查天气的同时还能做计算                                    │
  ├─────────────────┼──────────────────────────────────────────┤
  │ 并发用户服务     │ 同时处理多个用户的请求                      │
  │ → 用户A和用户B同时对话，互不影响                             │
  └─────────────────┴──────────────────────────────────────────┘

================================================================

⚠️ 重要概念：GIL（全局解释器锁）

Python 有一个叫 GIL 的东西，它限制了同一时刻只有一个线程执行 Python 字节码。

  - 对于 CPU 密集型任务（计算）：多线程几乎没用，要用多进程（multiprocessing）
  - 对于 I/O 密集型任务（网络请求、文件读写）：多线程非常有效！

  Agent 调用 LLM API = I/O 密集型 → 多线程完美适用！

================================================================
"""

import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed


# ============================================================
# 第一部分：线程基础
# ============================================================

def demo_basic_thread():
    """
    最基础的线程使用
    
    类比理解：
    - 主线程 = 你在厨房炒菜
    - 子线程 = 你让另一个人同时切菜
    - 两个人同时干活 = 多线程
    """
    print("=" * 60)
    print("  演示1：基础线程")
    print("=" * 60)

    # ──────────────────────────────────────────────
    # 1. 定义一个任务函数
    # ──────────────────────────────────────────────
    def cook_dish(dish_name: str, cook_time: int):
        """模拟做菜（耗时任务）"""
        print(f"  🍳 开始做: {dish_name}")
        time.sleep(cook_time)  # 模拟耗时操作
        print(f"  ✅ 完成: {dish_name}（耗时 {cook_time}秒）")

    # ──────────────────────────────────────────────
    # 2. 不用线程：一个一个做（串行）
    # ──────────────────────────────────────────────
    print("\n📌 串行执行（一个一个做）：")
    start = time.time()

    cook_dish("番茄炒蛋", 2)
    cook_dish("红烧肉", 3)
    cook_dish("清蒸鱼", 2)

    elapsed = time.time() - start
    print(f"  ⏱️ 总耗时: {elapsed:.1f}秒")  # 约 7 秒

    # ──────────────────────────────────────────────
    # 3. 用线程：同时做（并行）
    # ──────────────────────────────────────────────
    print("\n📌 多线程执行（同时做）：")
    start = time.time()

    # 创建线程
    t1 = threading.Thread(target=cook_dish, args=("番茄炒蛋", 2))
    t2 = threading.Thread(target=cook_dish, args=("红烧肉", 3))
    t3 = threading.Thread(target=cook_dish, args=("清蒸鱼", 2))

    # 启动线程（注意：不是 run()，是 start()！）
    t1.start()
    t2.start()
    t3.start()

    # 等待所有线程完成（重要！不等的话主线程会先结束）
    t1.join()
    t2.join()
    t3.join()

    elapsed = time.time() - start
    print(f"  ⏱️ 总耗时: {elapsed:.1f}秒")  # 约 3 秒（最慢的那个）


# ============================================================
# 第二部分：线程安全 —— 为什么需要锁
# ============================================================

def demo_thread_safety():
    """
    线程安全问题演示
    
    当多个线程同时修改同一个变量时，会出现"竞争条件"（Race Condition）。
    就像两个人同时从同一个银行账户取钱——可能取出超过余额的钱。
    """
    print("\n" + "=" * 60)
    print("  演示2：线程安全与锁")
    print("=" * 60)

    # ──────────────────────────────────────────────
    # 1. 不加锁：会出现问题
    # ──────────────────────────────────────────────
    # 注意：用可变容器（列表）来存储共享变量
    # 因为线程函数里的 global 只能访问模块级变量，
    # 而 counter 是在函数内部定义的局部变量，所以要用列表绕过这个问题
    counter = [0]

    def increment_unsafe(n):
        """不安全的自增（有竞争条件）"""
        for _ in range(n):
            counter[0] += 1  # 这一行实际上不是原子操作！

    print("\n📌 不加锁的情况：")
    counter[0] = 0
    threads = []
    for _ in range(10):
        t = threading.Thread(target=increment_unsafe, args=(100000,))
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    print(f"  期望值: 1000000, 实际值: {counter[0]}")
    print(f"  ⚠️ 结果可能不等于 1000000！（竞争条件）")

    # ──────────────────────────────────────────────
    # 2. 加锁：保证安全
    # ──────────────────────────────────────────────
    lock = threading.Lock()  # 创建一把锁
    counter = [0]

    def increment_safe(n):
        """安全的自增（使用锁）"""
        for _ in range(n):
            with lock:  # 获取锁（其他线程在这里等待）
                counter[0] += 1
            # 离开 with 块时自动释放锁

    print("\n📌 加锁的情况：")
    counter[0] = 0
    threads = []
    for _ in range(10):
        t = threading.Thread(target=increment_safe, args=(100000,))
        threads.append(t)
        t.start()

    for t in threads:
        t.join()

    print(f"  期望值: 1000000, 实际值: {counter[0]}")
    print(f"  ✅ 结果一定等于 1000000！")


# ============================================================
# 第三部分：线程池 —— 更优雅的多线程
# ============================================================

def demo_thread_pool():
    """
    线程池（ThreadPoolExecutor）
    
    手动创建线程很麻烦，线程池帮你管理线程的创建和回收。
    
    类比理解：
    - 手动创建线程 = 每次做饭都临时找帮手
    - 线程池 = 有一个固定的帮手团队，随时可用
    """
    print("\n" + "=" * 60)
    print("  演示3：线程池（ThreadPoolExecutor）")
    print("=" * 60)

    # ──────────────────────────────────────────────
    # 模拟调用 LLM API
    # ──────────────────────────────────────────────
    def call_llm(agent_name: str, question: str) -> str:
        """模拟 LLM API 调用（耗时 1-2 秒）"""
        import random
        delay = random.uniform(1, 2)
        time.sleep(delay)
        return f"[{agent_name}] 回答 '{question}' 耗时 {delay:.1f}秒"

    questions = [
        ("Agent-A", "什么是机器学习？"),
        ("Agent-B", "什么是深度学习？"),
        ("Agent-C", "什么是强化学习？"),
        ("Agent-D", "什么是迁移学习？"),
    ]

    # ──────────────────────────────────────────────
    # 串行执行
    # ──────────────────────────────────────────────
    print("\n📌 串行执行（一个一个调用）：")
    start = time.time()

    for agent, q in questions:
        result = call_llm(agent, q)
        print(f"  {result}")

    elapsed = time.time() - start
    print(f"  ⏱️ 总耗时: {elapsed:.1f}秒")  # 约 4-8 秒

    # ──────────────────────────────────────────────
    # 线程池并行执行
    # ──────────────────────────────────────────────
    print("\n📌 线程池并行执行（同时调用）：")
    start = time.time()

    # max_workers=4 表示最多同时 4 个线程
    with ThreadPoolExecutor(max_workers=4) as executor:
        # 提交所有任务
        futures = {
            executor.submit(call_llm, agent, q): agent
            for agent, q in questions
        }

        # 按完成顺序获取结果
        for future in as_completed(futures):
            agent = futures[future]
            result = future.result()
            print(f"  {result}")

    elapsed = time.time() - start
    print(f"  ⏱️ 总耗时: {elapsed:.1f}秒")  # 约 1-2 秒（并行！）


# ============================================================
# 第四部分：模拟多 Agent 并行协作
# ============================================================

def demo_multi_agent_parallel():
    """
    多 Agent 并行协作
    
    这是最接近实际项目的例子：
    多个 Agent 同时调用 LLM，最后汇总结果。
    
    对比你的 05_multi_agent 项目：
    - 原来的 ResearchTeam 是串行的（一个一个调用）
    - 用多线程可以并行调用（同时调用）
    """
    print("\n" + "=" * 60)
    print("  演示4：多 Agent 并行协作")
    print("=" * 60)

    def agent_research(agent_name: str, role: str, topic: str) -> str:
        """模拟 Agent 研究任务"""
        print(f"  🔬 [{agent_name}] 开始研究...")
        time.sleep(1.5)  # 模拟 LLM API 调用
        report = f"[{agent_name}·{role}] 关于'{topic}'的研究报告"
        print(f"  ✅ [{agent_name}] 研究完成")
        return report

    topic = "大语言模型在教育领域的应用"

    # ──────────────────────────────────────────────
    # 串行版本（原来的写法）
    # ──────────────────────────────────────────────
    print("\n📌 串行版本：")
    start = time.time()

    agents = [
        ("技术研究员", "技术角度"),
        ("市场研究员", "市场角度"),
        ("社会研究员", "社会角度"),
    ]

    reports = []
    for name, role in agents:
        report = agent_research(name, role, topic)
        reports.append(report)

    elapsed = time.time() - start
    print(f"  ⏱️ 总耗时: {elapsed:.1f}秒")  # 约 4.5 秒

    # ──────────────────────────────────────────────
    # 并行版本（用线程池）
    # ──────────────────────────────────────────────
    print("\n📌 并行版本：")
    start = time.time()

    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {
            executor.submit(agent_research, name, role, topic): name
            for name, role in agents
        }

        reports = []
        for future in as_completed(futures):
            reports.append(future.result())

    elapsed = time.time() - start
    print(f"  ⏱️ 总耗时: {elapsed:.1f}秒")  # 约 1.5 秒（快了 3 倍！）

    # 汇总
    print(f"\n  📋 汇总 {len(reports)} 份报告完成")


# ============================================================
# 第五部分：线程间通信 —— 队列
# ============================================================

def demo_thread_queue():
    """
    线程间通信：使用 queue.Queue
    
    多个线程之间怎么传递数据？
    → 用队列（Queue）！它是线程安全的。
    
    类比理解：
    - 队列 = 传送带
    - 生产者线程 = 往传送带上放东西
    - 消费者线程 = 从传送带上取东西
    """
    import queue

    print("\n" + "=" * 60)
    print("  演示5：线程间通信（Queue）")
    print("=" * 60)

    task_queue = queue.Queue()  # 线程安全的队列
    result_queue = queue.Queue()

    def producer(n):
        """生产者：往队列里放任务"""
        for i in range(n):
            task = f"任务-{i+1}"
            task_queue.put(task)
            print(f"  📦 生产: {task}")
            time.sleep(0.3)
        task_queue.put(None)  # 放入结束信号

    def consumer(name):
        """消费者：从队列里取任务并处理"""
        while True:
            task = task_queue.get()  # 阻塞等待，直到有任务
            if task is None:
                task_queue.put(None)  # 通知其他消费者
                break
            print(f"  🔧 [{name}] 处理: {task}")
            time.sleep(0.5)  # 模拟处理时间
            result_queue.put(f"{task} 已完成")

    # 启动生产者和消费者
    producer_thread = threading.Thread(target=producer, args=(5,))
    consumer1 = threading.Thread(target=consumer, args=("工人A",))
    consumer2 = threading.Thread(target=consumer, args=("工人B",))

    producer_thread.start()
    consumer1.start()
    consumer2.start()

    producer_thread.join()
    consumer1.join()
    consumer2.join()

    # 收集结果
    print(f"\n  📊 处理结果：")
    while not result_queue.empty():
        print(f"    ✅ {result_queue.get()}")


# ============================================================
# 第六部分：实际应用 —— 带超时的并发 API 调用
# ============================================================

def demo_timeout_and_error_handling():
    """
    实际项目中的线程使用：超时和错误处理
    
    调用 LLM API 可能会超时或失败，
    我们需要优雅地处理这些情况。
    """
    print("\n" + "=" * 60)
    print("  演示6：超时和错误处理")
    print("=" * 60)

    import random
    from concurrent.futures import ThreadPoolExecutor, TimeoutError

    def unreliable_api(agent_name: str) -> str:
        """模拟不稳定的 API 调用"""
        delay = random.uniform(0.5, 3)
        if delay > 2.5:
            raise TimeoutError(f"[{agent_name}] API 超时！")
        time.sleep(delay)
        return f"[{agent_name}] 成功（{delay:.1f}秒）"

    agents = ["Agent-A", "Agent-B", "Agent-C", "Agent-D"]

    print("\n📌 并发调用（带错误处理）：")

    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = {executor.submit(unreliable_api, name): name for name in agents}

        results = {}
        for future in as_completed(futures):
            agent = futures[future]
            try:
                result = future.result(timeout=3)  # 3 秒超时
                results[agent] = result
                print(f"  ✅ {result}")
            except TimeoutError:
                print(f"  ⏰ [{agent}] 超时，跳过")
            except Exception as e:
                print(f"  ❌ [{agent}] 错误: {e}")

    print(f"\n  📊 成功: {len(results)}/{len(agents)} 个 Agent")


# ============================================================
# 运行所有演示
# ============================================================

if __name__ == "__main__":
    print("🧵 Python 线程教程 - 学习示例\n")

    demo_basic_thread()           # 基础线程
    demo_thread_safety()          # 线程安全与锁
    demo_thread_pool()            # 线程池
    demo_multi_agent_parallel()   # 多 Agent 并行
    demo_thread_queue()           # 线程间通信
    demo_timeout_and_error_handling()  # 超时和错误处理

    print("\n" + "=" * 60)
    print("  所有演示完成！")
    print("=" * 60)


"""
================================================================
📝 线程学习要点总结

1. 线程基础：
   - threading.Thread(target=函数, args=(参数,))  创建线程
   - .start()  启动线程
   - .join()   等待线程完成

2. 线程安全：
   - 多线程同时修改共享变量 → 竞争条件（Race Condition）
   - 用 threading.Lock() 加锁保护
   - with lock:  自动获取和释放锁

3. 线程池（推荐使用）：
   - ThreadPoolExecutor(max_workers=N)  创建线程池
   - executor.submit(函数, 参数)  提交任务
   - as_completed(futures)  按完成顺序获取结果
   - with 语句自动管理线程池生命周期

4. 线程间通信：
   - queue.Queue()  线程安全的队列
   - .put()  放入数据
   - .get()  取出数据（阻塞等待）

5. 在 Agent 项目中的应用：
   ┌─────────────────────────────────────────────────┐
   │ 场景                    │ 推荐方案               │
   ├─────────────────────────┼───────────────────────┤
   │ 多 Agent 并行调用 LLM   │ ThreadPoolExecutor    │
   │ Agent 之间传递任务       │ queue.Queue           │
   │ 并发处理用户请求         │ ThreadPoolExecutor    │
   │ 定时任务（如清理缓存）   │ threading.Timer       │
   │ 后台守护任务             │ daemon=True           │
   └─────────────────────────┴───────────────────────┘

6. 线程 vs 进程 vs 异步：
   - 线程（threading）：I/O 密集型（网络请求、文件读写）
   - 进程（multiprocessing）：CPU 密集型（大量计算）
   - 异步（asyncio）：超高并发（成千上万的连接）
   
   Agent 调用 API = I/O 密集型 → 用线程就够了！

================================================================
"""