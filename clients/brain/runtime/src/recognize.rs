//! The closed set of desktop voice actions. The caller handles language
//! normalization, browser-scoped phrases, explicit URLs and everything that
//! opens or switches to a name before this step.
//! Anything ambiguous returns None and stays on the normal planner path.
use glide_lines::{commands::MAX_TYPE_CHARS, keys::parse_combo};
use glide_pycompat::{
    pattern::Flags,
    re::{PyRe, group},
    text::{self, is_printable, len, lower, split, strip},
};
use serde_json::{Value, json};
use std::sync::LazyLock;

/// Words as the user wrote them. The phrases below are matched on lowered
/// text instead: ignoring case there would also accept "ſcroll" and "zoom ın".
fn pattern(s: &str) -> PyRe {
    PyRe::new(
        s,
        Flags {
            ignore_case: true,
            ..Default::default()
        },
    )
}

static SCROLL: LazyLock<PyRe> = LazyLock::new(|| {
    PyRe::plain(
        r"^scroll\s+(up|down)(?:\s+(?:by\s+)?(\d{1,3})(?:\s+(?:times|notches|steps|lines))?|\s+(a\s+(?:little\s+)?bit|a\s+little|a\s+lot|more))?$",
    )
});
static PAGES: LazyLock<PyRe> = LazyLock::new(|| {
    PyRe::plain(
        r"^(?:scroll|go|move)\s+(up|down)\s+(?:by\s+)?(?:(half)\s+(?:a\s+|of\s+a\s+)?|(a|one|two|three|four|five|\d{1,2})\s+(?:full\s+|whole\s+|entire\s+)?)(?:page|screen)s?$",
    )
});
static PAGE_KEY: LazyLock<PyRe> = LazyLock::new(|| PyRe::plain(r"^page\s+(up|down)$"));
static ANOTHER: LazyLock<PyRe> =
    LazyLock::new(|| PyRe::plain(r"^(?:another|one\s+more|next)\s+(?:full\s+)?(?:page|screen)$|^another(?:\s+one)?$"));
static TAB: LazyLock<PyRe> =
    LazyLock::new(|| PyRe::plain(r"^(?:(?:go|switch)\s+to\s+)?(?:the\s+)?(next|previous|prev)\s+tab$"));
static ZOOM: LazyLock<PyRe> = LazyLock::new(|| PyRe::plain(r"^zoom\s+(in|out)$"));
static CLICK: LazyLock<PyRe> =
    LazyLock::new(|| PyRe::plain(r"^(?:(double|right)[\s-]+)?click(?:\s+(?:here|there|it|that))?$"));
static REPEAT: LazyLock<PyRe> = LazyLock::new(|| {
    PyRe::plain(
        r"^(?:(again|once\s+more|one\s+more\s+time|keep\s+going|keep\s+scrolling|scroll\s+more|more)|((?:a\s+)?(?:little|tiny|bit|wee)(?:\s+bit)?\s+more))$",
    )
});
static TASK: LazyLock<PyRe> = LazyLock::new(|| {
    pattern(r"\b(and|then|in|into|on|onto|to|with|for|from|at|about|after|before|until|so|that|which|if)\b|[,;:!?]")
});
static ARTICLE: LazyLock<PyRe> = LazyLock::new(|| pattern(r"^(a|an|the|my|some|this|that|new)\b"));
static THE: LazyLock<PyRe> = LazyLock::new(|| pattern(r"^the\s+"));
static KEY: LazyLock<PyRe> = LazyLock::new(|| pattern(r"\s(keys?)$"));

fn literal(rest: &str) -> Option<&str> {
    let mut chars = rest.chars();
    let (first, last) = (chars.next()?, chars.next_back()?);
    ((first == last && matches!(first, '\'' | '"' | '“')) || (first == '“' && last == '”')).then_some(chars.as_str())
}

fn ambiguous(body: &str) -> bool {
    ARTICLE.match_(body).is_some() || TASK.is_search(body)
}

