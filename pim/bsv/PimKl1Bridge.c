/* PimKl1Bridge.c -- BLUESIM ONLY (F5): the pipe between the machine's bench
 * (PimKl1MachineTb.bsv) and its driver, ref/pu/f5_machine.py.  Messages of
 * two 64-bit words, little-endian, both ways, on the file descriptors named
 * by PU_IO=read,write.
 *
 * The driver's: 0 a script word for the bench; 1 read a cell (answered); 2
 * write a cell (address in the command's low half); 3 the kinds' counts
 * (512 answers), 4 compare the memory with build/pu/cmp.bin (two answers:
 * the cells that differ, the first address), 5 save the memory to
 * build/pu/mem_out.bin (answered: the cells), 6 set a kind's count.
 * A write (2) is remembered for the CU (pu_mem_snooped, PimKl1PuMem.c). */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

extern uint64_t pu_mem_read(uint32_t a);
extern void pu_mem_write_dev(uint32_t a, uint64_t d);
extern uint64_t pu_mem_compare(const char *name, uint32_t *first);
extern uint64_t pu_mem_save(const char *name);

static int rfd = -1, wfd = -1;
static uint64_t rb[2 * 4096], wb[2 * 4096];
static size_t rn, ri, wn;                       /* messages */
static uint64_t kinds[512];

static void io_open(void)
{
    const char *s = getenv("PU_IO");
    if (!s || sscanf(s, "%d,%d", &rfd, &wfd) != 2) {
        fprintf(stderr, "PimKl1Bridge: PU_IO=read,write not set\n");
        exit(1);
    }
}

static void flush(void)
{
    const char *p = (const char *)wb;
    size_t left = wn * 16;
    while (left) {
        ssize_t k = write(wfd, p, left);
        if (k <= 0)
            exit(1);
        p += k;
        left -= k;
    }
    wn = 0;
}

void pu_io_emit(uint64_t a, uint64_t b)
{
    if (wfd < 0)
        io_open();
    wb[2 * wn] = a;
    wb[2 * wn + 1] = b;
    if (++wn == 4096)
        flush();
}

void pu_io_kind(uint32_t i) { kinds[i & 511]++; }

uint64_t pu_io_next(void)
{
    if (rfd < 0)
        io_open();
    for (;;) {
        uint64_t c, d, n;
        uint32_t first = 0;
        int i;
        if (ri == rn) {
            size_t got = 0;
            flush();                            /* the driver waits for what it asked */
            do {
                ssize_t k = read(rfd, (char *)rb + got, sizeof rb - got);
                if (k <= 0)
                    exit(1);                    /* the driver is gone */
                got += k;
            } while (got % 16);
            rn = got / 16;
            ri = 0;
        }
        c = rb[2 * ri];
        d = rb[2 * ri + 1];
        ri++;
        switch (c >> 32) {
        case 0:
            return d;
        case 1:
            pu_io_emit(0x41, pu_mem_read((uint32_t)c));
            break;
        case 2:                                 /* a device's write: the CU drops the line */
            pu_mem_write_dev((uint32_t)c, d);
            break;
        case 3:
            for (i = 0; i < 512; i++)
                pu_io_emit(0x41, kinds[i]);
            break;
        case 4:
            n = pu_mem_compare("build/pu/cmp.bin", &first);
            pu_io_emit(0x41, n);
            pu_io_emit(0x41, first);
            break;
        case 5:
            pu_io_emit(0x41, pu_mem_save("build/pu/mem_out.bin"));
            break;
        case 6:
            kinds[c & 511] = d;
            break;
        default:
            fprintf(stderr, "PimKl1Bridge: command %llx\n", (unsigned long long)c);
            exit(1);
        }
    }
}
