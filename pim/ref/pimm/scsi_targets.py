#!/usr/bin/env python3
"""A disk and a tape on the PIM/m's SCSI bus, over host image files
(OURS, 2026-12-27), for fep.Fep(targets={unit: Disk(..) or Tape(..)}).

PIMOS's side is HELD (pimos.tar.Z): the disk is driven by
bios/scsi/DAM.kl1 with DAMC.kl1's argument checks, the tape by
bios/scsi/SAM.kl1, both through scsi_common.kl1 (the status word, REQUEST
SENSE, INQUIRY) and, for a user's program, server/scsi/scsiRserver.kl1
(the server `scsi_request`).  Both emulators reach a target here:
ref/pimm (pimm.py) directly, ref/native through its FEP pipe.

What fixes each part:
  the CDBs       HELD: DAM.kl1 and SAM.kl1.  Each is one byte shorter than
                 the bus's (scsi.vmac group_0_command_size 5,
                 group_1_command_size 9): no control byte.  A disk READ is
                 28h and a WRITE 2Ah (not 08h and 0Ah); a tape READ is 08h,
                 a WRITE 0Ah.
  the answers    HELD in form, by the clauses of the same files that read
                 them: INQUIRY, READ CAPACITY, MODE SENSE, READ BLOCK
                 LIMITS, extended sense (scsi_common.kl1
                 analyze_extended_format/5).  The meaning of each command
                 and of the sense keys is the SCSI-1 standard's.
  Result         HELD: bits 1-4 the status byte (02 CHECK CONDITION), bits
                 8-15 a completion code (scsi_common.kl1
                 analyze_scsi_command_result/7).
  512 bytes a block, last block 1,312,343 (672 MB), unit 2, LUN 0
                 HELD, one disk an ICOT developer noted down: kappa-p.tar.Z
                 io_scsi.kl1, "{{0,0,0},2,0} Capacity: 1312343 bkl 512
                 byte/block" (docs/icot_databases.md).  Taken as
                 read_capacity's answer, the LAST block's number
                 (DAM.kl1 read_capacity_status/4): INFERENCE.  It agrees
                 with the "670 MB disk" of TR-733 and M92 p. 426.
OURS:
  the images     no ICOT disk or tape image is held.  A disk is its blocks
                 in order and nothing else (a new one is a sparse file of
                 zeros).  A tape is SIMH's .tap: a record is its length (4
                 bytes, low first), its bytes, a pad byte if odd, its
                 length again; a filemark is a length of 0; the end of the
                 file, or a length FFFFFFFF, is the end of the data.
  OVERRUN        a transfer that does not fit the program's buffer: the
                 completion code 1, nothing written.  No held code for it
                 (the firmware is lost); PIMOS shows
                 abnormal(others(0,1,0)).
  the tape's unit (4), its default block length for block(N) (512), its
                 length limits (1 to 65535), the INQUIRY names, the
                 additional sense codes (SCSI-2's).
  no UNIT ATTENTION after the start, no write errors, no end of medium.
A command SAM.kl1 and DAM.kl1 never send is answered ILLEGAL REQUEST.

FOUND in the held SAM.kl1: mode_select/4 gives the built-in a transfer
length of 0 while its CDB announces the parameter list (DAM.kl1's gives
the length), so no parameter reaches a tape.  A Tape answers that with
ILLEGAL REQUEST rather than pretend the mode was set.
"""
import os
import struct

DISK_UNIT, TAPE_UNIT = 2, 4
BLOCK, LAST_BLOCK = 512, 1312343
GOOD, CHECK_CONDITION, OVERRUN = 0, 2, 1 << 8
# directions (scsi.vmac)
NONE, OUT, IN = 0, 1, 2
# sense keys, and the flags beside the key (SCSI-1)
NO_SENSE, NOT_READY, ILLEGAL_REQUEST, DATA_PROTECT, BLANK_CHECK, MISCOMPARE = 0, 2, 5, 7, 8, 14
FILEMARK, EOM, ILI = 0x80, 0x40, 0x20


class Sense(Exception):
    """CHECK CONDITION, with the sense data REQUEST SENSE then gives"""

    def __init__(self, key, asc=0, info=None, data=b''):
        super().__init__(key)
        self.key, self.asc, self.info, self.data = key, asc, info, data


class Overrun(Exception):
    pass


def be(b):
    return int.from_bytes(b, 'big')


def signed24(n):
    return n - (1 << 24) if n >> 23 else n


