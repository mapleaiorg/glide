//! Lower a recognized voice intent to the same lines the planner emits.
//! No dispatch here. An unknown pointer cannot be substituted for a click.
use glide_lines::{
    commands::{MAX_OPEN_CHARS, quote},
    links::link_error,
};
use glide_pycompat::text::{len, round};
use serde::Deserialize;

#[derive(Deserialize)]
pub struct Intent {
    kind: String,
    text: String,
    keys: Vec<String>,
    dx: i64,
    dy: i64,
    pages: f64,
    scale: f64,
    count: i64,
    button: String,
    #[serde(default)]
    element: i64,
}

fn scaled(v: i64, k: f64) -> i64 {
    v.signum() * round(v.unsigned_abs() as f64 * k).max(40)
}

impl Intent {
    pub fn plan(&self, w: i64, h: i64, pointer: Option<(i64, i64)>) -> Result<String, String> {
        if w <= 0 || h <= 0 {
            return Err("no screen frame yet".into());
        }
        let pointer = pointer.filter(|&(x, y)| (0..w).contains(&x) && (0..h).contains(&y));
        let (x, y) = pointer.unwrap_or((w / 2, h / 2));
        let line = match self.kind.as_str() {
            "scroll" => {
                let dy = if self.pages == 0.0 { self.dy } else {
                    let n = round(self.pages.abs() * h as f64 * 0.85).max(120);
                    if self.pages < 0.0 {-n} else {n}
                };
                format!("scroll {x} {y} {} {dy}", self.dx)
            }
            "repeat" => format!("scroll {x} {y} {} {}", scaled(self.dx,self.scale), scaled(self.dy,self.scale)),
            "press" => format!("press {}",self.keys.join("+")),
            "element" if self.element < 1 => return Err("no control by that name".into()),
            "element" => format!("press #{}",self.element),
            "type" => format!("type {}",quote(&self.text)),
            "open" => {
                if let Some(reason) = link_error(&self.text) {return Err(reason.into());}
                if len(&self.text) > MAX_OPEN_CHARS {return Err(format!("open address exceeds {MAX_OPEN_CHARS} characters"));}
                format!("open {}",quote(&self.text))
            }
            "click" if pointer.is_none() => return Err("Point at what to click, then hold the talk keys and say “click”: the pointer is not over the screen Glide sees.".into()),
            "click" if self.count == 2 => format!("double {x} {y}"),
            "click" if self.button == "right" => format!("click {x} {y} right"),
            "click" => format!("click {x} {y}"),
            _ => return Err(format!("unknown instant command {}",glide_pycompat::text::repr(&self.kind))),
        };
        Ok(line)
    }
}
