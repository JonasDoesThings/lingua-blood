//! lingua-rs' own writers, plus an independent unique-ngram check that needs little memory.
//! writer train <text> <out dir> <language> <class>
//! writer testdata <text> <out dir> <class> <max lines>
//! writer mostcommon <out dir> <amount> <languages, comma separated>
//! writer unique <language-models dir> <out dir>   (fst crate union, not lingua's HashSets)
use fst::{IntoStreamer, Streamer};
use lingua::*;
use std::path::Path;
use std::str::FromStr;

fn main() {
    let a: Vec<String> = std::env::args().collect();
    match a[1].as_str() {
        "train" => LanguageModelFilesWriter::create_and_write_language_model_files(Path::new(&a[2]), Path::new(&a[3]), Language::from_str(&a[4]).unwrap(), &a[5]).unwrap(),
        "testdata" => TestDataFilesWriter::create_and_write_test_data_files(Path::new(&a[2]), Path::new(&a[3]), &a[4], a[5].parse().unwrap()).unwrap(),
        "mostcommon" => {
            let l = a[4].split(',').map(|x| Language::from_str(x).unwrap()).collect();
            MostCommonNgramsWriter::create_and_write_most_common_ngram_files(Path::new(&a[2]), &l, a[3].parse().unwrap()).unwrap()
        }
        "unique" => {
            let mut langs: Vec<String> = std::fs::read_dir(&a[2]).unwrap().map(|e| e.unwrap()).filter(|e| e.path().join("models/ngrams.fst").exists()).map(|e| e.file_name().into_string().unwrap()).collect();
            langs.sort();
            let maps: Vec<fst::Map<Vec<u8>>> = langs.iter().map(|l| fst::Map::new(std::fs::read(Path::new(&a[2]).join(l).join("models/ngrams.fst")).unwrap()).unwrap()).collect();
            let mut out: Vec<fst::SetBuilder<Vec<u8>>> = langs.iter().map(|_| fst::SetBuilder::memory()).collect();
            let mut op = fst::map::OpBuilder::new();
            for m in &maps { op.push(m); }
            let mut s = op.union().into_stream();
            while let Some((k, v)) = s.next() { if v.len() == 1 { out[v[0].index].insert(k).unwrap(); } }
            for (l, b) in langs.iter().zip(out) {
                let d = Path::new(&a[3]).join(l);
                std::fs::create_dir_all(&d).unwrap();
                std::fs::write(d.join("unique-ngrams.fst"), b.into_inner().unwrap()).unwrap();
            }
        }
        _ => panic!("unknown command"),
    }
}
