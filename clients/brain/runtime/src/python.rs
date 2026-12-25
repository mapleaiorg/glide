//! CPython adapter. Data travels in memory. No subprocess or OS input.
//! Unrepresentable Python values are delegated to the reference backend.
use super::{gate_command, instant::Intent};
use glide_gate::{Platform, Rules};
use glide_lines::{Elements, LineParser, commands, draw, elements, events as input, keys, mapping::Mapping};
use pyo3::exceptions::{PyNotImplementedError, PyValueError};
use pyo3::prelude::*;
use serde::de::DeserializeOwned;
use serde_json::{Map, Value, json};

fn decode<T: DeserializeOwned>(s: &str) -> PyResult<T> {
    serde_json::from_str(s).map_err(|_| PyNotImplementedError::new_err("Unsupported native value"))
}

#[pyfunction]
fn voice_energy(pcm: &[u8]) -> (u64, usize) {
    super::voice_energy(pcm)
}

#[pyfunction]
fn parse(
    line: &str,
    size: (Option<i64>, Option<i64>),
    index: i64,
    windows: bool,
    table: Option<&str>,
    stream: Option<(&str, bool)>,
) -> PyResult<(Option<String>, bool, Option<String>)> {
    let (w, h) = size;
    let elements = if let Some(s) = table {
        let (table, items) = decode(s)?;
        Some(Elements { table, items })
    } else {
        None
    };
    let (result, fence, prose) = if let Some((space, in_fence)) = stream {
        let mut parser = LineParser::new(w, h, space, elements, windows).map_err(PyValueError::new_err)?;
        parser.count = index;
        parser.in_fence = in_fence;
        (parser.line(line).pop(), parser.in_fence, parser.prose.pop())
    } else {
        (
            commands::parse_line(line, w, h, index, elements.as_ref(), windows),
            false,
            None,
        )
    };
    Ok((result.map(|p| p.to_json().to_string()), fence, prose))
}

#[pyfunction]
fn key(name: &str, windows: bool) -> Option<String> {
    keys::normalize_key(name, windows)
}
#[pyfunction]
fn combo(text: &str, windows: bool) -> Option<Vec<String>> {
    keys::parse_combo(text, windows)
}
#[pyfunction]
fn asks_for_secret(text: &str) -> bool {
    draw::asks_for_secret(text)
}
#[pyfunction]
fn strip_links(text: &str) -> String {
    draw::strip_links(text)
}
#[pyfunction]
fn quote(text: &str) -> String {
    commands::quote(text)
}
#[pyfunction]
fn parse_table(data: &str) -> PyResult<String> {
    let data = decode(data)?;
    let table = elements::parse_table(&data).map_err(PyValueError::new_err)?;
    Ok(json!(table).to_string())
}
#[pyfunction]
fn prompt(data: &str, space: Option<&str>, limit: usize) -> PyResult<Vec<String>> {
    let table: elements::ElementTable = decode(data)?;
    Ok(match space {
        Some(space) => table.lines(space, limit),
        None => vec![table.state_text(limit)],
    })
}

#[pyfunction]
fn events(
    verb: &str,
    args: &str,
    geometry: Option<&str>,
    keys: Vec<String>,
    button: Option<String>,
) -> PyResult<String> {
    let mapping: Option<Mapping> = geometry.map(decode).transpose()?;
    let mut held = input::HeldState { keys, button };
    let args = decode(args)?;
    let result = input::plan_events(verb, &args, mapping.as_ref(), &mut held)
        .map_err(|_| PyNotImplementedError::new_err("Unsupported event arguments"))?;
    Ok(json!([result, held.keys, held.button]).to_string())
}

#[pyfunction]
fn rules(
    platform: &str,
    mode: &str,
    verb: &str,
    args: &str,
    held: Vec<String>,
    risk_only: bool,
) -> PyResult<(Option<(String, String)>, bool)> {
    let mut rules = Rules::new(Platform::parse(platform).ok_or_else(|| PyValueError::new_err("Unknown platform"))?);
    rules.mode = mode.to_owned();
    let args: Map<String, Value> = decode(args)?;
    let cmd = gate_command(verb, &args);
    let verdict = if risk_only { None } else { rules.rule_check(&cmd, &held) };
    Ok((
        verdict.map(|v| (v.action.as_str().to_string(), v.reason)),
        rules.needs_risk_check(&cmd, &held),
    ))
}

#[pyfunction]
fn instant(data: &str, width: i64, height: i64, pointer: Option<(i64, i64)>) -> PyResult<String> {
    decode::<Intent>(data)?
        .plan(width, height, pointer)
        .map_err(PyValueError::new_err)
}

#[pyfunction]
fn review(py: Python<'_>, data: String) -> PyResult<String> {
    py.detach(|| {
        super::review::review(&data)
            .map(|value| value.to_string())
            .map_err(PyValueError::new_err)
    })
}

