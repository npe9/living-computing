#!/usr/bin/env python3
"""test_scsi_targets.py: scsi_targets.py's disk and tape, command by
command (OURS), for what shell_check.py's scsi case (PIMOS's own drivers)
does not reach.  python3 ref/pimm/test_scsi_targets.py

Injections, OBSERVED (2026-12-27, each planted in scsi_targets.py in a
private copy; "scsi" is shell_check.py's case of that name, run for the
six marked *, the failure being the lines of the goals named):
  lba16 *     a block address cut to 16 bits: disk.far; scsi: bad/1 and
              the disk image's last two blocks
  capacity *  the number of blocks for the last one's: bus.disk; scsi: disk/1
  nosense *   no sense kept: disk.past.sense, far, lun, unknown,
              mode.1024, stop, ro, tape.mark, space.records, back.start,
              end, long, fixed.read, fixed.wrong; scsi: bad/1, tape/1,
              marks/1, limits/1
  keepsense   sense not cleared once read: disk.sense.once
  partial     a write longer than its data done all the same:
              disk.short.write, short.unwritten
  markstay *  a filemark read is not passed over: tape.mark, space.marks,
              back.marks; scsi: tape/1
  nocut       what follows a write stays on the tape: tape.over
  nopad *     no pad byte after an odd record: tape.image, then the image
              does not open; scsi: the tape image alone
  ilisign *   the wrong-length difference with the other sign: tape.long;
              scsi: marks/1
  signed      a count below 0 read as a large one: tape.back.records,
              back.marks, back.start, fixed.read
  norun       filemarks in a row counted with records between:
              tape.space.together, back.records
  ro          a read-only disk writable: the test stops at disk.ro
              (the host refuses the write)
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fep  # noqa: E402
import scsi_targets as st  # noqa: E402

FAILED = []


def check(name, got, want):
    ok = got == want
    print('%s %s%s' % ('ok  ' if ok else 'FAIL', name, '' if ok else ': %r, not %r' % (got, want)))
    if not ok:
        FAILED.append(name)


def cdb6(op, n=0, b1=0):
    return bytes([op, b1]) + (n & 0xffffff).to_bytes(3, 'big')


def cdb10(op, block, n, b1=0):
    return bytes([op, b1]) + block.to_bytes(4, 'big') + b'\0' + n.to_bytes(2, 'big')


def sense(t):
    """(key and flags, information or None, additional code)"""
    r, d = t.command(0, cdb6(3, 255), 263, 2, b'')
    assert r == 0 and d[0] & 0x7f == 0x70
    return d[2], int.from_bytes(d[3:7], 'big', signed=True) if d[0] >> 7 else None, d[12]


def disk(tmp):
    p = os.path.join(tmp, 'd.img')
    d = st.Disk(p, blocks=8)
    check('disk.made', os.path.getsize(p), 4096)
    a, b = bytes(range(256)) * 2, b'\x55' * 512
    check('disk.write', d.command(0, cdb10(0x2a, 7, 1), 512, 1, a), (0, b''))
    check('disk.verify', d.command(0, cdb10(0x2e, 0, 1, 2), 512, 1, b), (0, b''))
    check('disk.past', d.command(0, cdb10(0x2a, 7, 2), 1024, 1, b + b), (2, b''))
    check('disk.past.sense', sense(d), (5, 8, 0x21))
    check('disk.far', (d.command(0, cdb10(0x28, 65536, 1), 512, 2, b''), sense(d)), ((2, b''), (5, 65536, 0x21)))
    check('disk.sense.once', sense(d), (0, None, 0))
    check('disk.past.unwritten', d.command(0, cdb10(0x28, 7, 1), 512, 2, b''), (0, a))
    check('disk.short.write', d.command(0, cdb10(0x2a, 6, 2), 512, 1, b), (1 << 8, b''))
    check('disk.short.unwritten', d.command(0, cdb10(0x28, 6, 1), 512, 2, b''), (0, bytes(512)))
    check('disk.lun', (d.command(1, cdb6(0, 0, 0x20), 0, 0, b''), sense(d)), ((2, b''), (5, None, 0x25)))
    check('disk.unknown', (d.command(0, cdb6(8, 1), 512, 2, b''), sense(d)), ((2, b''), (5, None, 0x20)))
    check('disk.mode', d.command(0, cdb6(0x1a, 255), 255, 2, b''),
          (0, bytes([11, 0, 0, 8, 0, 0, 0, 8, 0, 0, 2, 0])))
    check('disk.mode.1024', (d.command(0, cdb6(0x15, 12), 12, 1, bytes([0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 4, 0])),
                             sense(d)), ((2, b''), (5, None, 0x26)))
    check('disk.stop', (d.command(0, cdb6(0x1b, 0), 0, 0, b''), d.command(0, cdb10(0x28, 0, 1), 512, 2, b''),
                        sense(d)), ((0, b''), (2, b''), (2, None, 4)))
    check('disk.start', (d.command(0, cdb6(0x1b, 1), 0, 0, b''), d.command(0, cdb6(0), 0, 0, b'')),
          ((0, b''), (0, b'')))
    d.close()
    d = st.Disk(p, read_only=True)
    check('disk.kept', d.command(0, cdb10(0x28, 0, 1), 512, 2, b''), (0, b))
    check('disk.ro', (d.command(0, cdb10(0x2a, 0, 1), 512, 1, a), sense(d)), ((2, b''), (7, None, 0x27)))
    check('disk.ro.mode', d.command(0, cdb6(0x1a, 255), 255, 2, b'')[1][2], 0x80)
    d.close()
    d = st.Disk(p)
    d.command(0, cdb6(4), 0, 1, b'')
    check('disk.format', open(p, 'rb').read(), bytes(4096))
    d.close()


def tape(tmp):
    p = os.path.join(tmp, 't.tap')
    t = st.Tape(p, block=4)

    def cmd(op, n=0, b1=0, length=0, data=b''):
        return t.command(0, cdb6(op, n, b1), length or len(data), 1 if data else 2, data)

    def read(n=9):
        return cmd(8, n, 0, n)[1]
    # aa | bbb | mark | cc | mark | mark | d
    for r in (b'aa', b'bbb', None, b'cc', None, None, b'd'):
        assert (cmd(0x10, 1) if r is None else cmd(0x0a, len(r), 0, 0, r)) == (0, b'')
    check('tape.image', open(p, 'rb').read(),
          b'\2\0\0\0aa\2\0\0\0' b'\3\0\0\0bbb\0\3\0\0\0' b'\0\0\0\0' b'\2\0\0\0cc\2\0\0\0'
          b'\0\0\0\0\0\0\0\0' b'\1\0\0\0d\0\1\0\0\0')
    t.close()
    t = st.Tape(p, block=4)
    check('tape.reopened', (read(), read()), (b'aa', b'bbb'))
    check('tape.mark', (cmd(8, 9, 0, 9), sense(t), read()), ((2, b''), (0x80, 9, 0), b'cc'))
    cmd(1)
    check('tape.space.records', (cmd(0x11, 3), sense(t), read()), ((2, b''), (0x80, 1, 0), b'cc'))
    cmd(1)
    check('tape.space.marks', (cmd(0x11, 2, 1), cmd(8, 9, 0, 9)[0], read()), ((0, b''), 2, b'd'))
    cmd(1)
    check('tape.space.together', (cmd(0x11, 2, 2), read()), ((0, b''), b'd'))
    check('tape.back.records', (cmd(0x11, -1), read()), ((0, b''), b'd'))
    check('tape.back.marks', (cmd(0x11, -3, 1), cmd(8, 9, 0, 9)[0], read()), ((0, b''), 2, b'cc'))
    cmd(1)
    check('tape.back.start', (cmd(0x11, -1), sense(t)), ((2, b''), (0x40, 1, 0)))
    check('tape.end', (cmd(0x11, 0, 3), cmd(8, 9, 0, 9), sense(t)), ((0, b''), (2, b''), (8, 9, 0)))
    cmd(1)
    check('tape.long', (cmd(8, 1, 0, 1), sense(t), read()), ((2, b'a'), (0x20, -1, 0), b'bbb'))
    cmd(1)
    check('tape.overrun', (cmd(8, 9, 0, 4), read()), ((1 << 8, b''), b'aa'))
    # fixed blocks: written over the rest of the tape
    check('tape.fixed.write', cmd(0x0a, 2, 1, 0, b'12345678'), (0, b''))
    check('tape.cut', open(p, 'rb').read(), b'\2\0\0\0aa\2\0\0\0\4\0\0\x001234\4\0\0\0\4\0\0\x005678\4\0\0\0')
    cmd(0x11, -2)
    check('tape.fixed.read', (cmd(8, 3, 1, 12), sense(t)), ((2, b'12345678'), (8, 1, 0)))
    cmd(1)
    check('tape.over', (read(), read(), read(), cmd(8, 9, 0, 9)[0]), (b'aa', b'1234', b'5678', 2))
    cmd(1)
    check('tape.fixed.wrong', (cmd(8, 1, 1, 4), sense(t)), ((2, b''), (0x20, 1, 0)))
    check('tape.mode', (cmd(0x15, 12, 0, 0, bytes([0, 0, 0, 8, 0, 0, 0, 0, 0, 0, 0, 2])),
                        cmd(1), cmd(8, 1, 1, 2)), ((0, b''), (0, b''), (0, b'aa')))
    t.close()
    with open(p, 'ab') as f:
        f.write(b'\7\0\0\0abc')
    try:
        st.Tape(p)
        got = 'opened'
    except ValueError as e:
        got = str(e).split(': ')[1]
    check('tape.broken', got, 'no whole tape record at byte 34')


def bus(tmp):
    d = st.parse(st.Disk, os.path.join(tmp, 'b.img') + ',unit=3,blocks=8')
    f = fep.Fep(lambda p: None, targets=d)
    check('bus.disk', f.command(3, 0, cdb10(0x25, 0, 0), 8, 2, b''), (0, bytes([0, 0, 0, 7, 0, 0, 2, 0])))
    check('bus.absent', f.command(2, 0, bytes(5), 0, 0, b''), (fep.NO_DEVICE, b''))
    check('bus.fep', f.command(7, 0, cdb6(0x12, 255), 255, 2, b''), (0, bytes([3, 0, 7, 0, 0])))
    for spec in ('x,unit=6', 'x,what'):
        try:
            st.parse(st.Disk, spec)
            got = 'taken'
        except ValueError:
            got = 'refused'
        check('bus.parse %s' % spec, (got, os.path.exists('x')), ('refused', False))


with tempfile.TemporaryDirectory() as tmp:
    disk(tmp)
    tape(tmp)
    bus(tmp)
print('test_scsi_targets: %s' % ('FAIL ' + ' '.join(FAILED) if FAILED else 'all pass'))
sys.exit(bool(FAILED))
