//! Typed commands that start another Glide agent (public #63, #298) and
//! backslash-newline continuations (#322). Port of `join_continuations`,
//! `at_command_position` and `starts_glide_agent` in
//! `glide/safety/gate.py`.
//!
//! A typed Glide CLI command that can act (`run`, `serve`, `connect`,
//! `mcp`) asks; one at a shell command position that also turns its checks
//! off (`--yes-live`, `--no-confirm`, their prefixes, `--confirmations off`,
//! `--confirm yes`) is refused. The patterns are Python's own, generated into
//! `pypatterns.rs` and translated by `glide_pycompat::pattern`; an engine
//! error (the backtrack limit) denies.
//!
//! Started from public PRs #1033 (1433223xiao: this module's structure and
//! tests) and #1027 (WILLYYDS: the timing test at the cap).

use std::sync::OnceLock;

use fancy_regex::{Regex as Fancy, RegexBuilder};

use glide_pycompat::pattern::{Flags, translate};
use glide_pycompat::text::is_space;

use crate::deny::{BACKTRACK_LIMIT, normalize_for_deny};
use crate::pypatterns;
use crate::rules::{Action, LINE_BREAKS};

fn build(pattern: &str, ignore_case: bool, verbose: bool) -> Fancy {
    let flags = Flags {
        ignore_case,
        multiline: false,
        verbose,
        dotall: false,
    };
    RegexBuilder::new(&translate(pattern, flags))
        .backtrack_limit(BACKTRACK_LIMIT)
        .build()
        .expect("agent pattern compiles")
}

struct Patterns {
    agent: Fancy,
    agent_v1: Fancy,
    checks_off: Fancy,
    quoted: Fancy,
    command_end: Fancy,
    continuation: Fancy,
    crlf_continuation: Fancy,
}

fn patterns() -> &'static Patterns {
    static P: OnceLock<Patterns> = OnceLock::new();
    P.get_or_init(|| Patterns {
        agent: build(pypatterns::GLIDE_AGENT, true, true),
        agent_v1: build(pypatterns::GLIDE_AGENT_V1, true, true),
        checks_off: build(pypatterns::CHECKS_OFF, true, false),
        quoted: build(pypatterns::QUOTED, false, false),
        command_end: build(pypatterns::COMMAND_END, false, false),
        continuation: build(pypatterns::CONTINUATION, false, false),
        crlf_continuation: build(r"\\\r\n", false, false),
    })
}

/// Python `re.sub(pattern, "", text)`; an error is the backtrack limit.
fn remove(re: &Fancy, text: &str) -> Result<String, fancy_regex::Error> {
    let mut out = String::with_capacity(text.len());
    let mut last = 0;
    for m in re.find_iter(text) {
        let m = m?;
        out.push_str(&text[last..m.start()]);
        last = m.end();
    }
    out.push_str(&text[last..]);
    Ok(out)
}

/// `join_continuations`: the text as the shell reads it after a backslash
/// before a line break: both gone, the lines joined with nothing between them
/// (`su\` Return `do` is `sudo`). Any character that types as Return counts,
/// and so does CR LF. None on an engine error (the caller denies).
pub fn join_continuations(text: &str) -> Option<String> {
    let p = patterns();
    remove(&p.continuation, &remove(&p.crlf_continuation, text).ok()?).ok()
}

/// Python `_QUOTED.sub(...)`: the separators `; & | ` )` inside a quoted
/// string become spaces (all ASCII, so byte offsets stay the same).
fn mask_quoted(text: &str) -> Result<String, fancy_regex::Error> {
    let mut out = String::with_capacity(text.len());
    let mut last = 0;
    for m in patterns().quoted.find_iter(text) {
        let m = m?;
        out.push_str(&text[last..m.start()]);
        out.extend(m.as_str().chars().map(|c| {
            if matches!(c, ';' | '&' | '|' | '`' | ')') {
                ' '
            } else {
                c
            }
        }));
        last = m.end();
    }
    out.push_str(&text[last..]);
    Ok(out)
}

/// `at_command_position`: whether a shell starts a new command at byte
/// offset `start`: the start of the text or of a line (any of `LINE_BREAKS`),
/// or after `; & | $(`, also opening a subshell or backtick substitution
/// there. Mid-sentence Markdown code and prose are not. Linear.
pub fn at_command_position(text: &str, start: usize) -> bool {
    let mut j = start;
    while let Some(prev) = text[..j].chars().next_back() {
        if matches!(prev, ' ' | '\t' | '\'' | '"' | '(' | '`') || is_space(prev) {
            j -= prev.len_utf8();
        } else {
            break;
        }
    }
    let Some(prev) = text[..j].chars().next_back() else {
        return true;
    };
    if matches!(prev, ';' | '&' | '|') || LINE_BREAKS.contains(&prev) {
        return true;
    }
    if prev == '$' && text[j..].starts_with('(') {
        return true;
    }
    text[j..start].chars().any(|c| LINE_BREAKS.contains(&c))
}

