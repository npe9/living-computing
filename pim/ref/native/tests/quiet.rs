//! The threaded System's network and quiescence detector (src/quiet.rs,
//! S4) under stress, with no machine (quick_checks-safe): N threads pass
//! work items, each item spawning one or two more until its depth runs
//! out, the threads leave at quiescence, and every item must have been
//! handled once with nothing left in flight; then the three injections
//! must each be caught (OBSERVED 2026-12-10: see the asserts' messages;
//! a lost wake-up and a racy count are caught as a stall by the
//! watchdog, no quiescence wait as items lost or left in flight).

use pimnative::quiet::{watch, Net, Wake, Q_LOST_WAKE, Q_NO_WAIT, Q_RACY};
use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering::SeqCst};

fn hash(x: u64) -> u64 {
    let mut z = x.wrapping_add(0x9E37_79B9_7F4A_7C15);
    z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    z ^ (z >> 31)
}

/// an item: (id, depth); its children
fn children(id: u64, depth: u64) -> Vec<(u64, u64)> {
    if depth == 0 {
        return vec![];
    }
    let mut v = vec![(hash(id), depth - 1)];
    if hash(id ^ 7) % 3 == 0 {
        v.push((hash(id ^ 11), depth - 1));
    }
    v
}

fn total(roots: &[(u64, u64)]) -> u64 {
    let mut st: Vec<(u64, u64)> = roots.to_vec();
    let mut c = 0;
    while let Some((id, d)) = st.pop() {
        c += 1;
        st.extend(children(id, d));
    }
    c
}

struct Outcome {
    handled: u64,
    left: usize,
    stall: Option<String>,
}

fn run(n: usize, inject: u32, seed: u64) -> Outcome {
    let net: Net<(u64, u64), (), ()> = Net::new(n, inject);
    let roots: Vec<(u64, u64)> = (0..n as u64).map(|k| (hash(seed * 1000 + k), 12)).collect();
    for (k, r) in roots.iter().enumerate() {
        net.preload((k + 1) % n, k, *r);
    }
    let handled = AtomicU64::new(0);
    let ended = AtomicUsize::new(0);
    let mut stall = None;
    std::thread::scope(|s| {
        for k in 0..n {
            let (net, handled, ended) = (&net, &handled, &ended);
            s.spawn(move || {
                loop {
                    if net.aborted() || net.is_quiet() {
                        break;
                    }
                    if let Some(b) = net.take(k) {
                        let mut c = 0;
                        for (_src, q) in b {
                            for (id, d) in q {
                                c += 1;
                                handled.fetch_add(1, SeqCst);
                                for (cid, cd) in children(id, d) {
                                    let mut dst = (hash(cid) % n as u64) as usize;
                                    if dst == k {
                                        dst = (dst + 1) % n;
                                    }
                                    net.send(k, dst, (cid, cd));
                                }
                                if id % 5 == 0 {
                                    std::thread::yield_now();
                                }
                            }
                        }
                        net.handled(k, c);
                        continue;
                    }
                    match net.idle(k) {
                        Wake::Work => continue,
                        _ => break,
                    }
                }
                ended.fetch_add(1, SeqCst);
            });
        }
        stall = watch(&net, || ended.load(SeqCst) == n, 0.2, 10.0);
    });
    let left = net.drain().iter().map(|x| x.2.len()).sum();
    Outcome { handled: handled.load(SeqCst), left, stall }
}

fn trials(inject: u32, k: u64) -> (u64, u64, u64) {
    // (runs right, runs stalled, runs with items lost or left)
    let (mut ok, mut stalled, mut lost) = (0, 0, 0);
    for seed in 0..k {
        let n = [2, 4, 8, 16][seed as usize % 4];
        let roots: Vec<(u64, u64)> = (0..n as u64).map(|j| (hash(seed * 1000 + j), 12)).collect();
        let want = total(&roots);
        let o = run(n, inject, seed);
        if o.stall.is_some() {
            stalled += 1;
        } else if o.handled != want || o.left != 0 {
            lost += 1;
        } else {
            ok += 1;
        }
    }
    (ok, stalled, lost)
}

#[test]
fn quiet_control() {
    let (ok, stalled, lost) = trials(0, 60);
    assert_eq!((ok, stalled, lost), (60, 0, 0), "the control: every item handled once, nothing left, no stall");
}

#[test]
fn quiet_lost_wake_caught() {
    let (ok, stalled, lost) = trials(Q_LOST_WAKE, 40);
    eprintln!("lost wake-up: {} right, {} stalled, {} lost", ok, stalled, lost);
    assert!(stalled > 0 && lost == 0, "a lost wake-up must show as a stall");
}

#[test]
fn quiet_racy_caught() {
    let (ok, stalled, lost) = trials(Q_RACY, 40);
    eprintln!("racy count: {} right, {} stalled, {} lost", ok, stalled, lost);
    assert!(stalled + lost > 0, "a racy count must show");
}

#[test]
fn quiet_no_wait_caught() {
    let (ok, stalled, lost) = trials(Q_NO_WAIT, 40);
    eprintln!("no quiescence wait: {} right, {} stalled, {} lost", ok, stalled, lost);
    assert!(lost > 0, "no quiescence wait must lose or leave items");
}

/// a run told to leave off (set_pause; a background job under demo.py
/// --shell, native_full_support row 3): n items passed on for ever, some
/// PEs asleep; every PE leaves, none by quiescence, and the n items are
/// all still in the inboxes.  OBSERVED 2026-12-26 with idle()'s look at
/// pausing() removed: FAIL (`every PE leaves`, the watchdog's no progress)
#[test]
fn quiet_leave() {
    for trial in 0..40u64 {
        let n = [2, 4, 8, 16][trial as usize % 4];
        let items = 1 + trial as usize % n;
        let net: Net<u64, (), ()> = Net::new(n, 0);
        for k in 0..items {
            net.preload((k + 1) % n, k, hash(trial * 100 + k as u64));
        }
        let ended = AtomicUsize::new(0);
        let mut stall = None;
        let t0 = std::time::Instant::now();
        std::thread::scope(|s| {
            for k in 0..n {
                let (net, ended) = (&net, &ended);
                s.spawn(move || {
                    loop {
                        if net.aborted() || net.is_quiet() {
                            break;
                        }
                        if net.pausing() {
                            net.leave(k, |_| ());
                            break;
                        }
                        if let Some(b) = net.take(k) {
                            let mut c = 0;
                            for (_src, q) in b {
                                for id in q {
                                    c += 1;
                                    let next = hash(id);
                                    net.send(k, (k + 1 + next as usize % (n - 1)) % n, next);
                                }
                            }
                            net.handled(k, c);
                            continue;
                        }
                        match net.idle(k) {
                            Wake::Work => continue,
                            _ => break,
                        }
                    }
                    ended.fetch_add(1, SeqCst);
                });
            }
            stall = watch(&net, || {
                if t0.elapsed().as_millis() > 10 {
                    net.set_pause();
                }
                ended.load(SeqCst) == n
            }, 0.5, 5.0);
        });
        let left: usize = net.drain().iter().map(|x| x.2.len()).sum();
        assert!(stall.is_none() && net.all_left(), "every PE leaves: {:?}", stall);
        assert_eq!(left, items, "every item kept");
    }
}