class Target:
    DEVICE_TYPE = REMOVABLE = 0
    PRODUCT = b''
    OPS = {}            # op code -> (CDB length, method name)

    def __init__(self, path, read_only=False):
        self.path, self.read_only = path, read_only
        self.sense = None
        self.f = open(path, 'rb' if read_only else 'r+b')

    def close(self):
        self.f.close()

    def command(self, lun, cdb, length, direction, data):
        """(the Result word, the bytes given)"""
        op = cdb[0]
        if op == 0x03:
            return GOOD, self.request_sense(cdb, length)
        self.sense = None
        try:
            size, name = self.OPS.get(op) or COMMON.get(op) or (None, None)
            if name is None:
                raise Sense(ILLEGAL_REQUEST, 0x20)      # invalid command
            if lun != 0 or cdb[1] >> 5 != 0:
                raise Sense(ILLEGAL_REQUEST, 0x25)      # no such unit
            if len(cdb) != size:
                raise Sense(ILLEGAL_REQUEST, 0x24)      # invalid CDB
            out = getattr(self, name)(cdb, length, data) or b''
            if len(out) > length:
                raise Overrun
            return GOOD, out
        except Overrun:
            return OVERRUN, b''
        except Sense as s:
            self.sense = s
            return CHECK_CONDITION, s.data[:length]

    def request_sense(self, cdb, length):
        s, self.sense = self.sense or Sense(NO_SENSE), None
        head = bytes([0x70 | (0x80 if s.info is not None else 0), 0, s.key])
        out = head + struct.pack('>I', (s.info or 0) & 0xffffffff) + bytes([6, 0, 0, 0, 0, s.asc, 0])
        return out[:min(cdb[4], length)]

    def test_unit_ready(self, cdb, length, data):
        pass

    def inquiry(self, cdb, length, data):
        out = bytes([self.DEVICE_TYPE, self.REMOVABLE << 7, 1, 1, 31, 0, 0, 0]) \
            + b'OURS    ' + self.PRODUCT.ljust(16) + b'0001'
        return out[:cdb[4]]

    def writable(self):
        if self.read_only:
            raise Sense(DATA_PROTECT, 0x27)

    def mode_data(self, density, blocks, block):
        return bytes([11, 0, self.read_only << 7, 8, density]) + blocks.to_bytes(3, 'big') + b'\0' \
            + block.to_bytes(3, 'big')

    def mode_block(self, cdb, data):
        """the block length a MODE SELECT asks for, or None"""
        if cdb[4] != len(data):
            raise Sense(ILLEGAL_REQUEST, 0x1a)          # parameter list length
        if not data:
            return None
        if len(data) < 4 or data[3] not in (0, 8) or len(data) != 4 + data[3]:
            raise Sense(ILLEGAL_REQUEST, 0x26)          # invalid parameter list
        return be(data[9:12]) if data[3] else None


COMMON = {0x00: (5, 'test_unit_ready'), 0x12: (5, 'inquiry')}