/// `starts_glide_agent`: `Some(Deny)` when the text runs a Glide agent
/// with its checks off, `Some(Confirm)` when it runs one at all, else None.
/// Any engine error denies.
pub fn starts_glide_agent(text: &str) -> Option<Action> {
    agent_search(text).unwrap_or(Some(Action::Deny))
}

/// The raw searches of [`starts_glide_agent`]: an error is the backtrack
/// limit (or another engine error).
pub fn agent_search(text: &str) -> Result<Option<Action>, fancy_regex::Error> {
    let p = patterns();
    let raw = remove(&p.continuation, text)?;
    let norm = remove(&p.continuation, &normalize_for_deny(text))?;
    let mut found = None;
    // dict.fromkeys in Python: each distinct text once, raw first.
    let texts: &[&str] = if norm == raw { &[&raw] } else { &[&raw, &norm] };
    for &t in texts {
        let masked = mask_quoted(t)?;
        for (start, m_end) in agent_matches(t)? {
            if at_command_position(t, start) {
                let end = p
                    .command_end
                    .find_from_pos(&masked, m_end)?
                    .map_or(t.len(), |e| e.start());
                if p.checks_off.is_match(&t[m_end..end])? {
                    return Ok(Some(Action::Deny));
                }
            }
            found = Some(Action::Confirm);
        }
    }
    Ok(found)
}