fn remove(pattern: &PyRe, value: &str) -> String {
    strip(&pattern.sub(value, 1, |_| String::new())).to_owned()
}

pub fn recognize(
    s: &str,
    verb: &str,
    rest: &str,
    mac: bool,
    windows_keys: bool,
    recent: Option<(f64, i64, i64)>,
    now: Option<f64>,
) -> Option<Value> {
    let low = lower(s);
    if verb == "type" && !rest.is_empty() {
        let body = match literal(rest) {
            Some(body) => body,
            None if ambiguous(rest) => return None,
            None => rest,
        };
        return (!body.is_empty() && len(body) <= MAX_TYPE_CHARS && is_printable(body))
            .then(|| json!({"kind":"type","text":body}));
    }
    if let Some(m) = SCROLL.match_(&low) {
        let direction = if group(&m, 1) == "down" { 1 } else { -1 };
        let notches = match (group(&m, 2), group(&m, 3)) {
            ("", "" | "more") => 3,
            ("", s) if s.contains("lot") => 8,
            ("", _) => 1,
            (digits, _) => text::int(digits)?,
        };
        return (1..=30)
            .contains(&notches)
            .then(|| json!({"kind":"scroll","dy":direction*notches*120}));
    }
    if let Some(m) = PAGES.match_(&low) {
        let direction = if group(&m, 1) == "down" { 1.0 } else { -1.0 };
        let pages = match group(&m, 3) {
            "" => 0.5,
            "one" | "a" => 1.0,
            "two" => 2.0,
            "three" => 3.0,
            "four" => 4.0,
            "five" => 5.0,
            n => text::int(n)? as f64,
        };
        return (0.5..=10.0)
            .contains(&pages)
            .then(|| json!({"kind":"scroll","pages":direction*pages}));
    }
    if let Some(m) = PAGE_KEY.match_(&low) {
        return Some(json!({"kind":"scroll","pages":if group(&m,1)=="down"{1.0}else{-1.0}}));
    }
    let previous =
        recent.filter(|&(t, x, y)| now.is_some_and(|now| (0.0..=15.0).contains(&(now - t))) && (x != 0 || y != 0));
    if ANOTHER.match_(&low).is_some() {
        if let Some((_, dx, dy)) = previous {
            return Some(json!({"kind":"repeat","dx":dx,"dy":dy}));
        }
        if low.starts_with("another") && !low.contains("page") && !low.contains("screen") {
            return None;
        }
        return Some(json!({"kind":"scroll","pages":1.0}));
    }
    if let Some(m) = TAB.match_(&low) {
        let keys = if group(&m, 1) == "next" {
            vec!["control", "tab"]
        } else {
            vec!["control", "shift", "tab"]
        };
        return Some(json!({"kind":"press","keys":keys}));
    }
    if let Some(m) = ZOOM.match_(&low) {
        return Some(json!({"kind":"press","keys":[if mac{"cmd"}else{"control"},if group(&m,1)=="in"{"="}else{"-"}]}));
    }
    if verb == "press" && !rest.is_empty() {
        let chord = remove(&KEY, &remove(&THE, rest)).replace('+', " ");
        let words = split(&chord);
        if !(1..=5).contains(&words.len()) {
            return None;
        }
        return Some(json!({"kind":"press","keys":parse_combo(&words.join("+"), windows_keys)?}));
    }
    if let Some(m) = CLICK.match_(&low) {
        return Some(match group(&m, 1) {
            "double" => json!({"kind":"click","count":2}),
            "right" => json!({"kind":"click","button":"right"}),
            _ => json!({"kind":"click"}),
        });
    }
    let m = REPEAT.match_(&low)?;
    let (_, dx, dy) = previous?;
    Some(json!({"kind":"repeat","dx":dx,"dy":dy,"scale":if group(&m,2).is_empty(){1.0}else{0.5}}))
}
