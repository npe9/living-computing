/*
 * OURS (2026-12-10). The arm64 lock for KLIC 3.002's distributed runtime
 * over the `shm` transport (runtime/config/shm). build.sh installs it as
 * runtime/config/shm/lock.c, in place of the per-CPU lock.s files.
 *
 * Modelled on the held runtime/config/shm/INTEL/lock.s: a lock word is an
 * int, 0 when free; s_lock swaps in -1 until it reads back 0; s_unlock
 * stores 0. On i386 (TSO, xchg is a full barrier) that needs no fences.
 * arm64 is weakly ordered, so here the swap is an acquire and the store
 * a release: the shared ring buffer written under the lock
 * (distpkt.c send_packet/receive_packet) is then visible to the next
 * holder. store_barrier is a full fence (SPARC's lock.s defines one; the
 * INTEL branch of distpkt.h makes it a no-op). Built on GCC/clang
 * __atomic builtins, which compile to LDAXR/STLXR or SWPAL/STLR.
 */

void s_lock(volatile int *p)
{
    for (;;) {
        if (__atomic_exchange_n((int *)p, -1, __ATOMIC_ACQUIRE) == 0)
            return;
        while (__atomic_load_n((int *)p, __ATOMIC_RELAXED) != 0)
            ;
    }
}

void s_unlock(volatile int *p)
{
    __atomic_store_n((int *)p, 0, __ATOMIC_RELEASE);
}

void store_barrier(void)
{
    __atomic_thread_fence(__ATOMIC_SEQ_CST);
}
