//! Runs lingua-rs over a JSON array of texts and writes one JSON object per line.
//! usage: golden <texts.json> <out.jsonl> <mode> [languages, comma separated | all] [min distance]
//! mode: high | low
use lingua::{Language, LanguageDetectorBuilder};
use rayon::prelude::*;
use std::io::Write;
use std::str::FromStr;

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let texts: Vec<String> = serde_json::from_slice(&std::fs::read(&a[1]).unwrap()).unwrap();
    let langs = a.get(4).map(String::as_str).unwrap_or("all");
    let mut b = if langs == "all" {
        LanguageDetectorBuilder::from_all_languages()
    } else {
        let l: Vec<Language> = langs.split(',').map(|x| Language::from_str(x).unwrap()).collect();
        LanguageDetectorBuilder::from_languages(&l)
    };
    if a[3] == "low" { b.with_low_accuracy_mode(); }
    if let Some(d) = a.get(5) { b.with_minimum_relative_distance(d.parse().unwrap()); }
    b.with_preloaded_language_models();
    let d = b.build();
    let lines: Vec<String> = texts.par_iter().map(|t| {
        let cv: Vec<(String, f64)> = d.compute_language_confidence_values(t.as_str())
            .into_iter().map(|(l, v)| (l.to_string(), v)).collect();
        let one = d.detect_language_of(t.as_str()).map(|l| l.to_string());
        let multi: Vec<(usize, usize, usize, String)> = d.detect_multiple_languages_of(t.as_str())
            .iter().map(|r| (r.start_index(), r.end_index(), r.word_count(), r.language().to_string())).collect();
        serde_json::json!({ "cv": cv, "one": one, "multi": multi }).to_string()
    }).collect();
    let mut f = std::io::BufWriter::new(std::fs::File::create(&a[2]).unwrap());
    for l in lines { writeln!(f, "{l}").unwrap(); }
}
