//! Dumps, per code point, exactly what lingua-rs sees through `std` and the `regex` crate.
//! Output: JSON { name: [[lo, hi], ...] } plus lowercase mappings.
use std::collections::BTreeMap;
use regex::Regex;

#[path = "../../../../out/lingua-rs/src/script.rs"]
#[allow(dead_code)]
mod script;

fn ranges(f: impl Fn(char) -> bool) -> Vec<[u32; 2]> {
    let mut out: Vec<[u32; 2]> = vec![];
    for cp in 0..=0x10FFFFu32 {
        let Some(c) = char::from_u32(cp) else { continue };
        if f(c) {
            match out.last_mut() {
                Some(r) if r[1] + 1 == cp => r[1] = cp,
                _ => out.push([cp, cp]),
            }
        }
    }
    out
}

fn main() {
    let mut t: BTreeMap<String, Vec<[u32; 2]>> = BTreeMap::new();
    for class in ["Bengali", "Devanagari", "Gujarati", "Gurmukhi", "Han", "Hangul", "Hiragana",
                  "Katakana", "Tamil", "Telugu", "Thai", "L", "N", "P"] {
        let re = Regex::new(&format!("^\\p{{{class}}}$")).unwrap();
        t.insert(format!("re_{class}"), ranges(|c| re.is_match(c.encode_utf8(&mut [0; 4]))));
    }
    // `$` also matches only at the very end in the regex crate, so "^\s$" is exact.
    for (name, pat) in [("re_space", "^\\s$"), ("re_digit", "^\\d$")] {
        let re = Regex::new(pat).unwrap();
        t.insert(name.into(), ranges(|c| re.is_match(c.encode_utf8(&mut [0; 4]))));
    }
    for (name, table) in script::BY_NAME {
        if ["Arabic", "Armenian", "Bengali", "Cyrillic", "Devanagari", "Georgian", "Greek",
            "Gujarati", "Gurmukhi", "Han", "Hangul", "Hebrew", "Hiragana", "Katakana", "Latin",
            "Tamil", "Telugu", "Thai"].contains(name) {
            t.insert(format!("cs_{name}"), ranges(|c| table.iter().any(|&(a, b)| a <= c && c <= b)));
        }
    }
    t.insert("std_whitespace".into(), ranges(char::is_whitespace));
    let is_final = |s: String| s.to_lowercase().ends_with('ς');
    let solo = |c: char| is_final(format!("{c}Σ"));
    let after = |c: char| is_final(format!("A{c}Σ"));
    t.insert("std_cased".into(), ranges(|c| solo(c)));
    t.insert("std_case_ignorable".into(), ranges(|c| after(c) && !solo(c)));
    let mut lower: Vec<(u32, Vec<u32>)> = vec![];
    for cp in 0..=0x10FFFFu32 {
        let Some(c) = char::from_u32(cp) else { continue };
        let l: Vec<u32> = c.to_lowercase().map(|x| x as u32).collect();
        if l != [cp] { lower.push((cp, l)); }
    }
    println!("{}", serde_json::json!({ "ranges": t, "lower": lower }));
}
