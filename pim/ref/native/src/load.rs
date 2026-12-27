//! What each PE does with its time, logged into the measurement records
//! PIMOS installs with processor_profile (row 47 of
//! docs/native_full_support.md).
//!
//! The records, their layouts and where they are written are HELD: VPIM
//! structures/str_processor_profiler.psl.c (s_RecordIdleStartLog 480,
//! s_RecordIdleStopLog 559, s_RecordMsg{Send,Recv}CountLogMsgType* 803-863,
//! s_RecordLocalGCLogStart/Stop 1039-1087, s_RecordMsgEncode/Decode
//! Start/Stop 1410-1504; line numbers of the text in UTF-8), the message
//! numbers str_int_cl_packet.psl.c 71-105.  The values are MEASURED on
//! this emulator, with the wall clock (src/clock.rs), so they are the
//! load of these PEs on this host, not a PIM/m's:
//!
//! - idle: from the moment a PE finds no goal and no packet until it
//!   takes the next of either.  A PE with work whose thread waits for a
//!   host core counts as running, and so does one waiting for another
//!   PE's module (threads.rs's fetch, OURS; a PIM/m read it by %read).
//! - encoding: from an encoder's start to the packet's sending; decoding:
//!   a packet's `receive`, less what was encoded inside it (HELD, the
//!   note at 1380-1400).  One message takes less than the timer's tick
//!   (1/16 msec), so nanoseconds are summed here and whole ticks written
//!   (OURS).
//! - local_gc: a collection, its count, its time, the heap before and
//!   after.  As in VPIM it is part of the PE's running time.
//! - messages: one count each for sending and receiving, by kind.  Kinds
//!   25-31 stay 0: the BEXID and NAK messages and packets split in several
//!   do not exist here.
//!
//! Without the wall clock (every deterministic run: crosscheck.py,
//! pe_tracediff.py, `--det`) nothing is logged and the records are
//! pimm.py's.

use crate::machine::*;
use crate::word::*;
use std::time::Instant;

const IDLE: usize = 0;
const SENT: usize = 2;
const RECEIVED: usize = 3;
const LOCAL_GC: usize = 4;
const MSG_TIME: usize = 6;
/// _MSG_ENC_ELEM_POS.., _MSG_DEC_ELEM_POS_IN_MEASUREMENT_REC
const ENC: u32 = 0;
const DEC: u32 = 1;
const NS_PER_TICK: u64 = 62_500;

/// the running message timers of one PE
#[derive(Default)]
pub struct MsgTime {
    enc: Option<Instant>,
    /// encoding inside the present decoding, ns
    inside: u64,
    /// ns not yet written, encoding and decoding
    rest: [u64; 2],
}

impl Machine {
    /// the installed record of a slot, while the wall clock runs
    #[inline]
    fn measured(&self, slot: usize) -> Option<W> {
        let r = *self.profile_record.as_ref()?.get(slot)?;
        if r.k() == INT || crate::clock::epoch().is_none() {
            return None;
        }
        Some(r)
    }

    fn rec_get(&self, r: W, i: u32) -> u32 {
        self.get(r.v + 1 + i).v
    }

    fn rec_put(&mut self, r: W, i: u32, v: u32) -> R<()> {
        self.put(r.v + 1 + i, w(INT, v))
    }

    fn rec_add(&mut self, r: W, i: u32, v: u32) -> R<()> {
        let x = self.rec_get(r, i).wrapping_add(v);
        self.rec_put(r, i, x)
    }

    /// s_RecordIdleStartLog and s_RecordIdleStopLog: the time stamped at
    /// the next index (over the last element once the record is full), the
    /// time since the last stamp added to the running (1) or idling (2)
    /// total.  The index is odd while the PE runs, even while it idles
    fn idle_stamp(&mut self, r: W, total: u32) -> R<()> {
        let n = self.string_length(r)?.1;
        let idx = self.rec_get(r, 0);
        let now = self.timer() as u32;
        let (last, at) = if n - 1 > idx { (idx, idx + 1) } else { (n - 1, n - 1) };
        let prev = self.rec_get(r, last);
        self.rec_put(r, at, now)?;
        self.rec_add(r, total, now.wrapping_sub(prev))?;
        self.rec_put(r, 0, idx.wrapping_add(1))
    }

