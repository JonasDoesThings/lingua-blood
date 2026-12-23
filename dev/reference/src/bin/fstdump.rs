//! fstdump <a.fst> <b.fst>: compares two FST maps with f64 values. Fails if the keys differ, or a value by more than 1 ulp.
use fst::Streamer;

fn read(path: &str) -> Vec<(Vec<u8>, u64)> {
    let map = fst::Map::new(std::fs::read(path).unwrap()).unwrap();
    let mut entries = vec![];
    let mut stream = map.stream();
    while let Some((key, value)) = stream.next() { entries.push((key.to_vec(), value)); }
    entries
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let (x, y) = (read(&a[1]), read(&a[2]));
    let same_keys = x.iter().map(|e| &e.0).eq(y.iter().map(|e| &e.0));
    let ulps: Vec<u64> = x.iter().zip(&y).map(|(p, q)| p.1.abs_diff(q.1)).filter(|d| *d > 0).collect();
    let worst = ulps.iter().max().copied().unwrap_or(0);
    println!("{} and {} ngrams, {}, {} values differ, by at most {worst} ulp", x.len(), y.len(), if same_keys { "the same" } else { "NOT THE SAME" }, ulps.len());
    if !same_keys || worst > 1 { std::process::exit(1); }
}
