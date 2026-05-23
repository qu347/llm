# Java 锁（Lock）完整指南 —— 从基础到高级

> 📌 本文档全面梳理 Java 并发编程中的所有锁机制，适合面试复习和实际开发参考。

---

## 📋 目录

1. [锁的全景图](#1-锁的全景图)
2. [synchronized（内置锁）](#2-synchronized内置锁)
3. [ReentrantLock（可重入锁）](#3-reentrantlock可重入锁)
4. [ReentrantReadWriteLock（读写锁）](#4-reentrantreadwritelock读写锁)
5. [StampedLock（戳锁）](#5-stampedlock戳锁)
6. [Semaphore（信号量）](#6-semaphore信号量)
7. [CountDownLatch（倒计时门闩）](#7-countdownlatch倒计时门闩)
8. [CyclicBarrier（循环栅栏）](#8-cyclicbarrier循环栅栏)
9. [Phaser（阶段同步器）](#9-phaser阶段同步器)
10. [LockSupport（线程阻塞/唤醒工具）](#10-locksupport线程阻塞唤醒工具)
11. [自旋锁（SpinLock）](#11-自旋锁spinlock)
12. [公平锁 vs 非公平锁](#12-公平锁-vs-非公平锁)
13. [乐观锁 vs 悲观锁](#13-乐观锁-vs-悲观锁)
14. [锁的分类体系总结](#14-锁的分类体系总结)
15. [最佳实践与选型指南](#15-最佳实践与选型指南)

---

## 1. 锁的全景图

```
┌─────────────────────────────────────────────────────────────────┐
│                        Java 锁的分类                             │
├─────────────────┬───────────────────────────────────────────────┤
│  按悲观/乐观分   │  悲观锁: synchronized, ReentrantLock          │
│                 │  乐观锁: CAS, Atomic*, StampedLock 读模式     │
├─────────────────┼───────────────────────────────────────────────┤
│  按公平性分      │  公平锁: new ReentrantLock(true)              │
│                 │  非公平锁: synchronized, new ReentrantLock()  │
├─────────────────┼───────────────────────────────────────────────┤
│  按可重入性分    │  可重入锁: synchronized, ReentrantLock        │
│                 │  不可重入锁: 自定义实现                        │
├─────────────────┼───────────────────────────────────────────────┤
│  按锁的粒度分    │  粗粒度锁: 整个对象/方法加锁                   │
│                 │  细粒度锁: 代码块/段锁 (ReadWriteLock)        │
├─────────────────┼───────────────────────────────────────────────┤
│  JVM 层面       │  偏向锁 → 轻量级锁 → 重量级锁（锁升级）        │
└─────────────────┴───────────────────────────────────────────────┘
```

---

## 2. synchronized（内置锁）

### 2.1 概述

`synchronized` 是 Java 最基础的关键字锁，由 JVM 内置实现，也叫"内置锁"或"监视器锁"（Monitor Lock）。

### 2.2 三种使用方式

```java
// 方式1：修饰实例方法 → 锁的是当前对象实例 this
public synchronized void method1() {
    // 临界区代码
}

// 方式2：修饰静态方法 → 锁的是 Class 对象（所有实例共享）
public static synchronized void method2() {
    // 临界区代码
}

// 方式3：修饰代码块 → 锁的是指定对象
public void method3() {
    synchronized (this) {           // 锁当前对象
        // 临界区代码
    }
    synchronized (MyClass.class) {  // 锁 Class 对象
        // 临界区代码
    }
    synchronized (lockObj) {        // 锁任意对象
        // 临界区代码
    }
}
```

### 2.3 核心特性

| 特性 | 说明 |
|------|------|
| **互斥性** | 同一时刻只有一个线程能进入 |
| **可重入性** | 同一线程可以多次获取同一把锁 |
| **自动释放** | 离开同步块自动释放（不需要手动 unlock） |
| **非公平性** | 不保证等待最长的线程优先获取锁 |
| **不可中断** | 等待获取锁的线程不能被中断 |

### 2.4 经典示例：线程安全的计数器

```java
public class SynchronizedCounter {
    private int count = 0;

    // ✅ 安全：synchronized 保证同一时刻只有一个线程执行
    public synchronized void increment() {
        count++;
    }

    public synchronized int getCount() {
        return count;
    }

    // 演示：10个线程各加10000次
    public static void main(String[] args) throws InterruptedException {
        SynchronizedCounter counter = new SynchronizedCounter();
        
        Thread[] threads = new Thread[10];
        for (int i = 0; i < 10; i++) {
            threads[i] = new Thread(() -> {
                for (int j = 0; j < 10000; j++) {
                    counter.increment();
                }
            });
            threads[i].start();
        }
        
        for (Thread t : threads) t.join();
        System.out.println("期望: 100000, 实际: " + counter.getCount());
        // ✅ 结果一定是 100000
    }
}
```

### 2.5 锁升级机制（JVM 优化）

JDK 6 之后，JVM 对 `synchronized` 做了大幅优化，引入了**锁升级**机制：

```
无锁 → 偏向锁 → 轻量级锁 → 重量级锁
       ↑ 只有1个线程  ↑ 多个线程交替  ↑ 多个线程竞争激烈
       ↑ CAS 加标记  ↑ CAS 自旋     ↑ OS 互斥量(内核态)
       ↑ 性能最高    ↑ 性能较高      ↑ 性能较低
```

| 锁状态 | 适用场景 | 实现原理 | 开销 |
|--------|---------|---------|------|
| **偏向锁** | 只有一个线程访问 | CAS 在对象头记录线程 ID | 极低（几乎无开销） |
| **轻量级锁** | 多线程交替执行（无竞争） | CAS 自旋等待 | 低 |
| **重量级锁** | 多线程激烈竞争 | OS 的 mutex（内核态切换） | 高 |

> ⚠️ 注意：JDK 15 废弃了偏向锁（JEP 374），因为现代应用中偏向锁带来的收益很小。

### 2.6 wait/notify 机制

`synchronized` 配合 `wait()`、`notify()`、`notifyAll()` 实现线程间通信：

```java
public class ProducerConsumer {
    private final Queue<Integer> queue = new LinkedList<>();
    private final int MAX_SIZE = 5;
    private final Object lock = new Object();

    // 生产者
    public void produce() throws InterruptedException {
        synchronized (lock) {
            while (queue.size() == MAX_SIZE) {
                lock.wait();  // 队列满了，等待消费者
            }
            queue.add(new Random().nextInt(100));
            System.out.println("生产: " + queue.size());
            lock.notifyAll();  // 通知消费者
        }
    }

    // 消费者
    public int consume() throws InterruptedException {
        synchronized (lock) {
            while (queue.isEmpty()) {
                lock.wait();  // 队列空了，等待生产者
            }
            int val = queue.poll();
            System.out.println("消费: " + queue.size());
            lock.notifyAll();  // 通知生产者
            return val;
        }
    }
}
```

---

## 3. ReentrantLock（可重入锁）

### 3.1 概述

`ReentrantLock` 是 `java.util.concurrent.locks` 包中的显式锁，功能比 `synchronized` 更强大，需要手动 lock/unlock。

### 3.2 基本用法

```java
import java.util.concurrent.locks.ReentrantLock;

public class ReentrantLockDemo {
    private final ReentrantLock lock = new ReentrantLock();
    private int count = 0;

    public void increment() {
        lock.lock();           // 获取锁
        try {
            count++;
        } finally {
            lock.unlock();     // ⚠️ 必须在 finally 中释放！
        }
    }

    // 推荐写法：tryLock + timeout（防止死锁）
    public void safeIncrement() {
        try {
            // 尝试获取锁，最多等 5 秒
            if (lock.tryLock(5, TimeUnit.SECONDS)) {
                try {
                    count++;
                } finally {
                    lock.unlock();
                }
            } else {
                System.out.println("获取锁超时，放弃操作");
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }
}
```

### 3.3 synchronized vs ReentrantLock

```
┌──────────────────────┬──────────────────────┬──────────────────────┐
│ 特性                  │ synchronized         │ ReentrantLock        │
├──────────────────────┼──────────────────────┼──────────────────────┤
│ 实现层面              │ JVM 关键字           │ Java 类（API）        │
│ 获取/释放             │ 自动（进入/离开块）   │ 手动（lock/unlock）   │
│ 可重入                │ ✅ 是               │ ✅ 是                │
│ 公平锁                │ ❌ 只有非公平        │ ✅ 可选公平/非公平    │
│ 可中断                │ ❌ 不可中断         │ ✅ lockInterruptibly()│
│ 超时获取              │ ❌ 不支持           │ ✅ tryLock(timeout)   │
│ 条件变量              │ wait/notify（1个）   │ Condition（多个）     │
│ 锁状态查询            │ ❌ 不支持           │ ✅ isLocked() 等      │
│ 性能（JDK 6+）        │ 优化后与RLock相当    │ 略高灵活性            │
└──────────────────────┴──────────────────────┴──────────────────────┘

选择建议：
- 简单同步场景 → synchronized（代码简洁，不易出错）
- 需要高级功能 → ReentrantLock（公平锁、可中断、超时、多条件）
```

### 3.4 高级功能示例

```java
ReentrantLock lock = new ReentrantLock(true); // true = 公平锁

// 1. 可中断获取锁
try {
    lock.lockInterruptibly();  // 等待时可被 interrupt() 中断
    // 临界区
} catch (InterruptedException e) {
    System.out.println("等待锁时被中断");
}

// 2. 尝试获取锁（非阻塞）
if (lock.tryLock()) {     // 立即返回 true/false
    try {
        // 拿到锁，执行操作
    } finally {
        lock.unlock();
    }
} else {
    // 没拿到锁，执行其他逻辑
}

// 3. 查询锁信息
lock.getHoldCount()        // 当前线程持有次数
lock.isHeldByCurrentThread() // 当前线程是否持有
lock.getQueueLength()      // 等待队列长度
lock.isLocked()            // 是否被任意线程持有
```

---

## 4. ReentrantReadWriteLock（读写锁）

### 4.1 概述

读写锁将锁分为**读锁**和**写锁**，实现读写分离：

```
┌───────────┬───────────┬───────────────┐
│           │ 读锁      │ 写锁          │
├───────────┼───────────┼───────────────┤
│ 读锁      │ ✅ 共享    │ ❌ 互斥       │
│ 写锁      │ ❌ 互斥    │ ❌ 互斥       │
└───────────┴───────────┴───────────────┘

- 多个线程可以同时持有读锁（读读不互斥）
- 写锁与任何锁都互斥（读写互斥、写写互斥）
- 适用场景：读多写少（如缓存、配置中心）
```

### 4.2 使用示例

```java
import java.util.concurrent.locks.ReentrantReadWriteLock;
import java.util.*;

public class ReadWriteLockDemo {
    private final Map<String, String> cache = new HashMap<>();
    private final ReentrantReadWriteLock rwLock = new ReentrantReadWriteLock();
    private final ReentrantReadWriteLock.ReadLock readLock = rwLock.readLock();
    private final ReentrantReadWriteLock.WriteLock writeLock = rwLock.writeLock();

    // 读操作：多个线程可以同时读
    public String get(String key) {
        readLock.lock();
        try {
            return cache.get(key);
        } finally {
            readLock.unlock();
        }
    }

    // 写操作：独占，其他读写都要等
    public void put(String key, String value) {
        writeLock.lock();
        try {
            cache.put(key, value);
        } finally {
            writeLock.unlock();
        }
    }

    // 缓存模式：先读后写（锁降级）
    public String getOrCompute(String key, String defaultValue) {
        // 1. 先读
        readLock.lock();
        try {
            String val = cache.get(key);
            if (val != null) return val;
        } finally {
            readLock.unlock();
        }

        // 2. 写（需要先释放读锁，再获取写锁）
        writeLock.lock();
        try {
            // 双重检查（可能其他线程已经写入了）
            String val = cache.get(key);
            if (val == null) {
                val = defaultValue;
                cache.put(key, val);
            }
            return val;
        } finally {
            writeLock.unlock();
        }
    }
}
```

### 4.3 锁降级（写锁 → 读锁）

```java
// 写锁降级为读锁（写完数据后立即可读，不释放写锁的情况下获取读锁）
writeLock.lock();
try {
    // 写入数据
    data = newValue;
    
    // 降级：在持有写锁的同时获取读锁
    readLock.lock();
} finally {
    writeLock.unlock();  // 释放写锁（但还持有读锁）
}

try {
    // 现在只持有读锁，其他线程可以读
    System.out.println(data);
} finally {
    readLock.unlock();
}

// ⚠️ 注意：读锁不能升级为写锁（会死锁！）
```

---

## 5. StampedLock（戳锁）

### 5.1 概述

`StampedLock` 是 JDK 8 引入的读写锁，比 `ReentrantReadWriteLock` 性能更高，支持三种模式：

```
┌──────────────┬───────────────────────────────────────────┐
│ 模式          │ 说明                                      │
├──────────────┼───────────────────────────────────────────┤
│ 写锁（独占）  │ writeLock() → 返回 stamp                 │
│ 悲观读锁（共享）│ readLock() → 返回 stamp                 │
│ 乐观读（无锁）│ tryOptimisticRead() → 返回 stamp         │
│              │ 读完后用 validate(stamp) 检查是否被修改     │
└──────────────┴───────────────────────────────────────────┘
```

### 5.2 使用示例

```java
import java.util.concurrent.locks.StampedLock;

public class StampedLockDemo {
    private double x, y;        // 坐标
    private final StampedLock sl = new StampedLock();

    // 写操作
    public void move(double deltaX, double deltaY) {
        long stamp = sl.writeLock();  // 获取写锁
        try {
            x += deltaX;
            y += deltaY;
        } finally {
            sl.unlockWrite(stamp);    // 释放写锁
        }
    }

    // 乐观读（推荐，性能最高）
    public double distanceFromOrigin() {
        long stamp = sl.tryOptimisticRead();  // 乐观读，不加锁！
        double currentX = x, currentY = y;    // 读取数据
        
        if (!sl.validate(stamp)) {            // 检查期间是否有写操作
            // 有写操作发生，升级为悲观读锁
            stamp = sl.readLock();
            try {
                currentX = x;
                currentY = y;
            } finally {
                sl.unlockRead(stamp);
            }
        }
        return Math.sqrt(currentX * currentX + currentY * currentY);
    }
}
```

### 5.3 三种读写锁对比

```
┌──────────────────────┬─────────────┬─────────────┬─────────────┐
│ 特性                  │ RRWL        │ StampedLock │ 推荐        │
├──────────────────────┼─────────────┼─────────────┼─────────────┤
│ 读读并发              │ ✅          │ ✅          │ -           │
│ 读写互斥              │ ✅ 悲观     │ ✅ 悲观     │ -           │
│ 乐观读               │ ❌          │ ✅          │ StampedLock │
│ 可重入               │ ✅          │ ❌          │ RRWL        │
│ Condition 支持       │ ✅          │ ❌          │ RRWL        │
│ 性能（读多写少）       │ 高          │ 最高         │ StampedLock │
└──────────────────────┴─────────────┴─────────────┴─────────────┘

⚠️ StampedLock 不可重入！使用时要小心避免在锁内递归调用。
```

---

## 6. Semaphore（信号量）

### 6.1 概述

信号量允许多个线程同时访问共享资源，相当于"带计数的锁"。

### 6.2 使用示例：连接池

```java
import java.util.concurrent.Semaphore;

public class ConnectionPool {
    private final Semaphore semaphore;
    private final String[] connections;
    private final boolean[] used;

    public ConnectionPool(int size) {
        this.semaphore = new Semaphore(size, true); // true = 公平
        this.connections = new String[size];
        this.used = new boolean[size];
        for (int i = 0; i < size; i++) {
            connections[i] = "Connection-" + i;
        }
    }

    public String acquire() throws InterruptedException {
        semaphore.acquire();  // 获取许可（满了就等待）
        synchronized (this) {
            for (int i = 0; i < connections.length; i++) {
                if (!used[i]) {
                    used[i] = true;
                    return connections[i];
                }
            }
        }
        return null;
    }

    public void release(String conn) {
        synchronized (this) {
            for (int i = 0; i < connections.length; i++) {
                if (connections[i].equals(conn)) {
                    used[i] = false;
                    break;
                }
            }
        }
        semaphore.release();  // 释放许可
    }

    // 演示：10个线程争抢 3 个连接
    public static void main(String[] args) {
        ConnectionPool pool = new ConnectionPool(3);
        for (int i = 0; i < 10; i++) {
            final int id = i;
            new Thread(() -> {
                try {
                    String conn = pool.acquire();
                    System.out.println("线程" + id + " 获取: " + conn);
                    Thread.sleep(1000); // 使用连接
                    pool.release(conn);
                    System.out.println("线程" + id + " 释放: " + conn);
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                }
            }).start();
        }
    }
}
```

---

## 7. CountDownLatch（倒计时门闩）

### 7.1 概述

等待 N 个线程完成后再继续执行。**一次性使用**，不可重置。

```
场景：主线程等待所有子任务完成后汇总结果

主线程：await() → 阻塞等待
线程1：countDown() → 计数-1
线程2：countDown() → 计数-1
线程3：countDown() → 计数-1 → 计数归零 → 主线程被唤醒
```

### 7.2 使用示例

```java
import java.util.concurrent.CountDownLatch;

public class CountDownLatchDemo {
    public static void main(String[] args) throws InterruptedException {
        int threadCount = 5;
        CountDownLatch latch = new CountDownLatch(threadCount);

        for (int i = 0; i < threadCount; i++) {
            final int taskId = i;
            new Thread(() -> {
                try {
                    System.out.println("任务" + taskId + " 开始执行...");
                    Thread.sleep((long) (Math.random() * 3000));
                    System.out.println("任务" + taskId + " ✅ 完成");
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                } finally {
                    latch.countDown();  // ⚠️ 必须在 finally 中减计数
                }
            }).start();
        }

        System.out.println("等待所有任务完成...");
        latch.await();  // 阻塞直到计数归零
        System.out.println("✅ 所有任务已完成，继续执行汇总逻辑");
    }
}
```

---

## 8. CyclicBarrier（循环栅栏）

### 8.1 概述

所有线程到达栅栏后一起继续执行。**可重复使用**（与 CountDownLatch 的关键区别）。

### 8.2 使用示例

```java
import java.util.concurrent.CyclicBarrier;

public class CyclicBarrierDemo {
    public static void main(String[] args) {
        int parties = 3;
        
        // 所有线程到齐后执行 barrierAction
        CyclicBarrier barrier = new CyclicBarrier(parties, () -> {
            System.out.println("🚀 所有选手准备完毕，比赛开始！");
        });

        String[] names = {"选手A", "选手B", "选手C"};
        for (String name : names) {
            new Thread(() -> {
                try {
                    System.out.println(name + " 正在准备...");
                    Thread.sleep((long) (Math.random() * 3000));
                    System.out.println(name + " ✅ 准备就绪，等待其他人...");
                    
                    barrier.await();  // 等待所有线程到齐
                    
                    System.out.println(name + " 🏃 开始跑步！");
                } catch (Exception e) {
                    Thread.currentThread().interrupt();
                }
            }).start();
        }
    }
}
```

### 8.3 CountDownLatch vs CyclicBarrier

```
┌────────────────────┬──────────────────────┬──────────────────────┐
│ 特性                │ CountDownLatch       │ CyclicBarrier        │
├────────────────────┼──────────────────────┼──────────────────────┤
│ 重用性              │ ❌ 一次性            │ ✅ 可循环使用         │
│ 等待对象            │ 主线程等待子线程      │ 所有线程互相等待       │
│ 计数方向            │ 递减到 0             │ 递增到 parties       │
│ 屏障动作            │ ❌ 无               │ ✅ barrierAction     │
│ 适用场景            │ 等待 N 个任务完成    │ N 个线程同步执行      │
└────────────────────┴──────────────────────┴──────────────────────┘
```

---

## 9. Phaser（阶段同步器）

### 9.1 概述

`Phaser` 是 JDK 7 引入的更灵活的同步器，结合了 `CountDownLatch` 和 `CyclicBarrier` 的功能：

- 支持动态注册/注销线程
- 支持多阶段同步
- 可重复使用

### 9.2 使用示例

```java
import java.util.concurrent.Phaser;

public class PhaserDemo {
    public static void main(String[] args) {
        Phaser phaser = new Phaser(3); // 3个参与者

        String[] names = {"任务A", "任务B", "任务C"};
        for (String name : names) {
            new Thread(() -> {
                // 阶段1
                System.out.println(name + " 阶段1 执行中...");
                phaser.arriveAndAwaitAdvance(); // 到达并等待
                System.out.println(name + " 阶段1 ✅ 完成");

                // 阶段2
                System.out.println(name + " 阶段2 执行中...");
                phaser.arriveAndAwaitAdvance();
                System.out.println(name + " 阶段2 ✅ 完成");

                // 到达后注销
                phaser.arriveAndDeregister();
                System.out.println(name + " 全部完成 ✅");
            }).start();
        }
    }
}
```

---

## 10. LockSupport（线程阻塞/唤醒工具）

### 10.1 概述

`LockSupport` 是最底层的线程阻塞/唤醒工具，`Thread.suspend()` 和 `resume()` 的替代品。它是 `ReentrantLock`、`Condition` 等的底层实现基础。

### 10.2 使用示例

```java
import java.util.concurrent.locks.LockSupport;

public class LockSupportDemo {
    public static void main(String[] args) throws InterruptedException {
        Thread worker = new Thread(() -> {
            System.out.println("工作线程: 开始工作...");
            LockSupport.park();  // 阻塞当前线程
            System.out.println("工作线程: 被唤醒，继续工作！");
        });

        worker.start();
        Thread.sleep(2000);
        
        System.out.println("主线程: 唤醒工作线程");
        LockSupport.unpark(worker);  // 唤醒指定线程
    }
}
```

### 10.3 特点

```
- park() / unpark(thread) 以线程为单位阻塞/唤醒
- 不需要在 synchronized 块中调用
- unpark 可以在 park 之前调用（许可机制）
- 不会抛出 InterruptedException
- 支持超时：parkNanos(), parkUntil()
```

---

## 11. 自旋锁（SpinLock）

### 11.1 概述

自旋锁是一种**忙等待**的锁，线程不会被挂起，而是不断循环检查锁是否可用。

### 11.2 手动实现

```java
import java.util.concurrent.atomic.AtomicReference;

public class SpinLock {
    private final AtomicReference<Thread> owner = new AtomicReference<>();

    public void lock() {
        Thread current = Thread.currentThread();
        // 自旋：CAS 循环尝试
        while (!owner.compareAndSet(null, current)) {
            // 忙等待（可以加入 Thread.onSpinWait() 提示 CPU）
            Thread.onSpinWait(); // JDK 9+
        }
    }

    public void unlock() {
        Thread current = Thread.currentThread();
        owner.compareAndSet(current, null);
    }

    // 使用示例
    public static void main(String[] args) {
        SpinLock spinLock = new SpinLock();
        int[] counter = {0};

        Thread[] threads = new Thread[10];
        for (int i = 0; i < 10; i++) {
            threads[i] = new Thread(() -> {
                for (int j = 0; j < 10000; j++) {
                    spinLock.lock();
                    try {
                        counter[0]++;
                    } finally {
                        spinLock.unlock();
                    }
                }
            });
            threads[i].start();
        }

        for (Thread t : threads) {
            try { t.join(); } catch (InterruptedException e) { e.printStackTrace(); }
        }
        System.out.println("结果: " + counter[0]); // 应该是 100000
    }
}
```

### 11.3 自旋锁 vs 阻塞锁

```
┌──────────────┬──────────────────────┬──────────────────────┐
│              │ 自旋锁               │ 阻塞锁（如synchronized）│
├──────────────┼──────────────────────┼──────────────────────┤
│ 等待方式      │ 忙等待（CPU 空转）    │ 线程挂起（让出 CPU）   │
│ 适用场景      │ 临界区极短、多核 CPU  │ 临界区较长            │
│ 优点          │ 无上下文切换开销      │ 不浪费 CPU           │
│ 缺点          │ 浪费 CPU             │ 上下文切换开销大      │
└──────────────┴──────────────────────┴──────────────────────┘
```

---

## 12. 公平锁 vs 非公平锁

```java
// 非公平锁（默认）：新来的线程可能直接插队
ReentrantLock unfairLock = new ReentrantLock();        // false
ReentrantLock unfairLock2 = new ReentrantLock(false);

// 公平锁：严格按照 FIFO 顺序获取锁
ReentrantLock fairLock = new ReentrantLock(true);
```

```
┌──────────────┬──────────────────────┬──────────────────────┐
│              │ 公平锁                │ 非公平锁              │
├──────────────┼──────────────────────┼──────────────────────┤
│ 获取顺序      │ FIFO（先到先得）      │ 可能插队              │
│ 吞吐量        │ 较低                  │ 较高 ⭐              │
│ 线程饥饿      │ 不会                  │ 可能                 │
│ 适用场景      │ 对公平性要求高的场景   │ 大多数场景           │
└──────────────┴──────────────────────┴──────────────────────┘

💡 synchronized 是非公平锁，且不可配置。
```

---

## 13. 乐观锁 vs 悲观锁

### 13.1 悲观锁

```java
// 悲观锁：假设一定会冲突，先加锁再操作
synchronized (obj) { ... }
lock.lock();
rwLock.writeLock().lock();
```

### 13.2 乐观锁（CAS）

```java
import java.util.concurrent.atomic.AtomicInteger;

// 乐观锁：假设不会冲突，操作时检查是否有冲突
AtomicInteger count = new AtomicInteger(0);

// CAS: Compare And Swap
// 如果当前值 == 预期值，则更新为新值
// 否则重试（自旋）
count.incrementAndGet();  // 底层用 CAS 实现，无锁

// 手动 CAS
int oldValue, newValue;
do {
    oldValue = count.get();
    newValue = oldValue + 1;
} while (!count.compareAndSet(oldValue, newValue));
```

```
┌──────────────┬──────────────────────┬──────────────────────┐
│              │ 悲观锁                │ 乐观锁（CAS）         │
├──────────────┼──────────────────────┼──────────────────────┤
│ 假设          │ 一定会冲突            │ 不会冲突              │
│ 实现方式      │ 加锁（synchronized）  │ CAS 原子操作          │
│ 适用场景      │ 写多读少、冲突频繁     │ 读多写少、冲突少       │
│ Java 实现     │ synchronized/Lock    │ Atomic* 类            │
└──────────────┴──────────────────────┴──────────────────────┘
```

### 13.3 CAS 的 ABA 问题

```java
// ABA 问题：
// 线程1 读到 A，准备改为 C
// 线程2 把 A 改为 B，又改回 A
// 线程1 CAS 发现还是 A，修改成功 → 但中间状态已经变了！

// 解决方案：使用版本号
import java.util.concurrent.atomic.AtomicStampedReference;

AtomicStampedReference<String> ref = 
    new AtomicStampedReference<>("A", 0); // 值 + 版本号

int[] stampHolder = new int[1];
String val = ref.get(stampHolder);  // 获取值和版本号
int stamp = stampHolder[0];

// CAS 时同时检查值和版本号
ref.compareAndSet("A", "C", stamp, stamp + 1);
```

---

## 14. 锁的分类体系总结

```
Java 锁
├── 按实现方式
│   ├── JVM 内置：synchronized
│   └── API 层面：ReentrantLock, ReadWriteLock, StampedLock
│
├── 按互斥性
│   ├── 互斥锁：synchronized, ReentrantLock
│   └── 共享锁：ReadWriteLock 的读锁, Semaphore
│
├── 按可重入性
│   ├── 可重入：synchronized, ReentrantLock
│   └── 不可重入：StampedLock, 自旋锁
│
├── 按公平性
│   ├── 公平锁：new ReentrantLock(true)
│   └── 非公平锁：synchronized, new ReentrantLock()
│
├── 按锁策略
│   ├── 悲观锁：synchronized, Lock
│   └── 乐观锁：CAS, Atomic*, StampedLock 乐观读
│
├── 按等待策略
│   ├── 阻塞锁：synchronized, ReentrantLock
│   └── 自旋锁：CAS 循环
│
└── 同步工具
    ├── CountDownLatch：等待 N 个任务完成（一次性）
    ├── CyclicBarrier：N 个线程同步执行（可循环）
    ├── Phaser：多阶段同步（最灵活）
    ├── Semaphore：限制并发数
    └── LockSupport：最底层的 park/unpark
```

---

## 15. 最佳实践与选型指南

### 15.1 选型决策树

```
需要锁吗？
├── 不需要 → 用 Atomic* 类（CAS）
├── 需要
│   ├── 简单同步 → synchronized ⭐
│   ├── 需要公平锁/可中断/超时 → ReentrantLock
│   ├── 读多写少 → ReentrantReadWriteLock / StampedLock
│   ├── 限制并发数 → Semaphore
│   ├── 等待多个任务完成 → CountDownLatch
│   ├── 多线程同步执行 → CyclicBarrier
│   └── 多阶段同步 → Phaser
```

### 15.2 黄金法则

```java
// ✅ 法则1：始终在 finally 中释放锁
lock.lock();
try {
    // 临界区
} finally {
    lock.unlock();
}

// ✅ 法则2：减小锁的粒度
// ❌ 差
synchronized(this) {
    prepare();     // 不需要锁的操作
    write();       // 需要锁的操作
    cleanup();     // 不需要锁的操作
}
// ✅ 好
prepare();
synchronized(this) {
    write();
}
cleanup();

// ✅ 法则3：优先用 synchronized（简单场景）
// JVM 已经做了大量优化（偏向锁、轻量级锁、锁消除、锁粗化）

// ✅ 法则4：避免嵌套锁（防止死锁）
// 如果必须嵌套，确保所有线程按相同顺序获取锁

// ✅ 法则5：用 tryLock + timeout 防止死锁
if (lock.tryLock(5, TimeUnit.SECONDS)) {
    try { ... } finally { lock.unlock(); }
} else {
    // 超时处理
}
```

### 15.3 Agent 项目中的锁选型

```
┌──────────────────────────┬─────────────────────┐
│ 场景                      │ 推荐方案             │
├──────────────────────────┼─────────────────────┤
│ 共享记忆读写保护           │ ReentrantReadWriteLock│
│ API 并发限速              │ Semaphore            │
│ 系统初始化/优雅关闭        │ CountDownLatch/Event │
│ 多 Agent 任务同步          │ CyclicBarrier        │
│ 配置热更新                │ StampedLock          │
│ 简单的线程安全操作          │ synchronized         │
│ 高并发计数器              │ AtomicInteger        │
└──────────────────────────┴─────────────────────┘
```

---

## 附录：常见面试题

### Q1: synchronized 和 ReentrantLock 的区别？
> synchronized 是 JVM 关键字，自动释放，只有非公平锁；ReentrantLock 是 API 层面，手动释放，支持公平锁、可中断、超时、多条件变量。

### Q2: synchronized 锁升级过程？
> 无锁 → 偏向锁（单线程）→ 轻量级锁（CAS 自旋）→ 重量级锁（OS 互斥量）。锁只能升级不能降级。

### Q3: ReentrantLock 的实现原理？
> 基于 AQS（AbstractQueuedSynchronizer），通过 CAS 操作 state 变量 + FIFO 等待队列实现。

### Q4: ReadWriteLock 的读锁能升级为写锁吗？
> 不能。会导致死锁。需要先释放读锁，再获取写锁。

### Q5: CountDownLatch 和 CyclicBarrier 的区别？
> CountDownLatch 是一次性的，主线程等待子线程；CyclicBarrier 可循环使用，所有线程互相等待。

### Q6: 什么是 CAS？有什么问题？
> Compare And Swap，无锁原子操作。问题：ABA 问题（用 AtomicStampedReference 解决）、自旋消耗 CPU、只能保证一个变量的原子操作。

### Q7: 什么是 AQS？
> AbstractQueuedSynchronizer，Java 并发包的基石。ReentrantLock、Semaphore、CountDownLatch 等都基于它实现。核心：volatile state + FIFO 双向队列。

---

> 📅 文档创建时间：2026-05-15
> 📖 参考：《Java 并发编程的艺术》、《Java 并发编程实战》、JDK 源码