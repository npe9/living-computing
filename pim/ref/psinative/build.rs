//! The Python this is built for: the extension's link flags (macOS leaves
//! Python's symbols to be found at load), and the version, which
//! psinative.py checks against the Python that loads it.
fn main() {
    pyo3_build_config::add_extension_module_link_args();
    let v = pyo3_build_config::get().version;
    println!("cargo:rustc-env=PSINATIVE_PY={}.{}", v.major, v.minor);
}
