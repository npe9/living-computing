//! The Python this is built for: the extension's link flags (macOS leaves
//! Python's symbols to be found at load), and the version, which
//! psinative.py checks against the Python that loads it.
fn main() {
    pyo3_build_config::add_extension_module_link_args();
    // Py_3_13 and the rest, for draw.rs int_from
    pyo3_build_config::print_expected_cfgs();
    pyo3_build_config::use_pyo3_cfgs();
    let v = pyo3_build_config::get().version();
    println!("cargo:rustc-env=PSINATIVE_PY={}.{}", v.major, v.minor);
}
