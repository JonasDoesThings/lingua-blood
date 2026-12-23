//! Timing twin of `lingua.cli bench`.
//! usage: bench <texts.json> <out.json> <high|low> <single|parallel> <warmup passes> <passes>
use lingua::LanguageDetectorBuilder;
use std::hint::black_box;
use std::time::Instant;

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let texts: Vec<String> = serde_json::from_slice(&std::fs::read(&a[1]).unwrap()).unwrap();
    let mut b = LanguageDetectorBuilder::from_all_languages();
    b.with_preloaded_language_models();
    if a[3] == "low" { b.with_low_accuracy_mode(); }
    let (warmup, passes): (usize, usize) = (a[5].parse().unwrap(), a[6].parse().unwrap());
    let started = Instant::now();
    let d = b.build();
    let build_ns = started.elapsed().as_nanos() as u64;
    let mut samples: Vec<u64> = Vec::with_capacity(passes * texts.len());
    let mut sink = 0.0f64;
    let refs: Vec<&str> = texts.iter().map(String::as_str).collect();
    for pass in 0..warmup + passes {
        if a[4] == "parallel" {
            let t0 = Instant::now();
            let r = d.compute_language_confidence_values_in_parallel(&refs);
            let dt = t0.elapsed().as_nanos() as u64;
            for v in &r { sink += v[0].1; }
            if pass >= warmup { samples.push(dt); }
        } else {
            for t in &refs {
                let t0 = Instant::now();
                let r = black_box(d.compute_language_confidence_values(black_box(*t)));
                let dt = t0.elapsed().as_nanos() as u64;
                sink += r[0].1;
                if pass >= warmup { samples.push(dt); }
            }
        }
    }
    std::fs::write(&a[2], serde_json::json!({ "build_ns": build_ns, "sink": sink, "samples": samples }).to_string()).unwrap();
}
