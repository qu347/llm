import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.*;

/**
 * Java 锁机制详解 - 代码示例集
 * 包含：synchronized、ReentrantLock、ReadWriteLock、StampedLock、Condition、信号量等
 */
public class JavaLocksGuide {

    // ==================== 1. synchronized 基础 ====================

    private int count = 0;
    private static int staticCount = 0;
    private final Object lock = new Object();

    // 实例方法锁（锁 this）
    public synchronized void increment() {
        count++;
    }

    // 静态方法锁（锁 Class 对象）
    public static synchronized void staticIncrement() {
        staticCount++;
    }

    // 同步代码块（锁任意对象）
    public void blockIncrement() {
        synchronized (lock) {
            count++;
        }
    }

    // ==================== 2. 死锁示例 ====================

    static final Object lockA = new Object();
    static final Object lockB = new Object();

    static void deadlockDemo() {
        System.out.println("=== 死锁示例 ===");
        Thread t1 = new Thread(() -> {
            synchronized (lockA) {
                System.out.println("线程1: 持有A，等待B");
                try { Thread.sleep(100); } catch (Exception e) {}
                synchronized (lockB) {
                    System.out.println("线程1: 持有A和B");
                }
            }
        });
        Thread t2 = new Thread(() -> {
            synchronized (lockB) {
                System.out.println("线程2: 持有B，等待A");
                try { Thread.sleep(100); } catch (Exception e) {}
                synchronized (lockA) {
                    System.out.println("线程2: 持有B和A");
                }
            }
        });
        t1.start();
        t2.start();
        // 注意：此示例会死锁，实际运行会卡住
    }

    // ==================== 3. ReentrantLock 示例 ====================

    static void reentrantLockDemo() throws InterruptedException {
        System.out.println("=== ReentrantLock 基本用法 ===");
        ReentrantLock lock = new ReentrantLock();
        int[] count = {0};

        Runnable task = () -> {
            for (int i = 0; i < 10000; i++) {
                lock.lock();
                try {
                    count[0]++;
                } finally {
                    lock.unlock();
                }
            }
        };

        Thread t1 = new Thread(task);
        Thread t2 = new Thread(task);
        t1.start(); t2.start();
        t1.join(); t2.join();
        System.out.println("ReentrantLock 计数结果: " + count[0]);

        // 公平锁
        System.out.println("=== 公平锁 vs 非公平锁 ===");
        ReentrantLock fairLock = new ReentrantLock(true); // 公平锁
        System.out.println("公平锁: new ReentrantLock(true)");
        System.out.println("非公平锁: new ReentrantLock(false) 或 new ReentrantLock()");

        // tryLock 示例
        System.out.println("=== tryLock 避免死锁 ===");
        ReentrantLock lock1 = new ReentrantLock();
        ReentrantLock lock2 = new ReentrantLock();
        boolean gotLock1 = lock1.tryLock(5, TimeUnit.SECONDS);
        if (gotLock1) {
            try {
                boolean gotLock2 = lock2.tryLock(5, TimeUnit.SECONDS);
                if (gotLock2) {
                    try {
                        System.out.println("成功获取两把锁");
                    } finally {
                        lock2.unlock();
                    }
                } else {
                    System.out.println("获取 lock2 超时，释放 lock1");
                }
            } finally {
                lock1.unlock();
            }
        }

        // 锁中断
        System.out.println("=== lockInterruptibly ===");
        ReentrantLock interruptLock = new ReentrantLock();
        Thread holder = new Thread(() -> {
            interruptLock.lock();
            try {
                System.out.println("持有锁，睡眠5秒...");
                Thread.sleep(5000);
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
                System.out.println("等待锁时被中断，避免死锁");
            }
        });
        holder.start();
        Thread.sleep(100);
        waiter.start();
        Thread.sleep(1000);
        waiter.interrupt();
        holder.join();
        waiter.join();
    }

    // ==================== 4. synchronized vs ReentrantLock 对比 ====================

    static void syncVsLockDemo() throws InterruptedException {
        System.out.println("=== synchronized vs ReentrantLock 性能对比 ===");

        // synchronized
        Object syncLock = new Object();
        int[] syncCount = {0};
        long start = System.currentTimeMillis();
        Thread[] threads = new Thread[10];
        for (int i = 0; i < 10; i++) {
            threads[i] = new Thread(() -> {
                for (int j = 0; j < 100000; j++) {
                    synchronized (syncLock) {
                        syncCount[0]++;
                    }
                }
            });
            threads[i].start();
        }
        for (Thread t : threads) t.join();
        long syncTime = System.currentTimeMillis() - start;
        System.out.println("synchronized 结果: " + syncCount[0] + ", 耗时: " + syncTime + "ms");

        // ReentrantLock
        ReentrantLock rLock = new ReentrantLock();
        int[] lockCount = {0};
        start = System.currentTimeMillis();
        for (int i = 0; i < 10; i++) {
            threads[i] = new Thread(() -> {
                for (int j = 0; j < 100000; j++) {
                    rLock.lock();
                    try {
                        lockCount[0]++;
                    } finally {
                        rLock.unlock();
                    }
                }
            });
            threads[i].start();
        }
        for (Thread t : threads) t.join();
        long lockTime = System.currentTimeMillis() - start;
        System.out.println("ReentrantLock 结果: " + lockCount[0] + ", 耗时: " + lockTime + "ms");
    }