class Disk(Target):
    PRODUCT = b'PIM DISK IMAGE'
    OPS = {0x04: (5, 'format_unit'), 0x07: (5, 'reassign_blocks'), 0x15: (5, 'mode_select'),
           0x1a: (5, 'mode_sense'), 0x1b: (5, 'start_stop'), 0x1c: (5, 'diagnostic_results'),
           0x1d: (5, 'diagnostic'), 0x1e: (5, 'prevent_removal'), 0x25: (9, 'read_capacity'),
           0x28: (9, 'read'), 0x2a: (9, 'write'), 0x2e: (9, 'write_and_verify')}

    def __init__(self, path, read_only=False, blocks=LAST_BLOCK + 1, journal=None):
        """path: the image, made with `blocks` blocks if it is not there;
        journal: a file that gets every write in order, {block, blocks,
        data}, for what a stop between two writes leaves (ref/pimosfs/
        pfs_check.py --crash)"""
        self.journal = open(journal, 'ab') if journal else None
        if not read_only and not os.path.exists(path):
            with open(path, 'xb') as f:
                f.truncate(blocks * BLOCK)
        super().__init__(path, read_only)
        size = os.path.getsize(path)
        if size == 0 or size % BLOCK:
            raise ValueError('%s: %d bytes is no whole number of %d-byte blocks' % (path, size, BLOCK))
        self.blocks = size // BLOCK
        self.stopped = False

    def extent(self, cdb):
        """the byte range of a group 1 CDB's block and length"""
        if self.stopped:
            raise Sense(NOT_READY, 0x04)
        block, n = be(cdb[2:6]), be(cdb[7:9])
        if block + n > self.blocks:
            raise Sense(ILLEGAL_REQUEST, 0x21, info=max(block, self.blocks))
        return block * BLOCK, n * BLOCK

    def test_unit_ready(self, cdb, length, data):
        if self.stopped:
            raise Sense(NOT_READY, 0x04)

    def read(self, cdb, length, data):
        at, n = self.extent(cdb)
        if n > length:
            raise Overrun
        self.f.seek(at)
        return self.f.read(n)

    def write(self, cdb, length, data):
        at, n = self.extent(cdb)
        self.writable()
        if n > len(data):
            raise Overrun
        self.f.seek(at)
        self.f.write(data[:n])
        self.f.flush()
        if self.journal:
            self.journal.write(struct.pack('>II', at // BLOCK, n // BLOCK) + data[:n])
            self.journal.flush()

    def write_and_verify(self, cdb, length, data):
        self.write(cdb, length, data)
        at, n = self.extent(cdb)
        self.f.seek(at)
        if self.f.read(n) != data[:n]:
            raise Sense(MISCOMPARE, 0x1d)

    def read_capacity(self, cdb, length, data):
        return struct.pack('>II', self.blocks - 1, BLOCK)

    def format_unit(self, cdb, length, data):
        """every block becomes zeros; a defect list is accepted, an image
        has no defects"""
        self.writable()
        self.f.truncate(0)
        self.f.truncate(self.blocks * BLOCK)

    def reassign_blocks(self, cdb, length, data):
        self.writable()
        if len(data) < 4 or be(data[:4]) != len(data) - 4:
            raise Sense(ILLEGAL_REQUEST, 0x26)
        for k in range(4, len(data), 4):
            if be(data[k:k + 4]) >= self.blocks:
                raise Sense(ILLEGAL_REQUEST, 0x21, info=be(data[k:k + 4]))

    def mode_select(self, cdb, length, data):
        if self.mode_block(cdb, data) not in (None, 0, BLOCK):
            raise Sense(ILLEGAL_REQUEST, 0x26)          # an image's blocks are 512 bytes

    def mode_sense(self, cdb, length, data):
        return self.mode_data(0, min(self.blocks, 0xffffff), BLOCK)[:cdb[4]]

    def start_stop(self, cdb, length, data):
        self.stopped = not cdb[4] & 1

    def diagnostic(self, cdb, length, data):
        pass

    def diagnostic_results(self, cdb, length, data):
        return b''

    def prevent_removal(self, cdb, length, data):
        pass                                            # a fixed disk


class Tape(Target):
    DEVICE_TYPE = REMOVABLE = 1
    PRODUCT = b'PIM TAPE IMAGE'
    MAX_RECORD = 65535
    OPS = {0x01: (5, 'rewind'), 0x05: (5, 'block_limits'), 0x08: (5, 'read'), 0x0a: (5, 'write'),
           0x10: (5, 'write_filemarks'), 0x11: (5, 'space'), 0x15: (5, 'mode_select'),
           0x1a: (5, 'mode_sense')}

    def __init__(self, path, read_only=False, block=512):
        """path: the .tap image, made empty if it is not there; block: the
        block length of the fixed-length commands (SAM's block(N))"""
        if not read_only and not os.path.exists(path):
            open(path, 'xb').close()
        super().__init__(path, read_only)
        self.block = block
        self.index = self.scan()        # each record's or mark's (offset, length); length 0 a mark
        self.at = 0                     # the next one

    def scan(self):
        index, at, size = [], 0, os.path.getsize(self.path)
        while at < size:
            self.f.seek(at)
            head = self.f.read(4)
            n = int.from_bytes(head, 'little')
            if len(head) == 4 and n == 0xffffffff:
                break
            end = at + 4 if n == 0 else at + 8 + n + (n & 1)
            self.f.seek(end - 4)
            if len(head) < 4 or end > size or self.f.read(4) != head:
                raise ValueError('%s: no whole tape record at byte %d' % (self.path, at))
            index.append((at, n))
            at = end
        self.end = at
        return index

    def next(self, left):
        """the length of the record under the head; a mark is passed over"""
        if self.at == len(self.index):
            raise Sense(BLANK_CHECK, 0x00, info=left)
        n = self.index[self.at][1]
        if n == 0:
            self.at += 1
            raise Sense(FILEMARK, 0x00, info=left)
        return n

    def record(self):
        at, n = self.index[self.at]
        self.at += 1
        self.f.seek(at + 4)
        return self.f.read(n)

    def append(self, records):
        """records (b'' a filemark) from the head on; what followed is gone"""
        self.writable()
        if self.at < len(self.index):
            self.end = self.index[self.at][0]
            del self.index[self.at:]
        self.f.truncate(self.end)
        self.f.seek(self.end)
        for r in records:
            n = len(r).to_bytes(4, 'little')
            image = n + r + b'\0' * (len(r) & 1) + n if r else n
            self.f.write(image)
            self.index.append((self.end, len(r)))
            self.end += len(image)
        self.f.flush()
        self.at = len(self.index)

    def rewind(self, cdb, length, data):
        self.at = 0

    def block_limits(self, cdb, length, data):
        return b'\0' + self.MAX_RECORD.to_bytes(3, 'big') + (1).to_bytes(2, 'big')

    def read(self, cdb, length, data):
        n = be(cdb[2:5])
        if not cdb[1] & 1:              # one record, at most n bytes
            if n > length:
                raise Overrun
            if n == 0:
                return b''
            size = self.next(n)
            got = self.record()[:n]
            if size != n:
                raise Sense(ILI, info=n - size, data=got)
            return got
        if n * self.block > length:     # n records of the block length
            raise Overrun
        out = b''
        for left in range(n, 0, -1):
            try:
                size = self.next(left)
            except Sense as s:
                s.data = out
                raise
            got = self.record()
            if size != self.block:
                raise Sense(ILI, info=left, data=out)
            out += got
        return out

    def write(self, cdb, length, data):
        n = be(cdb[2:5])
        self.writable()
        if not cdb[1] & 1:
            if n > self.MAX_RECORD:
                raise Sense(ILLEGAL_REQUEST, 0x24)
            if n > len(data):
                raise Overrun
            if n:
                self.append([data[:n]])
            return
        if n * self.block > len(data):
            raise Overrun
        if n:
            self.append([data[k * self.block:(k + 1) * self.block] for k in range(n)])

    def write_filemarks(self, cdb, length, data):
        self.writable()
        if be(cdb[2:5]):
            self.append([b''] * be(cdb[2:5]))

    def space(self, cdb, length, data):
        """0 records, 1 filemarks, 2 so many filemarks in a row, 3 the end
        of the data; a count below 0 goes back"""
        kind, n = cdb[1] & 7, signed24(be(cdb[2:5]))
        if kind == 3:
            self.at = len(self.index)
            return
        if kind > 3:
            raise Sense(ILLEGAL_REQUEST, 0x24)
        step, left, run = (1 if n > 0 else -1), abs(n), 0
        while left:
            here = self.at if step > 0 else self.at - 1
            if here < 0:                # the beginning of the tape
                raise Sense(EOM, 0x00, info=left)
            if here == len(self.index):
                raise Sense(BLANK_CHECK, 0x00, info=left)
            self.at += step
            mark = self.index[here][1] == 0
            if kind == 0:
                if mark:
                    raise Sense(FILEMARK, 0x00, info=left)
                left -= 1
            elif kind == 1:
                left -= mark
            else:
                run = run + 1 if mark else 0
                if run == abs(n):
                    return

    def mode_select(self, cdb, length, data):
        block = self.mode_block(cdb, data)
        if block is not None:
            if not 1 <= block <= self.MAX_RECORD:
                raise Sense(ILLEGAL_REQUEST, 0x26)
            self.block = block

    def mode_sense(self, cdb, length, data):
        return self.mode_data(0, 0, self.block)[:cdb[4]]


def parse(kind, spec):
    """{unit: target} of a command line's IMAGE[,unit=U][,ro][,blocks=N][,journal=FILE]
    (a disk) or IMAGE[,unit=U][,ro][,block=N] (a tape)"""
    path, *rest = spec.split(',')
    unit, kw = (DISK_UNIT if kind is Disk else TAPE_UNIT), {}
    for x in rest:
        k, _, v = x.partition('=')
        if k == 'unit':
            unit = int(v)
        elif x == 'ro':
            kw['read_only'] = True
        elif k == ('blocks' if kind is Disk else 'block'):
            kw[k] = int(v)
        elif k == 'journal' and kind is Disk:
            kw[k] = v
        else:
            raise ValueError('%r in %r' % (x, spec))
    if not 0 <= unit <= 5:
        raise ValueError('unit %d: 0 to 5 (6 is the PIM/m, 7 the FEP)' % unit)
    return {unit: kind(os.path.expanduser(path), **kw)}
