# Java 线程（Threading）完整指南 —— 从基础到高级

> 📌 本文档全面梳理 Java 多线程编程的所有核心知识，适合面试复习和实际开发参考。

---

## 📋 目录

1. [线程基础概念](#1-线程基础概念)
2. [创建线程的 5 种方式](#2-创建线程的-5-种方式)
3. [线程的生命周期（6 种状态）](#3-线程的生命周期6-种状态)
4. [线程的核心 API](#4-线程的核心-api)
5. [线程安全问题与解决方案](#5-线程安全问题与解决方案)
6. [线程池（ThreadPoolExecutor）](#6-线程池threadpoolexecutor)
7. [Future 与异步编程](#7-future-与异步编程)
8. [CompletableFuture（异步编排）](#8-completablefuture异步编排)
9. [ForkJoinPool（分治并行）](#9-forkjoinpool分治并行)
10. [虚拟线程（Virtual Threads - JDK 21）](#10-虚拟线程virtual-threads---jdk-21)
11. [volatile 关键字](#11-volatile-关键字)
12. [ThreadLocal（线程局部变量）](#12-threadlocal线程局部变量)
13. [原子类（Atomic Classes）](#13-原子类atomic-classes)
14. [阻塞队列（BlockingQueue）](#14-阻塞队列blockingqueue)
15. [并发集合](#15-并发集合)
16. [线程间通信方式总结](#16-线程间通信方式总结)
17. [死锁的产生与解决](#17-死锁的产生与解决)
18. [最佳实践与面试高频题](#18-最佳实践与面试高频题)

---

## 1. 线程基础概念

### 1.1 进程 vs 线程

```
┌──────────────┬──────────────────────────┬──────────────────────────┐
│              │ 进程（Process）           │ 线程（Thread）            │
├──────────────┼──────────────────────────┼──────────────────────────┤
│ 定义          │ 资源分配的最小单位        │ CPU 调度的最小单位        │
│ 内存空间      │ 独立地址空间              │ 共享进程的地址空间        │
│ 创建开销      │ 大（需要分配资源）        │ 小（共享进程资源）        │
│ 通信方式      │ IPC（管道、Socket等）     │ 共享内存（天然共享）      │
│ 安全性        │ 互相隔离                  │ 需要注意线程安全          │
│ Java 中       │ Runtime.exec()           │ new Thread()             │
└──────────────┴──────────────────────────┴──────────────────────────┘
```

### 1.2 并发 vs 并行

```
并发（Concurrency）：一个 CPU 核心交替执行多个任务（逻辑上的"同时"）
  时间片: [任务A] [任务B] [任务A] [任务B] ...

并行（Parallelism）：多个 CPU 核心同时执行多个任务（物理上的"同时"）
  CPU核心1: [任务A] [任务A] [任务A]
  CPU核心2: [任务B] [任务B] [任务B]

Java 实现并发的核心工具：
- Thread / Runnable / Callable
- 线程池 ThreadPoolExecutor
- ForkJoinPool（分治并行）
- 虚拟线程（JDK 21）
```

---

## 2. 创建线程的 5 种方式

### 2.1 方式一：继承 Thread 类

```java
public class MyThread extends Thread {
    @Override
    public void run() {
        System.out.println("线程运行: " + Thread.currentThread().getName());
    }

    public static void main(String[] args) {
        MyThread t = new MyThread();
        t.setName("MyThread-1");
        t.start();  // ⚠️ 是 start()，不是 run()！
        // run() 只是普通方法调用，不会启动新线程
    }
}
```

### 2.2 方式二：实现 Runnable 接口（推荐）

```java
public class RunnableDemo {
    public static void main(String[] args) {
        Runnable task = () -> {
            System.out.println("Runnable 运行: " + Thread.currentThread().getName());
        };

        Thread t = new Thread(task, "Worker-1");
        t.start();
    }
}

// ✅ 推荐原因：
// 1. Java 单继承限制，Runnable 更灵活
// 2. 任务与线程分离，职责清晰
// 3. 任务可以被线程池复用
```

### 2.3 方式三：实现 Callable + Future（有返回值）

```java
import java.util.concurrent.*;

public class CallableDemo {
    public static void main(String[] args) throws Exception {
        Callable<Integer> task = () -> {
            System.out.println("Callable 计算中...");
            Thread.sleep(2000);
            return 42;  // ✅ 可以返回结果
        };

        // 需要通过线程池或 FutureTask 来执行
        ExecutorService executor = Executors.newSingleThreadExecutor();
        Future<Integer> future = executor.submit(task);

        System.out.println("主线程做其他事...");
        Integer result = future.get();  // 阻塞等待结果
        System.out.println("结果: " + result);  // 42
        executor.shutdown();
    }
}
```

### 2.4 方式四：FutureTask（包装 Callable）

```java
import java.util.concurrent.*;

public class FutureTaskDemo {
    public static void main(String[] args) throws Exception {
        FutureTask<String> futureTask = new FutureTask<>(() -> {
            Thread.sleep(1000);
            return "FutureTask 结果";
        });

        new Thread(futureTask, "FT-Thread").start();

        // 可以取消
        // futureTask.cancel(true);

        // 可以判断状态
        System.out.println("是否完成: " + futureTask.isDone());

        String result = futureTask.get();  // 阻塞
        System.out.println(result);
    }
}
```

### 2.5 方式五：线程池（最推荐，生产环境首选）

```java
import java.util.concurrent.*;

public class ThreadPoolDemo {
    public static void main(String[] args) {
        ExecutorService executor = Executors.newFixedThreadPool(3);

        for (int i = 0; i < 10; i++) {
            final int taskId = i;
            executor.submit(() -> {
                System.out.println("任务 " + taskId + " 由 "
                    + Thread.currentThread().getName() + " 执行");
            });
        }

        executor.shutdown();
    }
}

// ✅ 生产环境推荐线程池的原因：
// 1. 降低资源消耗（复用线程，减少创建/销毁开销）
// 2. 提高响应速度（任务到达时无需等待线程创建）
// 3. 提高可管理性（统一分配、调优、监控）
```

### 2.6 五种方式对比

```
┌──────────────┬────────┬────────┬────────┬──────────────┐
│ 方式          │ 返回值 │ 异常处理│ 复用性  │ 推荐程度      │
├──────────────┼────────┼────────┼────────┼──────────────┤
│ 继承 Thread   │ ❌     │ ❌     │ ❌     │ ⭐           │
│ 实现 Runnable │ ❌     │ ❌     │ ✅     │ ⭐⭐⭐       │
│ 实现 Callable │ ✅     │ ✅     │ ✅     │ ⭐⭐⭐⭐     │
│ FutureTask    │ ✅     │ ✅     │ ❌     │ ⭐⭐⭐       │
│ 线程池         │ ✅     │ ✅     │ ✅✅   │ ⭐⭐⭐⭐⭐   │
└──────────────┴────────┴────────┴────────┴──────────────┘
```

---

## 3. 线程的生命周期（6 种状态）

### 3.1 状态转换图

```
                    start()
  NEW ─────────────────────────→ RUNNABLE
   ↑                              │  ▲
   │                              │  │
   │                    获得锁/    │  │ 时间片用完/
   │                    I/O就绪/   │  │ yield()
   │                    notify()  │  │
   │                              │  │
   │                              ▼  │
   │                         ┌──────────┐
   │                         │ RUNNING  │
   │                         │（运行中） │
   │                         └──────────┘
   │                              │
   │           ┌──────────────────┼──────────────────┐
   │           │                  │                  │
   │           ▼                  ▼                  ▼
   │   ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
   │   │  BLOCKED     │  │   WAITING    │  │TIMED_WAITING │
   │   │ （锁阻塞）    │  │ （无限等待）  │  │ （超时等待）  │
   │   │              │  │              │  │              │
   │   │ 等待获取      │  │ wait()       │  │ sleep(ms)    │
   │   │ synchronized │  │ join()       │  │ wait(ms)     │
   │   │ 锁           │  │ park()       │  │ join(ms)     │
   │   │              │  │              │  │ parkNanos()  │
   │   └──────────────┘  └──────────────┘  └──────────────┘
   │           │                  │                  │
   │           └──────────────────┼──────────────────┘
   │                              │
   │                              ▼
   └──────────────────────  TERMINATED（终止）
```

### 3.2 六种状态详解

```java
public class ThreadStateDemo {
    public static void main(String[] args) throws Exception {
        Thread t = new Thread(() -> {
            // 3. RUNNABLE / RUNNING
            synchronized (ThreadStateDemo.class) {
                try {
                    // 4. TIMED_WAITING（超时等待）
                    Thread.sleep(1000);
                    // 5. WAITING（无限等待）
                    ThreadStateDemo.class.wait();
                } catch (InterruptedException e) {
                    // 被中断
                }
            }
        });

        // 1. NEW（新建）
        System.out.println("新建后: " + t.getState());  // NEW

        t.start();
        System.out.println("启动后: " + t.getState());  // RUNNABLE

        Thread.sleep(500);
        System.out.println("sleep中: " + t.getState()); // TIMED_WAITING

        // 6. TERMINATED（终止）
        t.join();
        System.out.println("结束后: " + t.getState());  // TERMINATED
    }
}
```

| 状态 | 触发条件 | 说明 |
|------|---------|------|
| **NEW** | `new Thread()` | 已创建，尚未启动 |
| **RUNNABLE** | `start()` | 可运行（包括就绪和运行中） |
| **BLOCKED** | 等待 synchronized 锁 | 被锁阻塞 |
| **WAITING** | `wait()`/`join()`/`park()` | 无限等待，需要被唤醒 |
| **TIMED_WAITING** | `sleep(ms)`/`wait(ms)`/`join(ms)` | 超时等待，到时间自动恢复 |
| **TERMINATED** | `run()` 执行完毕或异常退出 | 线程结束 |

---

## 4. 线程的核心 API

### 4.1 常用方法

```java
Thread t = new Thread(() -> { /* ... */ });

// === 生命周期 ===
t.start()                    // 启动线程（只能调用一次）
t.run()                      // 普通方法调用（不会启动新线程！）
t.isAlive()                  // 是否存活

// === 等待与唤醒 ===
t.join()                     // 等待 t 执行完毕
t.join(5000)                 // 最多等待 5 秒
Thread.sleep(1000)           // 当前线程休眠 1 秒
Thread.yield()               // 让出 CPU 时间片（礼让，但不保证）

// === 中断机制 ===
t.interrupt()                // 请求中断（设置中断标志位）
t.isInterrupted()            // 查询中断标志
Thread.interrupted()         // 查询并清除当前线程的中断标志（静态方法）

// === 属性设置 ===
t.setName("my-thread")       // 设置线程名
t.getName()                  // 获取线程名
t.setPriority(7)             // 设置优先级 (1-10)
t.setDaemon(true)            // 设为守护线程
t.isDaemon()                 // 是否为守护线程
```

### 4.2 中断机制详解

```java
public class InterruptDemo {
    public static void main(String[] args) throws InterruptedException {
        Thread worker = new Thread(() -> {
            // 方式1：通过 isInterrupted() 检查中断标志
            while (!Thread.currentThread().isInterrupted()) {
                System.out.println("工作中...");
                // do work
            }
            System.out.println("收到中断信号，退出循环");

            // 方式2：sleep/wait/join 会抛出 InterruptedException
            try {
                Thread.sleep(1000);
            } catch (InterruptedException e) {
                // ⚠️ 捕获后中断标志会被清除！
                System.out.println("sleep 时被中断");
                // 如果需要保持中断状态，手动重新设置：
                Thread.currentThread().interrupt();
            }
        });

        worker.start();
        Thread.sleep(3000);
        worker.interrupt();  // 发送中断请求
    }
}
```

```
⚠️ 中断不是强制停止：
- interrupt() 只是设置标志位，不会强制终止线程
- 线程可以选择忽略中断（不推荐）
- sleep/wait/join 会响应中断（抛出 InterruptedException）
- 推荐的优雅停止方式：通过中断标志 + 异常处理配合
```

### 4.3 守护线程

```java
Thread daemon = new Thread(() -> {
    while (true) {
        // 后台任务：日志、监控、GC...
    }
});
daemon.setDaemon(true);  // 设为守护线程
daemon.start();

// 当所有非守护线程结束时，JVM 自动退出
// 守护线程会被强制终止（不推荐在守护线程中做资源清理）
```

---

## 5. 线程安全问题与解决方案

### 5.1 线程安全的三大根源

```
1. 原子性（Atomicity）：操作被中断
   count++ 实际是 3 步：读取→加1→写回

2. 可见性（Visibility）：缓存不一致
   线程 A 修改了变量，线程 B 看不到（CPU 缓存）

3. 有序性（Ordering）：指令重排
   编译器/CPU 可能重排指令执行顺序
```

### 5.2 解决方案一览

```
┌──────────────┬──────────────────────────────────────┐
│ 问题          │ 解决方案                              │
├──────────────┼──────────────────────────────────────┤
│ 原子性        │ synchronized, Lock, AtomicInteger    │
│ 可见性        │ volatile, synchronized, final        │
│ 有序性        │ volatile, synchronized, happens-before│
└──────────────┴──────────────────────────────────────┘
```

---

## 6. 线程池（ThreadPoolExecutor）

### 6.1 为什么用线程池

```
❌ new Thread() 的问题：
- 每次创建/销毁线程开销大
- 无法控制并发数量（可能 OOM）
- 缺乏统一管理

✅ 线程池的好处：
- 线程复用，减少开销
- 控制最大并发数
- 统一管理、监控、调优
```

### 6.2 ThreadPoolExecutor 核心参数（7个）

```java
public ThreadPoolExecutor(
    int corePoolSize,       // 核心线程数（常驻线程）
    int maximumPoolSize,    // 最大线程数
    long keepAliveTime,     // 非核心线程空闲存活时间
    TimeUnit unit,          // 时间单位
    BlockingQueue<Runnable> workQueue,  // 任务队列
    ThreadFactory threadFactory,        // 线程工厂
    RejectedExecutionHandler handler    // 拒绝策略
)
```

### 6.3 任务提交流程

```
                    提交任务
                       │
                       ▼
              ┌─────────────────┐
              │ 核心线程有空闲？  │
              └────────┬────────┘
                  是/    \否
                  │        │
                  ▼        ▼
           直接执行   ┌─────────────────┐
                      │ 队列未满？       │
                      └────────┬────────┘
                          是/    \否
                          │        │
                          ▼        ▼
                    放入队列等待  ┌─────────────────┐
                                │ 最大线程未满？    │
                                └────────┬────────┘
                                    是/    \否
                                    │        │
                                    ▼        ▼
                              创建临时线程  执行拒绝策略
```

### 6.4 四种拒绝策略

```java
// 1. AbortPolicy（默认）：抛出 RejectedExecutionException
new ThreadPoolExecutor.AbortPolicy();

// 2. CallerRunsPolicy：由调用者线程执行任务
new ThreadPoolExecutor.CallerRunsPolicy();

// 3. DiscardPolicy：静默丢弃任务
new ThreadPoolExecutor.DiscardPolicy();

// 4. DiscardOldestPolicy：丢弃队列最老的任务，重新提交
new ThreadPoolExecutor.DiscardOldestPolicy();
```

### 6.5 四种预定义线程池（Executors 工具类）

```java
// ⚠️ 阿里规范禁止使用 Executors 创建线程池（可能导致 OOM）

// 1. FixedThreadPool：固定线程数（队列无界 → 可能 OOM）
ExecutorService fixed = Executors.newFixedThreadPool(4);

// 2. CachedThreadPool：无限线程（线程数无界 → 可能 OOM）
ExecutorService cached = Executors.newCachedThreadPool();

// 3. SingleThreadExecutor：单线程（队列无界 → 可能 OOM）
ExecutorService single = Executors.newSingleThreadExecutor();

// 4. ScheduledThreadPool：定时/周期执行
ScheduledExecutorService scheduled = Executors.newScheduledThreadPool(2);
```

### 6.6 生产环境推荐配置

```java
import java.util.concurrent.*;

// ✅ 手动创建线程池（阿里规范推荐）
ThreadPoolExecutor executor = new ThreadPoolExecutor(
    4,                                    // 核心线程数 = CPU 核心数
    8,                                    // 最大线程数 = 2 * CPU 核心数
    60L, TimeUnit.SECONDS,                // 非核心线程空闲 60s 后回收
    new LinkedBlockingQueue<>(100),       // 有界队列，容量 100
    new ThreadFactory() {                 // 自定义线程工厂
        private int count = 0;
        @Override
        public Thread newThread(Runnable r) {
            return new Thread(r, "biz-pool-" + (++count));
        }
    },
    new ThreadPoolExecutor.CallerRunsPolicy()  // 拒绝策略：调用者执行
);

// 提交任务
executor.execute(() -> System.out.println("执行任务"));

// 提交有返回值的任务
Future<String> future = executor.submit(() -> "结果");
String result = future.get();

// 优雅关闭
executor.shutdown();              // 不再接受新任务，等待已提交任务完成
// executor.shutdownNow();        // 立即停止所有任务（返回未执行的任务列表）
executor.awaitTermination(60, TimeUnit.SECONDS);  // 等待最多 60s
```

### 6.7 线程池参数调优

```
┌──────────────┬──────────────────────────────────────────┐
│ 任务类型      │ 参数建议                                  │
├──────────────┼──────────────────────────────────────────┤
│ CPU 密集型    │ 核心线程数 = CPU 核心数 + 1               │
│ (计算、加密)   │ 避免过多线程切换                          │
├──────────────┼──────────────────────────────────────────┤
│ IO 密集型     │ 核心线程数 = CPU 核心数 * 2               │
│ (网络、文件)   │ 或 CPU 核心数 / (1 - 阻塞系数)           │
├──────────────┼──────────────────────────────────────────┤
│ 混合型        │ 拆分为 CPU 密集 + IO 密集两个池            │
└──────────────┴──────────────────────────────────────────┘

获取 CPU 核心数：Runtime.getRuntime().availableProcessors()
```

---

## 7. Future 与异步编程

### 7.1 Future 接口

```java
ExecutorService executor = Executors.newFixedThreadPool(3);

Future<String> future = executor.submit(() -> {
    Thread.sleep(2000);
    return "Hello from Future";
});

// 检查状态
future.isDone();     // 是否完成
future.isCancelled(); // 是否取消

// 获取结果（阻塞）
String result = future.get();         // 无限等待
String result2 = future.get(5, TimeUnit.SECONDS);  // 超时等待

// 取消任务
future.cancel(true);  // true = 中断正在执行的任务
```

### 7.2 Future 的局限性

```
❌ Future 的问题：
1. get() 阻塞 → 不能链式调用
2. 没有回调机制 → 只能轮询或阻塞
3. 不能组合多个 Future → 手动管理
4. 没有异常处理的优雅方式

✅ 解决方案：CompletableFuture（Java 8+）
```

---

## 8. CompletableFuture（异步编排）

### 8.1 基本用法

```java
import java.util.concurrent.CompletableFuture;

// 1. 异步执行（无返回值）
CompletableFuture<Void> cf1 = CompletableFuture.runAsync(() -> {
    System.out.println("异步任务: " + Thread.currentThread().getName());
});

// 2. 异步执行（有返回值）
CompletableFuture<String> cf2 = CompletableFuture.supplyAsync(() -> {
    return "异步结果";
});

// 3. 获取结果
String result = cf2.get();            // 阻塞
String result2 = cf2.join();          // 阻塞（推荐，不抛受检异常）
```

### 8.2 链式调用

```java
CompletableFuture.supplyAsync(() -> {
    // 第1步：查询用户
    return "用户张三";
})
.thenApply(user -> {
    // 第2步：转换（同步）
    return user + " 的订单";
})
.thenApply(order -> {
    // 第3步：继续转换
    return order + " 已发货";
})
.thenAccept(result -> {
    // 第4步：消费结果（无返回值）
    System.out.println("最终: " + result);
});

// thenApply  → 转换（有返回值）
// thenAccept → 消费（无返回值）
// thenRun    → 执行（不关心前面的结果）
```

### 8.3 异步编排（组合多个 Future）

```java
// === 场景：同时查询用户信息、订单信息、积分信息 ===

CompletableFuture<User> userFuture = CompletableFuture.supplyAsync(() -> {
    return userService.getUser(userId);
});

CompletableFuture<Order> orderFuture = CompletableFuture.supplyAsync(() -> {
    return orderService.getOrders(userId);
});

CompletableFuture<Points> pointsFuture = CompletableFuture.supplyAsync(() -> {
    return pointsService.getPoints(userId);
});

// 等待全部完成
CompletableFuture.allOf(userFuture, orderFuture, pointsFuture).join();

// 组合结果
UserProfile profile = new UserProfile(
    userFuture.join(),
    orderFuture.join(),
    pointsFuture.join()
);
```

### 8.4 异常处理

```java
CompletableFuture.supplyAsync(() -> {
    if (true) throw new RuntimeException("出错了");
    return "ok";
})
.exceptionally(ex -> {
    // 异常时执行
    System.out.println("异常: " + ex.getMessage());
    return "默认值";
})
.thenAccept(System.out::println);  // 输出: 默认值

// handle：同时处理正常结果和异常
CompletableFuture.supplyAsync(() -> "ok")
.handle((result, ex) -> {
    if (ex != null) return "异常: " + ex.getMessage();
    return "成功: " + result;
})
.thenAccept(System.out::println);
```

### 8.5 超时控制（JDK 9+）

```java
CompletableFuture.supplyAsync(() -> {
    // 模拟慢查询
    try { Thread.sleep(5000); } catch (Exception e) {}
    return "结果";
})
.orTimeout(3, TimeUnit.SECONDS)          // 3秒超时抛 TimeoutException
.completeOnTimeout("默认值", 3, TimeUnit.SECONDS);  // 3秒超时返回默认值
```

---

## 9. ForkJoinPool（分治并行）

### 9.1 概述

ForkJoinPool 是 JDK 7 引入的线程池，专为**分治算法**设计，采用**工作窃取**（Work-Stealing）算法。

```
工作窃取算法：
- 每个线程有自己的任务队列
- 空闲线程从其他线程的队列"偷"任务执行
- 充分利用多核 CPU
```

### 9.2 使用示例

```java
import java.util.concurrent.*;

// 任务：计算数组元素之和
public class ForkJoinDemo extends RecursiveTask<Long> {
    private final long[] array;
    private final int start, end;
    private static final int THRESHOLD = 10000;  // 阈值

    public ForkJoinDemo(long[] array, int start, int end) {
        this.array = array;
        this.start = start;
        this.end = end;
    }

    @Override
    protected Long compute() {
        // 小任务直接计算
        if (end - start <= THRESHOLD) {
            long sum = 0;
            for (int i = start; i < end; i++) {
                sum += array[i];
            }
            return sum;
        }

        // 大任务拆分
        int mid = (start + end) / 2;
        ForkJoinDemo left = new ForkJoinDemo(array, start, mid);
        ForkJoinDemo right = new ForkJoinDemo(array, mid, end);

        left.fork();             // 异步执行左半部分
        long rightResult = right.compute();  // 当前线程执行右半部分
        long leftResult = left.join();       // 等待左半部分结果

        return leftResult + rightResult;
    }

    public static void main(String[] args) {
        long[] array = new long[100_000_000];
        for (int i = 0; i < array.length; i++) {
            array[i] = i;
        }

        ForkJoinPool pool = new ForkJoinPool();
        long result = pool.invoke(new ForkJoinDemo(array, 0, array.length));
        System.out.println("总和: " + result);  // 4999999950000000
        pool.shutdown();
    }
}
```

### 9.3 Parallel Stream（并行流，底层用 ForkJoinPool）

```java
import java.util.stream.*;
import java.util.*;

List<Integer> list = IntStream.rangeClosed(1, 100).boxed().collect(Collectors.toList());

// 并行流（自动使用 ForkJoinPool.commonPool）
long sum = list.parallelStream()
    .mapToLong(i -> i * 2)
    .sum();

// ⚠️ 注意：
// 1. parallelStream 使用公共线程池，可能影响其他并行流
// 2. 不适合 IO 密集型任务
// 3. 数据量小时并行流反而更慢（线程开销 > 并行收益）
```

---

## 10. 虚拟线程（Virtual Threads - JDK 21）

### 10.1 概述

虚拟线程是 JDK 21 正式引入的轻量级线程，由 JVM 管理（不依赖 OS 线程），可以创建数百万个。

```
┌─────────────────────────────────────────────────────────────┐
│                    线程模型对比                               │
├──────────────────┬──────────────────┬───────────────────────┤
│                  │ 平台线程          │ 虚拟线程               │
├──────────────────┼──────────────────┼───────────────────────┤
│ 映射关系          │ 1:1 映射 OS 线程 │ N:1 映射 OS 线程（M:N）│
│ 创建数量          │ ~数千个           │ ~数百万个              │
│ 创建开销          │ 高（~1MB 栈空间） │ 低（~几KB）            │
│ 切换开销          │ OS 上下文切换     │ JVM 调度（极低）       │
│ 适用场景          │ CPU 密集型        │ IO 密集型 ⭐           │
│ 阻塞代价          │ 高                │ 低（自动让出载体线程） │
└──────────────────┴──────────────────┴───────────────────────┘
```

### 10.2 使用方式

```java
// 1. 直接创建
Thread vt = Thread.ofVirtual().start(() -> {
    System.out.println("虚拟线程: " + Thread.currentThread());
});

// 2. 使用 Builder
Thread vt2 = Thread.ofVirtual()
    .name("vt-", 0)
    .start(() -> System.out.println("虚拟线程执行"));

// 3. 虚拟线程池（推荐）
try (var executor = Executors.newVirtualThreadPerTaskExecutor()) {
    for (int i = 0; i < 100_000; i++) {
        int taskId = i;
        executor.submit(() -> {
            // 模拟 IO 操作
            Thread.sleep(100);
            return "任务" + taskId;
        });
    }
}

// 4. 结构化并发（JDK 21 预览）
try (var scope = StructuredTaskScope.ShutdownOnFailure()) {
    var userTask = scope.fork(() -> fetchUser(userId));
    var orderTask = scope.fork(() -> fetchOrders(userId));
    scope.join();
    var user = userTask.resultNow();
    var orders = orderTask.resultNow();
    return new UserOrders(user, orders);
}
```

### 10.3 虚拟线程注意事项

```
⚠️ 虚拟线程的 Pinned 问题：
- 在 synchronized 块中执行阻塞操作会"钉住"（pin）载体线程
- 解决方案：用 ReentrantLock 替代 synchronized

// ❌ 可能 pin 载体线程
synchronized (lock) {
    httpClient.send(request);  // IO 阻塞
}

// ✅ 推荐
reentrantLock.lock();
try {
    httpClient.send(request);  // IO 阻塞，虚拟线程可以正常让出
} finally {
    reentrantLock.unlock();
}

⚠️ 虚拟线程不适合：
- CPU 密集型任务（没有阻塞点，无法体现优势）
- 需要线程亲和性的场景（ThreadLocal 开销大）
```

---

## 11. volatile 关键字

### 11.1 作用

```java
// volatile 保证：
// 1. 可见性：一个线程修改后，其他线程立即可见
// 2. 有序性：禁止指令重排（内存屏障）
// ⚠️ 不保证原子性！

private volatile boolean running = true;

// 线程1
while (running) {
    // 如果没有 volatile，线程1可能永远看不到 running 被改为 false
    // （CPU 缓存中读取，不从主内存读取）
}

// 线程2
running = false;  // 修改后立即对线程1可见
```

### 11.2 经典应用：双重检查锁定（DCL）

```java
public class Singleton {
    // ⚠️ 必须用 volatile，防止指令重排导致获取到未初始化的对象
    private static volatile Singleton instance;

    public static Singleton getInstance() {
        if (instance == null) {                    // 第1次检查（无锁）
            synchronized (Singleton.class) {
                if (instance == null) {            // 第2次检查（有锁）
                    instance = new Singleton();    // 不是原子操作！
                    // 实际分为 3 步：
                    // 1. 分配内存
                    // 2. 初始化对象
                    // 3. 引用指向内存
                    // 可能被重排为 1→3→2，其他线程看到未初始化的对象
                }
            }
        }
        return instance;
    }
}
```

### 11.3 volatile vs synchronized

```
┌──────────────┬──────────────┬────────────────┐
│              │ volatile     │ synchronized   │
├──────────────┼──────────────┼────────────────┤
│ 原子性       │ ❌ 不保证    │ ✅ 保证         │
│ 可见性       │ ✅ 保证      │ ✅ 保证         │
│ 有序性       │ ✅ 保证      │ ✅ 保证         │
│ 阻塞         │ ❌ 不会      │ ✅ 会           │
│ 使用场景     │ 状态标志、DCL│ 临界区保护      │
└──────────────┴──────────────┴────────────────┘
```

---

## 12. ThreadLocal（线程局部变量）

### 12.1 概述

ThreadLocal 为每个线程提供独立的变量副本，线程间互不影响。

```
线程A → ThreadLocal → 值A（独立副本）
线程B → ThreadLocal → 值B（独立副本）
线程C → ThreadLocal → 值C（独立副本）
```

### 12.2 使用示例

```java
public class ThreadLocalDemo {
    // 每个线程有独立的 SimpleDateFormat（SimpleDateFormat 是非线程安全的）
    private static final ThreadLocal<SimpleDateFormat> dateFormat =
        ThreadLocal.withInitial(() -> new SimpleDateFormat("yyyy-MM-dd"));

    public static String formatDate(Date date) {
        return dateFormat.get().format(date);  // 每个线程获取自己的实例
    }

    // 用完一定要清理！（否则会导致内存泄漏）
    public static void cleanup() {
        dateFormat.remove();
    }
}
```

### 12.3 典型应用场景

```java
// 1. 用户会话上下文
public class UserContext {
    private static final ThreadLocal<User> CURRENT_USER = new ThreadLocal<>();

    public static void setUser(User user) { CURRENT_USER.set(user); }
    public static User getUser() { return CURRENT_USER.get(); }
    public static void clear() { CURRENT_USER.remove(); }
}

// 在拦截器中设置
public class AuthInterceptor {
    public void preHandle(HttpServletRequest request) {
        User user = extractUser(request);
        UserContext.setUser(user);
    }

    public void afterCompletion() {
        UserContext.clear();  // ⚠️ 必须清理！
    }
}

// 在业务代码中使用
public void businessLogic() {
    User user = UserContext.getUser();  // 无需传递参数
    // ...
}
```

### 12.4 内存泄漏问题

```
⚠️ ThreadLocal 内存泄漏原理：

Thread 对象
  └── ThreadLocalMap（自定义 HashMap）
        ├── Entry(弱引用key, 强引用value)
        └── ...

- key 是 ThreadLocal 的弱引用
- 当 ThreadLocal 对象被 GC 回收后，key 变为 null
- 但 value 仍然被 Entry 强引用，无法回收
- 如果线程是线程池中的线程（长期存活），value 永远不会被回收

✅ 解决方案：用完后调用 threadLocal.remove()
```

---

## 13. 原子类（Atomic Classes）

### 13.1 分类

```
java.util.concurrent.atomic 包：

基本类型：
├── AtomicInteger      // int 原子操作
├── AtomicLong         // long 原子操作
└── AtomicBoolean      // boolean 原子操作

数组类型：
├── AtomicIntegerArray
├── AtomicLongArray
└── AtomicReferenceArray

引用类型：
├── AtomicReference<T>           // 引用原子更新
├── AtomicStampedReference<T>    // 带版本号（解决 ABA）
└── AtomicMarkableReference<T>   // 带标记位

字段更新器：
├── AtomicIntegerFieldUpdater
├── AtomicLongFieldUpdater
└── AtomicReferenceFieldUpdater

累加器（JDK 8，高性能）：
├── LongAdder      // 高并发下比 AtomicLong 快
└── LongAccumulator
```

### 13.2 使用示例

```java
import java.util.concurrent.atomic.*;

// AtomicInteger
AtomicInteger count = new AtomicInteger(0);
count.incrementAndGet();       // ++i (返回新值)
count.getAndIncrement();       // i++ (返回旧值)
count.addAndGet(5);            // i += 5
count.compareAndSet(5, 10);   // CAS: if i==5 then i=10
count.updateAndGet(x -> x * 2); // 函数式更新

// LongAdder（高并发推荐）
LongAdder adder = new LongAdder();
adder.increment();
adder.add(5);
long sum = adder.sum();  // 获取总和

// 使用场景：高并发计数器、统计、序列号生成
```

### 13.3 AtomicLong vs LongAdder

```
┌────────────────┬──────────────────┬──────────────────┐
│                │ AtomicLong       │ LongAdder        │
├────────────────┼──────────────────┼──────────────────┤
│ 实现方式        │ 单个变量 CAS     │ 分段 Cell 数组   │
│ 高并发性能      │ 竞争激烈时退化    │ 高并发下优秀 ⭐   │
│ 精确读取        │ ✅ 精确          │ ⚠️ sum() 近似    │
│ 适用场景        │ 低并发、需要精确  │ 高并发统计        │
└────────────────┴──────────────────┴──────────────────┘
```

---

## 14. 阻塞队列（BlockingQueue）

### 14.1 常用实现

```
┌──────────────────────────┬──────────────────────────────────┐
│ 实现类                    │ 特点                              │
├──────────────────────────┼──────────────────────────────────┤
│ ArrayBlockingQueue        │ 有界数组，必须指定容量             │
│ LinkedBlockingQueue       │ 有界链表，默认 Integer.MAX_VALUE  │
│ PriorityBlockingQueue     │ 优先级排序，无界                  │
│ SynchronousQueue          │ 不存储元素，直接传递（CachedPool） │
│ DelayQueue                │ 延迟获取，元素实现 Delayed 接口    │
│ LinkedTransferQueue       │ 高性能无界队列                    │
│ LinkedBlockingDeque       │ 双端阻塞队列                     │
└──────────────────────────┴──────────────────────────────────┘
```

### 14.2 核心方法

```java
BlockingQueue<String> queue = new ArrayBlockingQueue<>(10);

// === 插入 ===
queue.put("item");           // 阻塞等待（满了就等）
queue.offer("item");         // 非阻塞（满了返回 false）
queue.offer("item", 5, TimeUnit.SECONDS);  // 超时等待

// === 取出 ===
String item = queue.take();          // 阻塞等待（空了就等）
String item = queue.poll();          // 非阻塞（空了返回 null）
String item = queue.poll(5, TimeUnit.SECONDS);  // 超时等待

// === 查询 ===
queue.size();
queue.isEmpty();
queue.remainingCapacity();
```

### 14.3 生产者-消费者模式

```java
public class ProducerConsumerDemo {
    private static final BlockingQueue<Task> queue = new ArrayBlockingQueue<>(100);

    // 生产者
    static class Producer implements Runnable {
        @Override
        public void run() {
            try {
                while (true) {
                    Task task = createTask();
                    queue.put(task);  // 队列满了会阻塞
                    System.out.println("生产: " + task);
                }
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        }
    }

    // 消费者
    static class Consumer implements Runnable {
        @Override
        public void run() {
            try {
                while (true) {
                    Task task = queue.take();  // 队列空了会阻塞
                    process(task);
                    System.out.println("消费: " + task);
                }
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        }
    }

    public static void main(String[] args) {
        // 2个生产者，3个消费者
        ExecutorService pool = Executors.newFixedThreadPool(5);
        pool.submit(new Producer());
        pool.submit(new Producer());
        pool.submit(new Consumer());
        pool.submit(new Consumer());
        pool.submit(new Consumer());
    }
}
```

---

## 15. 并发集合

### 15.1 常用并发集合

```
┌──────────────────────────┬──────────────────────────────────┐
│ 集合                      │ 特点                              │
├──────────────────────────┼──────────────────────────────────┤
│ ConcurrentHashMap         │ 分段锁/CAS，并发 HashMap ⭐      │
│ ConcurrentSkipListMap     │ 跳表实现的有序并发 Map            │
│ ConcurrentSkipListSet     │ 跳表实现的有序并发 Set            │
│ ConcurrentLinkedQueue     │ 无锁并发队列（CAS）              │
│ ConcurrentLinkedDeque     │ 无锁并发双端队列                  │
│ CopyOnWriteArrayList      │ 写时复制，适合读多写少            │
│ CopyOnWriteArraySet       │ 写时复制 Set                     │
│ Collections.synchronizedXxx│ 包装为同步集合（粗粒度锁）        │
└──────────────────────────┴──────────────────────────────────┘
```

### 15.2 ConcurrentHashMap 核心原理

```java
// JDK 7：Segment 分段锁（16 个 Segment，最多 16 个线程并发写）

// JDK 8+：CAS + synchronized（锁粒度细化到单个桶）
// - 桶为空：CAS 插入
// - 桶有元素：synchronized 锁住链表头/红黑树根

ConcurrentHashMap<String, Integer> map = new ConcurrentHashMap<>();
map.put("key", 1);
map.get("key");
map.putIfAbsent("key", 2);    // CAS 语义
map.computeIfAbsent("key", k -> expensiveCompute(k));
```

---

## 16. 线程间通信方式总结

```
┌────────────────────────┬──────────────────────────────────────┐
│ 方式                    │ 说明                                  │
├────────────────────────┼──────────────────────────────────────┤
│ synchronized + wait/   │ 最基本的线程通信方式                   │
│ notify                 │                                      │
├────────────────────────┼──────────────────────────────────────┤
│ ReentrantLock +        │ 更灵活的条件变量                      │
│ Condition              │ 可以有多个等待队列                    │
├────────────────────────┼──────────────────────────────────────┤
│ BlockingQueue          │ 生产者-消费者模式 ⭐                  │
├────────────────────────┼──────────────────────────────────────┤
│ CountDownLatch         │ 等待 N 个线程完成                     │
├────────────────────────┼──────────────────────────────────────┤
│ CyclicBarrier          │ N 个线程同步执行                      │
├────────────────────────┼──────────────────────────────────────┤
│ Semaphore              │ 控制并发访问数                        │
├────────────────────────┼──────────────────────────────────────┤
│ CompletableFuture      │ 异步编排 ⭐                           │
├────────────────────────┼──────────────────────────────────────┤
│ Exchanger              │ 两个线程交换数据                      │
├────────────────────────┼──────────────────────────────────────┤
│ PipedInputStream/      │ 管道流通信                           │
│ PipedOutputStream      │                                      │
├────────────────────────┼──────────────────────────────────────┤
│ volatile               │ 共享变量的可见性（状态标志）           │
├────────────────────────┼──────────────────────────────────────┤
│ ThreadLocal            │ 线程间数据隔离（非通信）              │
└────────────────────────┴──────────────────────────────────────┘
```

### Condition 示例

```java
ReentrantLock lock = new ReentrantLock();
Condition notFull = lock.newCondition();
Condition notEmpty = lock.newCondition();

// 生产者
lock.lock();
try {
    while (queue.isFull()) notFull.await();
    queue.add(item);
    notEmpty.signal();  // 只唤醒消费者
} finally {
    lock.unlock();
}

// 消费者
lock.lock();
try {
    while (queue.isEmpty()) notEmpty.await();
    Task item = queue.poll();
    notFull.signal();  // 只唤醒生产者
} finally {
    lock.unlock();
}
```

---

## 17. 死锁的产生与解决

### 17.1 死锁的四个必要条件

```
1. 互斥条件：资源只能被一个线程占用
2. 占有并等待：持有资源的线程在等待其他资源时不释放
3. 不可抢占：已获取的资源不能被其他线程抢走
4. 循环等待：线程之间形成环形的资源等待链

四个条件同时成立时 → 死锁
```

### 17.2 死锁示例

```java
public class DeadLockDemo {
    private static final Object lockA = new Object();
    private static final Object lockB = new Object();

    public static void main(String[] args) {
        // 线程1：先锁A，再锁B
        new Thread(() -> {
            synchronized (lockA) {
                System.out.println("线程1: 持有A，等待B");
                try { Thread.sleep(100); } catch (Exception e) {}
                synchronized (lockB) {
                    System.out.println("线程1: 持有A和B");
                }
            }
        }).start();

        // 线程2：先锁B，再锁A → 💀 死锁！
        new Thread(() -> {
            synchronized (lockB) {
                System.out.println("线程2: 持有B，等待A");
                try { Thread.sleep(100); } catch (Exception e) {}
                synchronized (lockA) {
                    System.out.println("线程2: 持有B和A");
                }
            }
        }).start();
    }
}
```

### 17.3 解决方案

```java
// 方案1：统一加锁顺序
// 线程1和线程2都先锁A再锁B
synchronized (lockA) {
    synchronized (lockB) {
        // 安全
    }
}

// 方案2：使用 tryLock + 超时
if (lock.tryLock(5, TimeUnit.SECONDS)) {
    try { ... } finally { lock.unlock(); }
} else {
    // 超时，释放已持有的锁，重试
}

// 方案3：使用 LockSupport

// 方案4：使用无锁数据结构（ConcurrentHashMap, Atomic*）
```

### 17.4 死锁检测

```bash
# JDK 自带工具：jstack
jstack <pid>           # 打印线程堆栈，会自动检测死锁

# JConsole / VisualVM 图形化工具

# 编程方式检测
ThreadMXBean tmx = ManagementFactory.getThreadMXBean();
long[] deadlockedThreads = tmx.findDeadlockedThreads();
```

---

## 18. 最佳实践与面试高频题

### 18.1 多线程编程黄金法则

```
1. 优先使用线程池，不要手动 new Thread()
2. 优先使用 synchronized（简单场景），需要高级功能才用 Lock
3. 优先使用并发集合（ConcurrentHashMap），不要用 Collections.synchronizedMap
4. 优先使用 BlockingQueue 做生产者-消费者，不要手动 wait/notify
5. 优先使用 CompletableFuture 做异步编排
6. ThreadLocal 用完一定要 remove()
7. 线程池一定要手动创建（阿里规范），不要用 Executors
8. 捕获 InterruptedException 后要恢复中断状态
9. volatile 只保证可见性，不保证原子性
10. 高并发计数用 LongAdder，不用 AtomicLong
```

### 18.2 面试高频题

**Q1: start() 和 run() 的区别？**
> `start()` 启动新线程，JVM 调用 `run()` 方法；直接调用 `run()` 只是普通方法调用，不会启动新线程。

**Q2: sleep() 和 wait() 的区别？**
> `sleep()` 是 Thread 的方法，不释放锁；`wait()` 是 Object 的方法，释放锁。`sleep()` 到时间自动恢复；`wait()` 需要 `notify()` 唤醒。

**Q3: 线程池的 7 个核心参数？**
> `corePoolSize`、`maximumPoolSize`、`keepAliveTime`、`unit`、`workQueue`、`threadFactory`、`handler`。

**Q4: 为什么用线程池？**
> 1）降低线程创建/销毁开销；2）控制并发数；3）统一管理监控。

**Q5: ThreadPoolExecutor 的执行流程？**
> 核心线程 → 队列 → 临时线程 → 拒绝策略。

**Q6: ConcurrentHashMap 怎么保证线程安全？**
> JDK 7 用 Segment 分段锁；JDK 8 用 CAS + synchronized（锁桶）。

**Q7: 虚拟线程和平台线程的区别？**
> 虚拟线程由 JVM 管理，轻量级，可创建数百万个，适合 IO 密集型；平台线程 1:1 映射 OS 线程，开销大。

**Q8: 如何优雅停止线程？**
> 不要用 `stop()`（已废弃），用 `interrupt()` 中断标志 + 异常处理。线程池用 `shutdown()`。

**Q9: CompletableFuture 和 Future 的区别？**
> Future 的 `get()` 阻塞，不支持链式调用和异步编排；CompletableFuture 支持链式调用、组合、异常处理、超时。

**Q10: volatile 的作用和局限？**
> 保证可见性和有序性，不保证原子性。适合状态标志和 DCL 单例。

---

> 📅 文档创建时间：2026-05-15
> 📖 参考：《Java 并发编程的艺术》、《Java 并发编程实战》、JDK 官方文档