    // ==================== 5. ReadWriteLock 读写锁 ====================

    static void readWriteLockDemo() throws InterruptedException {
        System.out.println("=== ReadWriteLock 读写锁 ===");
        ReadWriteLock rwLock = new ReentrantReadWriteLock();
        Lock readLock = rwLock.readLock();
        Lock writeLock = rwLock.writeLock();
        int[] sharedData = {0};

        // 10个读线程
        Thread[] readers = new Thread[10];
        for (int i = 0; i < 10; i++) {
            readers[i] = new Thread(() -> {
                readLock.lock();
                try {
                    Thread.sleep(100);
                    System.out.println(Thread.currentThread().getName() + " 读取: " + sharedData[0]);
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                } finally {
                    readLock.unlock();
                }
            }, "读线程-" + i);
        }

        // 2个写线程
        Thread[] writers = new Thread[2];
        for (int i = 0; i < 2; i++) {
            final int val = i;
            writers[i] = new Thread(() -> {
                writeLock.lock();
                try {
                    sharedData[0] = val;
                    System.out.println(Thread.currentThread().getName() + " 写入: " + val);
                    Thread.sleep(200);
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                } finally {
                    writeLock.unlock();
                }
            }, "写线程-" + i);
        }

        for (Thread t : readers) t.start();
        for (Thread t : writers) t.start();
        for (Thread t : readers) t.join();
        for (Thread t : writers) t.join();
    }

    // ==================== 6. Condition 条件变量 ====================

    static void conditionDemo() throws InterruptedException {
        System.out.println("=== Condition 实现精确唤醒 ===");
        ReentrantLock lock = new ReentrantLock();
        Condition conditionA = lock.newCondition();
        Condition conditionB = lock.newCondition();
        Condition conditionC = lock.newCondition();
        int[] number = {1};

        class PrintTask implements Runnable {
            private final String name;
            private final Condition self;
            private final Condition next;
            private final int loopCount;

            PrintTask(String name, Condition self, Condition next, int loopCount) {
                this.name = name;
                this.self = self;
                this.next = next;
                this.loopCount = loopCount;
            }

            @Override
            public void run() {
                for (int i = 0; i < loopCount; i++) {
                    lock.lock();
                    try {
                        self.await();
                        System.out.println(name + " " + number[0]++);
                        next.signal();
                    } catch (InterruptedException e) {
                        Thread.currentThread().interrupt();
                    } finally {
                        lock.unlock();
                    }
                }
            }
        }

        Thread ta = new Thread(new PrintTask("A", conditionA, conditionB, 5));
        Thread tb = new Thread(new PrintTask("B", conditionB, conditionC, 5));
        Thread tc = new Thread(new PrintTask("C", conditionC, conditionA, 5));
        ta.start(); tb.start(); tc.start();

        lock.lock();
        try {
            conditionA.signal();
        } finally {
            lock.unlock();
        }
        ta.join(); tb.join(); tc.join();
    }

    // ==================== 7. Semaphore 信号量 ====================

    static void semaphoreDemo() throws InterruptedException {
        System.out.println("=== Semaphore 模拟限流器 ===");
        Semaphore semaphore = new Semaphore(3);
        Thread[] threads = new Thread[10];

        for (int i = 0; i < 10; i++) {
            threads[i] = new Thread(() -> {
                try {
                    semaphore.acquire();
                    System.out.println(Thread.currentThread().getName() + " 获得许可，剩余: " + semaphore.availablePermits());
                    Thread.sleep(1000);
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                } finally {
                    semaphore.release();
                    System.out.println(Thread.currentThread().getName() + " 释放许可，剩余: " + semaphore.availablePermits());
                }
            }, "请求-" + i);
        }
        for (Thread t : threads) t.start();
        for (Thread t : threads) t.join();
    }

    // ==================== 8. CountDownLatch ====================

    static void countDownLatchDemo() throws InterruptedException {
        System.out.println("=== CountDownLatch 主线程等待子线程 ===");
        CountDownLatch latch = new CountDownLatch(5);

        for (int i = 0; i < 5; i++) {
            final int taskId = i;
            new Thread(() -> {
                try {
                    Thread.sleep((long) (Math.random() * 1000));
                    System.out.println("任务 " + taskId + " 完成");
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                } finally {
                    latch.countDown();
                }
            }).start();
        }

        latch.await();
        System.out.println("所有任务完成，继续执行");
    }

    // ==================== 9. CyclicBarrier ====================