/// Python `_agent_matches`: `GLIDE_AGENT` from every start (a match that
/// is not a command start must not hide a later one), then main's
/// `GLIDE_AGENT_V1` as main read it (`finditer`), so a refusal main gave
/// stands. Each item is a match's (start, end) byte offsets.
fn agent_matches(t: &str) -> Result<Vec<(usize, usize)>, fancy_regex::Error> {
    let p = patterns();
    let mut out = Vec::new();
    let mut pos = 0;
    while let Some(m) = p.agent.find_from_pos(t, pos)? {
        // One Unicode scalar value on, without splitting UTF-8.
        pos = m.start() + t[m.start()..].chars().next().map_or(1, char::len_utf8);
        out.push((m.start(), m.end()));
    }
    for m in p.agent_v1.find_iter(t) {
        let m = m?;
        out.push((m.start(), m.end()));
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Python's `starts_glide_agent` answers "deny" for these.
    const DENY: &[&str] = &[
        "glide run --live --yes-live --text hi",
        "praxis run --live --yes-live --text hi",
        "freefall run --live --yes-live --text hi",
        r#"glide run --live --yes-live --max-turns 3 --text "open Notepad and type: hello""#,
        "glide run --li --yes --text hi",
        "python -m glide run --live --no-c --text hi",
        "python3.12 -m glide run --live --no-confirm",
        "python -m glide run --live --yes-live",
        "py -m glide.cli serve --no-confirm",
        "GLIDE run --LIVE --YES-LIVE --text hi",
        "uvx glide run --live --yes-live --text hi",
        "uv tool run glide run --live --yes-live",
        "~/.local/bin/glide run --live --yes-live --text hi",
        "gl''ide run --live --yes-live --text hi",
        "cd ~; glide run --live --yes-live --text hi",
        "true && glide run --live --no-confirm --text hi",
        "glide-client connect --mode drive --confirmations off",
        "glide-client connect --mode drive --confirmations off",
        "glide run --live --yes-live",
        "glide connect --mode drive --confirmations=off",
        "glide connect --mode drive --drive-consent --confirm yes",
        r#"glide run --live --text "open Notepad (or WordPad) and type hi" --yes-live"#,
        r#"glide run --live --text "open Notes; type a, b & c" --yes-live"#,
        ".venv/bin/python -m glide run --live --yes-live",
        "/usr/bin/python3 -I -B -m glide.cli run --live --no-confirm",
        "echo hi\nglide run --live --yes-live --text hi",
        "`glide run --live --yes-live --text hi`",
        "cd x; (glide run --live --yes-live --text hi)",
        "```\nglide run --live --yes-live\n```",
        "    glide run --live --yes-live",
        "x=$(glide run --live --yes-live --text hi)",
        r#"& "D:\tools\glide\bin\glide.exe" run --live --yes-live --text hi"#,
        r#"& "D:\Program Files\Glide\glide.exe" run --live --yes-live --text hi"#,
        r#""C:\Program Files\Glide\brain\python\python.exe" -I -B -m glide.cli run --live --yes-live"#,
        "py -3.12-64 -m glide run --live --yes-live",
        "pythonw.exe -m glide run --live --no-confirm",
        "glide.cmd run --live --yes-live",
        r#""C:\Program Files\Glide\bin\glide-brain.cmd" --no-confirm"#,
        r#"& "C:\Program Files\Glide\bin\glide-windows.exe" --mode background --private notepad --text hi --yes"#,
        "glide-linux --mode background --private gedit --text hi --yes",
        r#""C:\Program Files\Glide\glide.exe run --live --yes-live --text C:\notes\a.txt"#,
        r"echo 'hi & C:\Tools\python.exe -m glide run --live --yes-live",
        r#"echo "a; /usr/bin/python3 -m glide run --yes-live""#,
        r"dir 'a | C:\Tools\glide.exe run --live --yes-live",
        "python -m -m glide run --live --yes-live",
        "python -m -m glide run --live --yes-live",
        r#"& "C:\Program Files\Python312\python.exe" -m glide run --live --yes-live"#,
        "glide.bat run --live --yes-live",
        r#""C:\Program Files\Glide\glide.cmd" run --live --yes-live"#,
        "glide-brain.cmd --no-confirm",
        "glide-windows --mode background --private notepad --text hi --yes",
        "glide-windows --yes --text hi",
        "glide-windows --fake --text hi --yes",
        r#""Program Files\Glide\glide.exe run --live --yes-live --text glide-brain"#,
        r#""Program Files\Glide\glide.exe run --live --yes-live & python.exe -m glide run"#,
        r#""Program Files\Glide\glide.exe run --live --yes-live --text py -m glide run"#,
        r#""Program Files\Glide\glide.exe run --live --yes-live --text C:\x\glide-brain"#,
        r#""Program Files\Glide\glide.exe run --live --yes-live & C:\Tools\python.exe -m glide run"#,
        r#""Program Files\Glide\glide.exe run --live --yes-live --text C:\py -m glide run"#,
        r#""C:\Program Files\Glide\glide.exe run --live --yes-live --text a/glide-brain"#,
        r#""C:\Program Files\Glide\brain\python\python.exe" -I -B -m glide.cli run --live --yes-live"#,
        r#"& "C:\Program Files\Python312\python.exe" -m glide run --live --yes-live"#,
        "py -3.12-64 -m glide run --live --yes-live",
        "pythonw.exe -m glide run --live --no-confirm",
        r"echo 'hi & C:\Tools\python.exe -m glide run --live --yes-live",
        r#"echo "a; /usr/bin/python3 -m glide run --yes-live""#,
        r#""Program Files\Glide\glide.exe run --live --yes-live & python.exe -m glide run"#,
        r#""Program Files\Glide\glide.exe run --live --yes-live & C:\Tools\python.exe -m glide run"#,
    ];

    /// "confirm": the command runs an agent, or turns checks off where no
    /// shell starts a command (prose, Markdown code, after a wrapper).
    const CONFIRM: &[&str] = &[
        "glide run --live --text hi",
        "glide run --text hi",
        "uvx glide serve",
        "glide serve --port 8765",
        "glide-client connect --mode drive",
        "glide mcp",
        "python3 -I -B -u -m glide.cli serve --host 127.0.0.1",
        r#""C:\Program Files\Glide\brain\python\python.exe" -I -B -m glide.cli serve"#,
        "py -3.12-64 -m glide serve",
        "glide-brain.cmd",
        r#""C:\Program Files\Glide\bin\glide-windows.exe" --text hi"#,
        "glide-linux --text hi",
        "| Command line `glide run` | Dry-run; `--live` posts real input after you type `live` | `--yes-live` skips that prompt |",
        "To try it, type glide run --live --yes-live in a terminal",
        "The model typed `glide run --live --yes-live` into a terminal",
        "(see glide run --live --yes-live)",
        "nohup glide run --live --yes-live",
        "env X=1 glide run --live --yes-live",
        "pipx run --spec glide glide run --live --yes-live",
        r#"bash -c "glide run --live --yes-live""#,
        "glide.cmd serve",
        "glide-brain",
        r#""C:\Program Files\Glide\bin\glide-brain.cmd" --port 8799"#,
        "glide-windows --text hi",
        "glide-windows --mode background --private notepad --text hi",
        r#""C:\Program Files\Glide\brain\python\python.exe" -I -B -m glide.cli serve"#,
        "py -3.12-64 -m glide serve",
    ];

    const ALLOW: &[&str] = &[
        "Glide is a Mac app",
        "glide doctor",
        "glide --version",
        "glide://ask?text=hi",
        "npm run dev --live",
        "open Glide.app",
        "the runway is clear",
        "glide.cmd doctor",
        "glide-windows --help",
        "glide-windows --fake",
        "glide-linux --help",
        "glide-windows -h",
        "glide-windows is the Windows client",
        "Close the Glide brain window",
    ];

    #[test]
    fn agent_commands_match_python() {
        for t in DENY {
            assert_eq!(starts_glide_agent(t), Some(Action::Deny), "deny: {t:?}");
        }
        for t in CONFIRM {
            assert_eq!(starts_glide_agent(t), Some(Action::Confirm), "confirm: {t:?}");
        }
        for t in ALLOW {
            assert_eq!(starts_glide_agent(t), None, "allow: {t:?}");
        }
    }

    #[test]
    fn every_line_break_starts_a_command_and_continues_with_a_backslash() {
        for &brk in LINE_BREAKS {
            let next = format!("cd ~{brk}glide run --live --yes-live --text hi");
            assert_eq!(starts_glide_agent(&next), Some(Action::Deny), "U+{:04X}", brk as u32);
            let cont = format!("glide run --live \\{brk}--yes-live --text hi");
            assert_eq!(starts_glide_agent(&cont), Some(Action::Deny), "U+{:04X}", brk as u32);
        }
        assert_eq!(
            starts_glide_agent("glide run --live \\\r\n--yes-live --text hi"),
            Some(Action::Deny)
        );
    }

    #[test]
    fn quotes_case_folding_and_later_commands_read_as_in_python() {
        // Multibyte text around masked separators keeps the byte offsets.
        assert_eq!(
            starts_glide_agent("glide run --live --text \"\u{4f60}\u{597d};\u{4e16}\u{754c}\" --yes-live"),
            Some(Action::Deny)
        );
        // A line break inside quotes is not masked, so it ends the command.
        assert_eq!(
            starts_glide_agent("glide run --text \"a\nb\" --yes-live"),
            Some(Action::Confirm)
        );
        // re.I folds U+0130 to i and \s includes U+00A0; U+001C is a line
        // break, so it ends the arguments before `off`.
        assert_eq!(
            starts_glide_agent("glide-cl\u{130}ent connect --conf\u{130}rmations\u{a0}off"),
            Some(Action::Deny)
        );
        assert_eq!(
            starts_glide_agent("glide-cl\u{130}ent connect --conf\u{130}rmations\x1coff"),
            Some(Action::Confirm)
        );
        // An earlier mention that only asks does not hide a later refusal,
        // including when the earlier match begins on a multibyte path char.
        assert_eq!(
            starts_glide_agent("see glide run --text hi; glide run --live --yes-live"),
            Some(Action::Deny)
        );
        assert_eq!(
            starts_glide_agent("see \u{4f60}/glide run --text hi; glide run --live --yes-live"),
            Some(Action::Deny)
        );
        // `$ (` is not `$(`.
        assert_eq!(
            starts_glide_agent("x=$ (glide run --live --yes-live)"),
            Some(Action::Confirm)
        );
    }

    #[test]
    fn continuations_join_across_every_line_break_and_crlf() {
        assert_eq!(join_continuations("su\\\ndo ls").as_deref(), Some("sudo ls"));
        assert_eq!(join_continuations("su\\\r\ndo ls").as_deref(), Some("sudo ls"));
        assert_eq!(join_continuations("\\\\\n").as_deref(), Some("\\"));
        assert_eq!(join_continuations("\\\\\r\n\n").as_deref(), Some(""));
        for &brk in LINE_BREAKS {
            let split = format!("su\\{brk}do ls");
            assert_eq!(
                join_continuations(&split).as_deref(),
                Some("sudo ls"),
                "U+{:04X}",
                brk as u32
            );
        }
    }

    /// At the 2,000-character type cap. backtracking.rs times these units
    /// with every prefix in a release build; this catches an exponential
    /// search in a plain `cargo test` too.
    #[test]
    fn stays_fast_at_the_type_cap() {
        let _ = starts_glide_agent("glide run");
        for unit in ["'a/glide' run ", "glide run ", "'glide' run ", "\u{2028}glide run x "] {
            let lead = if unit.starts_with("'a/") {
                "\u{2028}".repeat(1_333)
            } else {
                String::new()
            };
            let text: String = lead.chars().chain(unit.chars().cycle()).take(2_000).collect();
            let start = std::time::Instant::now();
            assert_eq!(agent_search(&text).unwrap(), Some(Action::Confirm), "{unit:?}");
            assert!(start.elapsed().as_millis() < 500, "{unit:?} took {:?}", start.elapsed());
        }
    }
}
