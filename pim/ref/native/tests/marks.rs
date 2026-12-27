//! PIMNATIVE_BIND_MARKS (src/machine.rs bind_marks; psi/readme/cohlex.md):
//! a variable bound through a reference whose MRB is on takes the value
//! with the MRB on, as ICOT's PDSS writes it (ref/pdss/src/emulator/
//! unify.c active_unify_with_undef, `Mrbof(reg)|mrb`); through an unmarked
//! one, as it is.  A process of its own, as the switch is read once.
//!
//! Injections, OBSERVED (2026-12-27): the switch not set: the first assert
//! that wants the mark fails; bind marking always: the second fails.

use pimnative::json;
use pimnative::snapshot::{blank, build_static};
use pimnative::word::*;

#[test]
fn a_bind_through_a_marked_reference_marks_the_value() {
    std::env::set_var("PIMNATIVE_BIND_MARKS", "1");
    let names = json::parse("{\"key\":{},\"atom\":{},\"functions\":{},\"optab\":{}}");
    let mut stubs = String::from("\"apply\":{\"addr\":5000,\"dirs\":\"\",\"words\":0,\"fn\":null},\"$unify_step\":{\"addr\":5000,\"dirs\":\"\",\"words\":0,\"fn\":null},\"$merger_unify\":{\"addr\":5000,\"dirs\":\"\",\"words\":0,\"fn\":null}");
    for n in 0..=TO_PROCESSOR_MAX {
        stubs.push_str(&format!(",\"$to_processor{}\":{{\"addr\":5000,\"dirs\":\"\",\"words\":0,\"fn\":null}}", n));
    }
    let stubs = json::parse(&format!("{{{}}}", stubs));
    let (load, size) = (0xE000_0000, 1 << 16);
    let st = build_static(load, vec![], 0, &stubs, &names);
    let mut m = blank(st, size, vec![0; size as usize], load + HEAP);
    // the reader's own reference stays unmarked: only the value in the
    // cell can tell it that somebody else has the string too
    for (mark, want) in [(1, 1), (0, 0)] {
        let var = m.new_var().unwrap();
        let s = m.make_string(16, &[1, 2, 3]).unwrap();
        let s = w(s.t & !1, s.v);
        m.bind(w(var.t | mark, var.v), s).unwrap();
        let got = m.deref(var);
        assert_eq!((got.v, got.t & !1, got.t & 1), (s.v, s.t, want));
    }
}
