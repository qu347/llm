import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.*;
import java.util.HashMap;
import java.util.Map;

/**
 * Java 多线程编程完全指南 - 代码示例集
 * 包含：线程创建、线程池、锁、并发集合、CompletableFuture、虚拟线程等
 */
public class JavaThreadingGuide {

    // ==================== 1. 创建线程的方式 ====================

    static void createThreadDemo() throws Exception {
        System.out.println("=== 1. 创建线程的方式 ===");

        // 方式1：继承 Thread
        System.out.println("--- 继承 Thread ---");
        class MyThread extends Thread {
            @Override
            public void run() {
                System.out.println("MyThread: " + getName());
            }
        }
        new MyThread().start();

        // 方式2：实现 Runnable
        System.out.println("--- 实现 Runnable ---");
        Runnable myRunnable = () -> System.out.println("Runnable: " + Thread.currentThread().getName());
        new Thread(myRunnable).start();

        // 方式3：实现 Callable + FutureTask（有返回值）
        System.out.println("--- Callable + FutureTask ---");
        Callable<String> callable = () -> {
            Thread.sleep(500);
            return "Callable 返回值";
        };
        FutureTask<String> futureTask = new FutureTask<>(callable);
        new Thread(futureTask).start();
        System.out.println("Callable 结果: " + futureTask.get());

        // 方式4：线程池
        System.out.println("--- 线程池 ---");
        ExecutorService pool = Executors.newFixedThreadPool(2);
        Future<String> future = pool.submit(() -> "线程池返回值");
        System.out.println("线程池结果: " + future.get());
        pool.shutdown();

        Thread.sleep(500);
    }

    // ==================== 2. 线程生命周期 ====================