    static void cyclicBarrierDemo() throws InterruptedException {
        System.out.println("=== CyclicBarrier 所有线程互相等待 ===");
        CyclicBarrier barrier = new CyclicBarrier(3, () -> {
            System.out.println("所有线程到达屏障，继续执行");
        });

        for (int i = 0; i < 3; i++) {
            final int id = i;
            new Thread(() -> {
                try {
                    System.out.println("线程 " + id + " 到达屏障");
                    barrier.await();
                    System.out.println("线程 " + id + " 继续执行");
                } catch (Exception e) {
                    e.printStackTrace();
                }
            }).start();
        }
        Thread.sleep(2000);
    }

    // ==================== 10. StampedLock ====================

    static void stampedLockDemo() {
        System.out.println("=== StampedLock 乐观读 ===");
        StampedLock sl = new StampedLock();
        int[] x = {1}, y = {2};

        // 乐观读
        long stamp = sl.tryOptimisticRead();
        int currentX = x[0], currentY = y[0];
        if (!sl.validate(stamp)) {
            stamp = sl.readLock();
            try {
                currentX = x[0];
                currentY = y[0];
            } finally {
                sl.unlockRead(stamp);
            }
        }
        System.out.println("乐观读: x=" + currentX + ", y=" + currentY);
    }

    // ==================== 11. 不可变类示例 ====================

    static class Money {
        private final int amount;
        private final String currency;

        public Money(int amount, String currency) {
            this.amount = amount;
            this.currency = currency;
        }

        public Money add(Money other) {
            return new Money(this.amount + other.amount, this.currency);
        }

        public int getAmount() { return amount; }
        public String getCurrency() { return currency; }

        @Override
        public String toString() {
            return amount + " " + currency;
        }
    }

    static void immutableDemo() {
        System.out.println("=== 不可变类保证线程安全 ===");
        Money m1 = new Money(100, "CNY");
        Money m2 = new Money(50, "CNY");
        Money m3 = m1.add(m2);
        System.out.println(m1 + " + " + m2 + " = " + m3);
    }

    // ==================== 12. AtomicInteger 原子类 ====================

    static void atomicDemo() throws InterruptedException {
        System.out.println("=== AtomicInteger 无锁线程安全 ===");
        AtomicInteger atomicCount = new AtomicInteger(0);

        Thread[] threads = new Thread[10];
        for (int i = 0; i < 10; i++) {
            threads[i] = new Thread(() -> {
                for (int j = 0; j < 10000; j++) {
                    atomicCount.incrementAndGet();
                }
            });
            threads[i].start();
        }
        for (Thread t : threads) t.join();
        System.out.println("AtomicInteger 结果: " + atomicCount.get());

        System.out.println("incrementAndGet(): " + atomicCount.incrementAndGet());
        System.out.println("getAndIncrement(): " + atomicCount.getAndIncrement());
        System.out.println("addAndGet(5): " + atomicCount.addAndGet(5));
        System.out.println("compareAndSet(当前值, 100): " + atomicCount.compareAndSet(atomicCount.get(), 100));
        System.out.println("当前值: " + atomicCount.get());

        // LongAdder
        System.out.println("=== LongAdder 高并发计数 ===");
        LongAdder adder = new LongAdder();
        Thread[] threads2 = new Thread[10];
        for (int i = 0; i < 10; i++) {
            threads2[i] = new Thread(() -> {
                for (int j = 0; j < 100000; j++) {
                    adder.increment();
                }
            });
            threads2[i].start();
        }
        for (Thread t : threads2) t.join();
        System.out.println("LongAdder 结果: " + adder.sum());
    }

    // ==================== Main 方法 ====================

    public static void main(String[] args) throws Exception {
        JavaLocksGuide guide = new JavaLocksGuide();

        // 1. synchronized 基本示例
        System.out.println("=== synchronized 基本示例 ===");
        Thread[] threads = new Thread[10];
        for (int i = 0; i < 10; i++) {
            threads[i] = new Thread(() -> {
                for (int j = 0; j < 10000; j++) {
                    guide.increment();
                }
            });
            threads[i].start();
        }
        for (Thread t : threads) t.join();
        System.out.println("synchronized 计数结果: " + guide.count);

        // 2. ReentrantLock
        reentrantLockDemo();

        // 3. 性能对比
        syncVsLockDemo();

        // 4. 读写锁
        readWriteLockDemo();

        // 5. Condition
        conditionDemo();

        // 6. Semaphore
        semaphoreDemo();

        // 7. CountDownLatch
        countDownLatchDemo();

        // 8. CyclicBarrier
        cyclicBarrierDemo();

        // 9. StampedLock
        stampedLockDemo();

        // 10. 不可变类
        immutableDemo();

        // 11. AtomicInteger
        atomicDemo();

        // 12. 死锁示例（取消注释可体验死锁）
        // deadlockDemo();

        System.out.println("\n所有示例执行完毕！");
    }
}