    /// nothing to run: the PE idles from now
    #[inline]
    pub fn load_idle(&mut self) -> R<()> {
        match self.measured(IDLE) {
            Some(r) if self.rec_get(r, 0) & 1 == 1 => self.idle_stamp(r, 1),
            _ => Ok(()),
        }
    }

    /// a goal, a packet or a collection taken: the PE runs from now
    #[inline]
    pub fn load_run(&mut self) -> R<()> {
        match self.measured(IDLE) {
            Some(r) if self.rec_get(r, 0) & 1 == 0 => self.idle_stamp(r, 2),
            _ => Ok(()),
        }
    }

    /// s_GetIndexOfLocalGCLogStart
    fn gc_index(idx: u32, n: u32) -> u32 {
        if idx >= n - 2 { (n & !3) - 2 } else { idx + 1 }
    }

    pub fn load_gc_start(&mut self) -> R<()> {
        self.load_run()?;
        if let Some(r) = self.measured(LOCAL_GC) {
            let n = self.string_length(r)?.1;
            let (now, used) = (self.timer() as u32, self.heap_size().1 as u32);
            self.rec_add(r, 1, 1)?;
            let at = Self::gc_index(self.rec_get(r, 0), n);
            self.rec_put(r, at, now)?;
            self.rec_put(r, at + 1, used)?;
            self.rec_add(r, 0, 2)?;
        }
        Ok(())
    }

    pub fn load_gc_stop(&mut self) -> R<()> {
        if let Some(r) = self.measured(LOCAL_GC) {
            let n = self.string_length(r)?.1;
            let (now, used) = (self.timer() as u32, self.heap_size().1 as u32);
            if used > self.rec_get(r, 3) {
                self.rec_put(r, 3, used)?;
            }
            let idx = self.rec_get(r, 0);
            let start = self.rec_get(r, Self::gc_index(idx - 2, n));
            // s_GetIndexOfLocalGCLogStop: nothing stamped once it is full
            if idx < n - 4 {
                self.rec_put(r, idx + 1, now)?;
                self.rec_put(r, idx + 2, used)?;
            }
            self.rec_add(r, 2, now.wrapping_sub(start))?;
            self.rec_add(r, 0, 2)?;
        }
        Ok(())
    }

    /// an encoder starts; `load_sent` ends it
    #[inline]
    pub fn load_encode(&mut self) {
        if self.measured(MSG_TIME).is_some() {
            self.msg_time.enc = Some(Instant::now());
        }
    }

    /// a packet of KIND goes out
    #[inline]
    pub fn load_sent(&mut self, kind: i64) {
        if let Some(r) = self.measured(SENT) {
            let _ = self.rec_add(r, kind as u32 & 31, 1);
        }
        if let Some(t) = self.msg_time.enc.take() {
            let ns = t.elapsed().as_nanos() as u64;
            self.msg_time.inside += ns;
            self.msg_add(ENC, ns);
        }
    }

    /// a packet of KIND comes in: its decoding starts
    #[inline]
    pub fn load_received(&mut self, kind: i64) -> Option<Instant> {
        if let Some(r) = self.measured(RECEIVED) {
            let _ = self.rec_add(r, kind as u32 & 31, 1);
        }
        self.measured(MSG_TIME)?;
        self.msg_time.inside = 0;
        Some(Instant::now())
    }

    #[inline]
    pub fn load_decoded(&mut self, start: Option<Instant>) {
        if let Some(t) = start {
            let ns = (t.elapsed().as_nanos() as u64).saturating_sub(self.msg_time.inside);
            self.msg_add(DEC, ns);
        }
    }

    fn msg_add(&mut self, which: u32, ns: u64) {
        let rest = &mut self.msg_time.rest[which as usize];
        *rest += ns;
        let ticks = *rest / NS_PER_TICK;
        *rest %= NS_PER_TICK;
        if ticks != 0 {
            if let Some(r) = self.measured(MSG_TIME) {
                let _ = self.rec_add(r, which, ticks as u32);
            }
        }
    }
}