    static void threadLifecycleDemo() throws InterruptedException {
        System.out.println("=== 2. 线程生命周期 ===");
        System.out.println("NEW → RUNNABLE → (BLOCKED / WAITING / TIMED_WAITING) → TERMINATED");

        Thread thread = new Thread(() -> {
            System.out.println("线程状态(RUNNABLE): " + Thread.currentThread().getState());
            try {
                Thread.sleep(1000);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        });

        System.out.println("线程状态(NEW): " + thread.getState());
        thread.start();
        System.out.println("线程状态(STARTED): " + thread.getState());
        Thread.sleep(500);
        System.out.println("线程状态(SLEEPING): " + thread.getState());
        thread.join();
        System.out.println("线程状态(TERMINATED): " + thread.getState());
    }

    // ==================== 3. 线程池 ====================

    static void threadPoolDemo() throws Exception {
        System.out.println("=== 3. 线程池 ===");

        System.out.println("--- ThreadPoolExecutor 7个核心参数 ---");
        System.out.println("corePoolSize, maximumPoolSize, keepAliveTime, unit, workQueue, threadFactory, handler");

        // 推荐手动创建线程池（阿里规范）
        ThreadPoolExecutor pool = new ThreadPoolExecutor(
            2,                          // 核心线程数
            5,                          // 最大线程数
            60, TimeUnit.SECONDS,       // 非核心线程空闲存活时间
            new ArrayBlockingQueue<>(10), // 工作队列（有界）
            Executors.defaultThreadFactory(),
            new ThreadPoolExecutor.CallerRunsPolicy()  // 拒绝策略
        );

        System.out.println("--- execute 提交 Runnable ---");
        pool.execute(() -> {
            System.out.println("execute: " + Thread.currentThread().getName());
        });

        System.out.println("--- submit 提交 Callable ---");
        Future<String> future = pool.submit(() -> {
            return "submit 结果: " + Thread.currentThread().getName();
        });
        System.out.println(future.get());

        System.out.println("\n--- 4种拒绝策略 ---");
        System.out.println("AbortPolicy:        抛异常（默认）");
        System.out.println("CallerRunsPolicy:   调用者执行");
        System.out.println("DiscardPolicy:      静默丢弃");
        System.out.println("DiscardOldestPolicy: 丢弃最老任务");

        System.out.println("\n--- 常见线程池（不推荐使用 Executors 创建）---");
        System.out.println("FixedThreadPool:    固定线程数，LinkedBlockingQueue（无界！可能OOM）");
        System.out.println("SingleThread:       单线程");
        System.out.println("CachedThreadPool:   缓存线程池，SynchronousQueue");
        System.out.println("ScheduledThreadPool: 定时任务");

        pool.shutdown();
        pool.awaitTermination(5, TimeUnit.SECONDS);
    }

    // ==================== 4. synchronized 三种用法 ====================

    private int count = 0;
    private static int staticCount = 0;
    private final Object lockObj = new Object();

    public synchronized void instanceMethod() {
        count++;
    }

    public static synchronized void staticMethod() {
        staticCount++;
    }

    public void syncBlock() {
        synchronized (lockObj) {
            count++;
        }
    }

    static void synchronizedDemo() throws InterruptedException {
        System.out.println("=== 4. synchronized 三种用法 ===");
        JavaThreadingGuide guide = new JavaThreadingGuide();

        Thread[] threads = new Thread[10];
        for (int i = 0; i < 10; i++) {
            threads[i] = new Thread(() -> {
                for (int j = 0; j < 10000; j++) {
                    guide.instanceMethod();
                }
            });
            threads[i].start();
        }
        for (Thread t : threads) t.join();
        System.out.println("synchronized 结果: " + guide.count);
    }

    // ==================== 5. volatile ====================

    static volatile boolean running = true;

    static void volatileDemo() throws InterruptedException {
        System.out.println("=== 5. volatile ===");
        System.out.println("保证可见性 + 禁止指令重排，不保证原子性");

        Thread worker = new Thread(() -> {
            int c = 0;
            while (running) {
                c++;
            }
            System.out.println("volatile 停止，count = " + c);
        });
        worker.start();
        Thread.sleep(100);
        running = false;
        worker.join();

        // 使用 AtomicInteger 替代 volatile 保证原子性
        System.out.println("--- AtomicInteger 保证原子性 ---");
        AtomicInteger atomicCounter = new AtomicInteger(0);
        Thread[] threads = new Thread[10];
        for (int i = 0; i < 10; i++) {
            threads[i] = new Thread(() -> {
                for (int j = 0; j < 10000; j++) {
                    atomicCounter.incrementAndGet();
                }
            });
            threads[i].start();
        }
        for (Thread t : threads) t.join();
        System.out.println("AtomicInteger 结果: " + atomicCounter.get());
    }

    // ==================== 6. CAS ====================

    static void casDemo() {
        System.out.println("=== 6. CAS ===");
        System.out.println("Compare And Swap，无锁原子操作");
        System.out.println("硬件级别的原子指令，由 Unsafe 类调用");
        System.out.println("ABA 问题 → 解决: AtomicStampedReference（加版本号）");
        System.out.println("自旋问题 → 解决: LongAdder（分段合并）");
        System.out.println("单变量限制 → 解决: 锁");

        AtomicInteger value = new AtomicInteger(0);
        boolean success = value.compareAndSet(0, 1);
        System.out.println("CAS(0→1): " + success + ", 当前值: " + value.get());
        success = value.compareAndSet(0, 2);
        System.out.println("CAS(0→2): " + success + ", 当前值: " + value.get());
    }

    // ==================== 7. ReentrantLock ====================

    static void reentrantLockDemo() throws Exception {
        System.out.println("=== 7. ReentrantLock ===");

        // 基本用法
        ReentrantLock lock = new ReentrantLock();
        int[] count = {0};
        Thread[] threads = new Thread[10];
        for (int i = 0; i < 10; i++) {
            threads[i] = new Thread(() -> {
                for (int j = 0; j < 10000; j++) {
                    lock.lock();
                    try {
                        count[0]++;
                    } finally {
                        lock.unlock();
                    }
                }
            });
            threads[i].start();
        }
        for (Thread t : threads) t.join();
        System.out.println("ReentrantLock 结果: " + count[0]);

        // tryLock
        System.out.println("--- tryLock 避免死锁 ---");
        ReentrantLock lock1 = new ReentrantLock();
        ReentrantLock lock2 = new ReentrantLock();
        boolean got1 = lock1.tryLock(5, TimeUnit.SECONDS);
        if (got1) {
            try {
                boolean got2 = lock2.tryLock(5, TimeUnit.SECONDS);
                if (got2) {
                    try {
                        System.out.println("成功获取两把锁");
                    } finally {
                        lock2.unlock();
                    }
                }
            } finally {
                lock1.unlock();
            }
        }

        // lockInterruptibly
        System.out.println("--- lockInterruptibly 可中断等待 ---");
        ReentrantLock interruptLock = new ReentrantLock();
        Thread holder = new Thread(() -> {
            interruptLock.lock();
            try {
                System.out.println("持有锁，睡眠3秒");
                Thread.sleep(3000);
            } catch (InterruptedException e) {
                System.out.println("被中断");
            } finally {
                interruptLock.unlock();
            }
        });
        Thread waiter = new Thread(() -> {
            try {
                interruptLock.lockInterruptibly();
                try {
                    System.out.println("获取到锁");
                } finally {
                    interruptLock.unlock();
                }
            } catch (InterruptedException e) {
                System.out.println("等待锁时被中断");
            }
        });
        holder.start();
        Thread.sleep(100);
        waiter.start();
        Thread.sleep(500);
        waiter.interrupt();
        holder.join();
        waiter.join();
    }

    // ==================== 8. ReadWriteLock ====================

    static void readWriteLockDemo() throws InterruptedException {
        System.out.println("=== 8. ReadWriteLock 读写锁 ===");

        Map<String, Object> cache = new HashMap<>();
        ReadWriteLock rwLock = new ReentrantReadWriteLock();
        Lock rLock = rwLock.readLock();
        Lock wLock = rwLock.writeLock();

        // 模拟缓存读写
        for (int i = 0; i < 3; i++) {
            // 写
            wLock.lock();
            try {
                if (cache.get("key") == null) {
                    Object value = "DB_VALUE";
                    cache.put("key", value);
                    System.out.println("写入缓存: " + value);
                }
            } finally {
                wLock.unlock();
            }
            // 读
            rLock.lock();
            try {
                System.out.println("读取: " + cache.get("key"));
            } finally {
                rLock.unlock();
            }
        }
    }

    // ==================== 9. StampedLock ====================

    static void stampedLockDemo() {
        System.out.println("=== 9. StampedLock ===");
        System.out.println("JDK 8 引入，三种模式：写锁、悲观读锁、乐观读");
        System.out.println("乐观读不加锁，通过 validate 检查是否被修改");

        StampedLock sl = new StampedLock();
        int[] x = {1}, y = {2};

        // 乐观读
        long stamp = sl.tryOptimisticRead();
        int curX = x[0], curY = y[0];
        if (!sl.validate(stamp)) {
            stamp = sl.readLock();
            try {
                curX = x[0];
                curY = y[0];
            } finally {
                sl.unlockRead(stamp);
            }
        }
        System.out.println("乐观读: x=" + curX + ", y=" + curY);
    }

    // ==================== 10. Condition ====================

    // 有界缓冲区
    static class BoundedBuffer<T> {
        private final Object[] items;
        private int head, tail, count;
        private final ReentrantLock lock = new ReentrantLock();
        private final Condition notEmpty = lock.newCondition();
        private final Condition notFull = lock.newCondition();

        BoundedBuffer(int capacity) {
            items = new Object[capacity];
        }

        public void put(T x) throws InterruptedException {
            lock.lock();
            try {
                while (count == items.length) {
                    notFull.await();
                }
                items[tail] = x;
                if (++tail == items.length) tail = 0;
                count++;
                notEmpty.signal();
            } finally {
                lock.unlock();
            }
        }

        @SuppressWarnings("unchecked")
        public T take() throws InterruptedException {
            lock.lock();
            try {
                while (count == 0) {
                    notEmpty.await();
                }
                T x = (T) items[head];
                items[head] = null;
                if (++head == items.length) head = 0;
                count--;
                notFull.signal();
                return x;
            } finally {
                lock.unlock();
            }
        }
    }

    static void conditionDemo() throws InterruptedException {
        System.out.println("=== 10. Condition 条件变量 ===");

        // 生产者-消费者
        BoundedBuffer<Integer> buffer = new BoundedBuffer<>(5);

        Thread producer = new Thread(() -> {
            try {
                for (int i = 0; i < 10; i++) {
                    buffer.put(i);
                    System.out.println("生产: " + i);
                    Thread.sleep(100);
                }
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        });

        Thread consumer = new Thread(() -> {
            try {
                for (int i = 0; i < 10; i++) {
                    int val = buffer.take();
                    System.out.println("消费: " + val);
                    Thread.sleep(200);
                }
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        });

        producer.start();
        consumer.start();
        producer.join();
        consumer.join();
    }

    // ==================== 11. ThreadLocal ====================

    static void threadLocalDemo() throws InterruptedException {
        System.out.println("=== 11. ThreadLocal ===");

        ThreadLocal<java.text.SimpleDateFormat> formatter = ThreadLocal.withInitial(
            () -> new java.text.SimpleDateFormat("yyyy-MM-dd HH:mm:ss")
        );

        Thread t1 = new Thread(() -> {
            System.out.println("线程1: " + formatter.get().format(new java.util.Date()));
            formatter.remove(); // 避免内存泄漏
        });
        Thread t2 = new Thread(() -> {
            System.out.println("线程2: " + formatter.get().format(new java.util.Date()));
            formatter.remove();
        });
        t1.start(); t2.start();
        t1.join(); t2.join();

        System.out.println("ThreadLocal 用完必须 remove()，否则线程池场景会内存泄漏");
    }

    // ==================== 12. CAS 原理 ====================

    static void casPrincipleDemo() {
        System.out.println("=== 12. CAS 原理 ===");
        System.out.println("Compare And Swap，比较并交换");
        System.out.println("三个值：V（内存值）、E（期望值）、N（新值）");
        System.out.println("if V == E then V = N，否则重试");
        System.out.println("ABA 问题 → AtomicStampedReference（加版本号）");
        System.out.println("自旋问题 → LongAdder（分段合并）");
        System.out.println("单变量限制 → 锁");

        // AtomicStampedReference 解决 ABA
        AtomicStampedReference<Integer> ref = new AtomicStampedReference<>(1, 0);
        int stamp = ref.getStamp();
        System.out.println("初始值: " + ref.getReference() + ", 版本: " + stamp);

        boolean success = ref.compareAndSet(1, 2, stamp, stamp + 1);
        System.out.println("CAS(1→2): " + success + ", 值: " + ref.getReference() + ", 版本: " + ref.getStamp());

        // ABA 场景
        success = ref.compareAndSet(2, 1, ref.getStamp(), ref.getStamp() + 1);
        System.out.println("CAS(2→1 模拟ABA): " + success + ", 值: " + ref.getReference() + ", 版本: " + ref.getStamp());

        // 旧版本号检测到 ABA
        success = ref.compareAndSet(1, 3, stamp, stamp + 1);
        System.out.println("用旧版本号CAS: " + success + " (检测到ABA)");
    }

    // ==================== 13. 原子类 ====================

    static void atomicDemo() throws InterruptedException {
        System.out.println("=== 13. 原子类 ===");

        AtomicInteger count = new AtomicInteger(0);
        System.out.println("incrementAndGet(): " + count.incrementAndGet());
        System.out.println("getAndIncrement(): " + count.getAndIncrement());
        System.out.println("addAndGet(5): " + count.addAndGet(5));
        System.out.println("compareAndSet(6, 10): " + count.compareAndSet(6, 10));
        System.out.println("updateAndGet(x -> x * 2): " + count.updateAndGet(x -> x * 2));

        // LongAdder
        System.out.println("--- LongAdder vs AtomicLong ---");
        LongAdder adder = new LongAdder();
        adder.increment();
        adder.add(5);
        System.out.println("LongAdder sum: " + adder.sum());
    }

    // ==================== 14. 阻塞队列 ====================

    static class Task {
        private final String name;
        Task(String name) { this.name = name; }
        @Override public String toString() { return name; }
    }

    static void blockingQueueDemo() throws InterruptedException {
        System.out.println("=== 14. 阻塞队列 ===");

        System.out.println("--- 核心方法 ---");
        System.out.println("put(): 阻塞等待（满了就等）");
        System.out.println("offer(): 非阻塞（满了返回 false）");
        System.out.println("take(): 阻塞等待（空了就等）");
        System.out.println("poll(): 非阻塞（空了返回 null）");

        // 生产者-消费者
        System.out.println("--- 生产者-消费者模式 ---");
        BlockingQueue<Task> queue = new ArrayBlockingQueue<>(10);

        Thread producer = new Thread(() -> {
            try {
                for (int i = 0; i < 5; i++) {
                    Task task = new Task("task-" + i);
                    queue.put(task);
                    System.out.println("生产: " + task);
                }
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        });

        Thread consumer = new Thread(() -> {
            try {
                for (int i = 0; i < 5; i++) {
                    Task task = queue.take();
                    System.out.println("消费: " + task);
                }
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        });

        producer.start();
        consumer.start();
        producer.join();
        consumer.join();
    }

    // ==================== 15. 并发集合 ====================

    static void concurrentCollectionDemo() throws InterruptedException {
        System.out.println("=== 15. 并发集合 ===");

        // ConcurrentHashMap
        System.out.println("--- ConcurrentHashMap ---");
        ConcurrentHashMap<String, Integer> map = new ConcurrentHashMap<>();
        map.put("key", 1);
        map.get("key");
        map.putIfAbsent("key", 2);
        map.computeIfAbsent("newKey", k -> 42);
        System.out.println("ConcurrentHashMap: " + map);

        // CopyOnWriteArrayList
        System.out.println("--- CopyOnWriteArrayList（读多写少）---");
        CopyOnWriteArrayList<String> cowList = new CopyOnWriteArrayList<>();
        cowList.add("A");
        cowList.add("B");
        System.out.println("CopyOnWriteArrayList: " + cowList);

        // ConcurrentHashMap 多线程测试
        System.out.println("--- ConcurrentHashMap 多线程测试 ---");
        ConcurrentHashMap<String, Integer> concurrentMap = new ConcurrentHashMap<>();
        Thread[] threads = new Thread[10];
        for (int i = 0; i < 10; i++) {
            threads[i] = new Thread(() -> {
                for (int j = 0; j < 1000; j++) {
                    concurrentMap.merge("count", 1, Integer::sum);
                }
            });
            threads[i].start();
        }
        for (Thread t : threads) t.join();
        System.out.println("ConcurrentHashMap count: " + concurrentMap.get("count"));
    }

    // ==================== 16. CompletableFuture ====================

    static void completableFutureDemo() throws Exception {
        System.out.println("=== 16. CompletableFuture ===");

        // 基本用法
        System.out.println("--- 基本异步 ---");
        CompletableFuture<String> future = CompletableFuture.supplyAsync(() -> {
            try { Thread.sleep(500); } catch (Exception e) {}
            return "异步结果";
        });
        System.out.println("结果: " + future.get());

        // 链式调用
        System.out.println("--- 链式调用 ---");
        String result = CompletableFuture.supplyAsync(() -> "Hello")
            .thenApply(s -> s + " World")
            .thenApply(String::toUpperCase)
            .get();
        System.out.println("链式结果: " + result);

        // 多任务组合
        System.out.println("--- thenCombine 合并结果 ---");
        CompletableFuture<String> f1 = CompletableFuture.supplyAsync(() -> "Hello");
        CompletableFuture<String> f2 = CompletableFuture.supplyAsync(() -> "World");
        String combined = f1.thenCombine(f2, (a, b) -> a + " " + b).get();
        System.out.println("合并结果: " + combined);

        // allOf 等待所有
        System.out.println("--- allOf 等待所有任务 ---");
        CompletableFuture<Void> all = CompletableFuture.allOf(
            CompletableFuture.runAsync(() -> {
                try { Thread.sleep(300); } catch (Exception e) {}
                System.out.println("任务1完成");
            }),
            CompletableFuture.runAsync(() -> {
                try { Thread.sleep(200); } catch (Exception e) {}
                System.out.println("任务2完成");
            }),
            CompletableFuture.runAsync(() -> {
                try { Thread.sleep(100); } catch (Exception e) {}
                System.out.println("任务3完成");
            })
        );
        all.join();
        System.out.println("所有任务完成");

        // 异常处理
        System.out.println("--- 异常处理 ---");
        String errorResult = CompletableFuture.supplyAsync(() -> {
            if (true) throw new RuntimeException("出错了");
            return "success";
        }).exceptionally(ex -> {
            System.out.println("异常: " + ex.getMessage());
            return "默认值";
        }).get();
        System.out.println("异常处理结果: " + errorResult);
    }

    // ==================== 17. 虚拟线程 ====================

    static void virtualThreadDemo() throws Exception {
        System.out.println("=== 17. 虚拟线程（JDK 21+）===");
        System.out.println("当前 JDK 版本: " + System.getProperty("java.version"));

        // 使用反射检测是否支持虚拟线程（需要 JDK 21+）
        try {
            Class<?> threadClass = Thread.class;
            threadClass.getMethod("ofVirtual");
            System.out.println("支持虚拟线程！正在运行示例...");

            // 通过反射调用 Thread.ofVirtual().start(runnable)
            Object builder = threadClass.getMethod("ofVirtual").invoke(null);
            Class<?> builderClass = builder.getClass();

            // 创建并启动虚拟线程
            Object vt = builderClass.getMethod("start", Runnable.class).invoke(builder, (Runnable) () -> {
                System.out.println("虚拟线程: " + Thread.currentThread());
            });
            ((Thread) vt).join();

            // 10000个虚拟线程
            System.out.println("--- 创建10000个虚拟线程 ---");
            long start = System.currentTimeMillis();
            CountDownLatch latch = new CountDownLatch(10000);
            for (int i = 0; i < 10000; i++) {
                builderClass.getMethod("start", Runnable.class).invoke(builder, (Runnable) () -> {
                    latch.countDown();
                });
            }
            latch.await();
            long elapsed = System.currentTimeMillis() - start;
            System.out.println("10000个虚拟线程耗时: " + elapsed + "ms");

            // 虚拟线程执行器
            System.out.println("--- 虚拟线程执行器 ---");
            ExecutorService executor = (ExecutorService) Executors.class
                .getMethod("newVirtualThreadPerTaskExecutor").invoke(null);
            for (int i = 0; i < 5; i++) {
                final int id = i;
                executor.submit(() -> {
                    System.out.println("虚拟线程任务 " + id + ": " + Thread.currentThread());
                });
            }
            executor.shutdown();
            executor.awaitTermination(5, TimeUnit.SECONDS);
        } catch (NoSuchMethodException e) {
            System.out.println("当前 JDK 不支持虚拟线程（需要 JDK 21+）");
            System.out.println("以下是虚拟线程的代码示例（仅供参考）：");
            System.out.println();
            System.out.println("  // 创建虚拟线程");
            System.out.println("  Thread vt = Thread.ofVirtual().name(\"vt\").start(() -> {");
            System.out.println("      System.out.println(\"Hello from virtual thread\");");
            System.out.println("  });");
            System.out.println();
            System.out.println("  // 虚拟线程执行器");
            System.out.println("  ExecutorService executor = Executors.newVirtualThreadPerTaskExecutor();");
            System.out.println("  executor.submit(() -> doWork());");
        }

        System.out.println();
        System.out.println("虚拟线程 vs 平台线程:");
        System.out.println("  虚拟线程: JVM管理，轻量级，可创建数百万");
        System.out.println("  平台线程: 1:1映射OS线程，开销大");
    }

    // ==================== 18. 死锁 ====================

    static void deadlockDemo() {
        System.out.println("=== 18. 死锁示例 ===");
        System.out.println("（此示例会死锁，取消注释可体验）");

        Object dLockA = new Object();
        Object dLockB = new Object();

        Thread t1 = new Thread(() -> {
            synchronized (dLockA) {
                System.out.println("线程1: 持有A，等待B");
                try { Thread.sleep(100); } catch (Exception e) {}
                synchronized (dLockB) {
                    System.out.println("线程1: 持有A和B");
                }
            }
        });

        Thread t2 = new Thread(() -> {
            synchronized (dLockB) {
                System.out.println("线程2: 持有B，等待A");
                try { Thread.sleep(100); } catch (Exception e) {}
                synchronized (dLockA) {
                    System.out.println("线程2: 持有B和A");
                }
            }
        });

        // t1.start(); t2.start(); // 取消注释可体验死锁
        System.out.println("死锁示例代码已准备（未启动，避免卡住）");
    }

    // ==================== 19. LockSupport ====================

    static void lockSupportDemo() throws InterruptedException {
        System.out.println("=== 19. LockSupport ===");
        System.out.println("比 wait/notify 更灵活，不需要在 synchronized 块中使用");

        Thread t = new Thread(() -> {
            System.out.println("子线程: 准备阻塞");
            LockSupport.park();
            System.out.println("子线程: 被唤醒");
        });
        t.start();
        Thread.sleep(500);
        System.out.println("主线程: 唤醒子线程");
        LockSupport.unpark(t);
        t.join();
    }

    // ==================== Main ====================

    public static void main(String[] args) throws Exception {
        System.out.println("========================================");
        System.out.println("   Java 多线程编程完全指南 - 代码示例");
        System.out.println("========================================\n");

        createThreadDemo();
        System.out.println();

        threadLifecycleDemo();
        System.out.println();

        threadPoolDemo();
        System.out.println();

        synchronizedDemo();
        System.out.println();

        System.out.println("--- volatile 说明 ---");
        System.out.println("volatile 保证可见性 + 禁止指令重排，不保证原子性");
        System.out.println("适用场景：状态标志、DCL 单例");
        System.out.println();

        casDemo();
        System.out.println();

        reentrantLockDemo();
        System.out.println();

        readWriteLockDemo();
        System.out.println();

        stampedLockDemo();
        System.out.println();

        conditionDemo();
        System.out.println();

        threadLocalDemo();
        System.out.println();

        casPrincipleDemo();
        System.out.println();

        atomicDemo();
        System.out.println();

        blockingQueueDemo();
        System.out.println();

        concurrentCollectionDemo();
        System.out.println();

        completableFutureDemo();
        System.out.println();

        lockSupportDemo();
        System.out.println();

        deadlockDemo();
        System.out.println();

        virtualThreadDemo();
        System.out.println();

        System.out.println("所有示例执行完毕！");
    }
}