#[pyfunction]
fn budget(state: &str, verb: &str, args: &str, now: f64) -> PyResult<String> {
    let mut state: draw::DrawBudget = decode(state)?;
    let reason = state.check(verb, &decode(args)?, now);
    Ok(json!([reason, state]).to_string())
}

#[pyfunction]
fn recognize(
    s: &str,
    verb: &str,
    rest: &str,
    mac: bool,
    windows_keys: bool,
    recent: Option<(f64, i64, i64)>,
    now: Option<f64>,
) -> Option<String> {
    super::recognize::recognize(s, verb, rest, mac, windows_keys, recent, now).map(|v| v.to_string())
}

#[pyfunction]
fn reported_held(names: Vec<String>, windows: bool) -> Vec<String> {
    glide_gate::rules::reported_held(Some(&names), windows)
        .into_iter()
        .collect()
}

#[pyfunction]
fn mapping(geometry: &str, operation: &str, x: f64, y: f64) -> PyResult<Option<(f64, f64)>> {
    let m: Mapping = decode(geometry)?;
    if m.shot_w <= 0 || m.shot_h <= 0 || !x.is_finite() || !y.is_finite() {
        return Err(PyNotImplementedError::new_err("Invalid geometry"));
    }
    match operation {
        "global" => Ok(Some(m.to_global(x, y))),
        "shot" => Ok(m.to_shot(x, y).map(|(a, b)| (a as f64, b as f64))),
        "delta" => Ok(Some(m.scale_delta(x, y))),
        _ => Err(PyValueError::new_err("Unknown mapping operation")),
    }
}

#[pymodule]
fn _glide_engine(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add("ABI", 4)?;
    m.add_class::<Stream>()?;
    m.add_function(wrap_pyfunction!(voice_energy, m)?)?;
    m.add_function(wrap_pyfunction!(resolve, m)?)?;
    m.add_function(wrap_pyfunction!(reported_held, m)?)?;
    m.add_function(wrap_pyfunction!(mapping, m)?)?;
    m.add_function(wrap_pyfunction!(recognize, m)?)?;
    m.add_function(wrap_pyfunction!(review, m)?)?;
    m.add_function(wrap_pyfunction!(budget, m)?)?;
    m.add("PRODUCT", "glide")?;
    m.add_function(wrap_pyfunction!(parse, m)?)?;
    m.add_function(wrap_pyfunction!(key, m)?)?;
    m.add_function(wrap_pyfunction!(combo, m)?)?;
    m.add_function(wrap_pyfunction!(asks_for_secret, m)?)?;
    m.add_function(wrap_pyfunction!(strip_links, m)?)?;
    m.add_function(wrap_pyfunction!(quote, m)?)?;
    m.add_function(wrap_pyfunction!(parse_table, m)?)?;
    m.add_function(wrap_pyfunction!(prompt, m)?)?;
    m.add_function(wrap_pyfunction!(events, m)?)?;
    m.add_function(wrap_pyfunction!(rules, m)?)?;
    m.add_function(wrap_pyfunction!(instant, m)?)?;
    Ok(())
}

#[pyclass]
#[derive(Default)]
struct Stream(super::stream::Guard);

#[pymethods]
impl Stream {
    #[new]
    fn new() -> Self {
        Self::default()
    }

    fn feed(
        &mut self,
        text: &str,
        position: Option<(i64, i64)>,
        limit: usize,
    ) -> (String, i64, usize, usize, usize, usize, Option<&'static str>) {
        let g = &mut self.0;
        let new = g.feed(text, position, limit);
        (
            new,
            g.attempt,
            g.repeats,
            g.reordered,
            g.restarts,
            g.missing(),
            g.diverged,
        )
    }

    fn snapshot(&self) -> (String, std::collections::BTreeMap<usize, String>) {
        self.0.snapshot()
    }
}

#[pyfunction]
fn resolve(
    target: &str,
    candidates: Vec<super::resolve::Candidate>,
    threshold: f64,
    role_words: std::collections::HashMap<String, std::collections::HashSet<String>>,
    ordinals: std::collections::HashMap<String, i64>,
    stop: std::collections::HashSet<String>,
    interactive: std::collections::HashSet<String>,
) -> PyResult<Option<(usize, f64)>> {
    if candidates
        .iter()
        .any(|c| !c.4.is_finite() || !c.5.is_finite() || c.4.abs() > 1e12 || c.5.abs() > 1e12)
    {
        return Err(PyNotImplementedError::new_err("Unsupported position"));
    }
    Ok(super::resolve::resolve(
        target,
        candidates,
        threshold,
        role_words,
        ordinals,
        stop,
        interactive,
    ))
}
