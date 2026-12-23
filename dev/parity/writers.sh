#!/bin/bash
# dev/parity/writers.sh: lets lingua-rs and the port write the same model and test data files and compares them.
# Trained values may differ in the last bit (`ln`), which fstdump allows. Takes about a minute.
set -euo pipefail
cd "$(dirname "$0")/../.."
data=$PWD/out/lingua-rs/language-models
writer=out/target/release/writer
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT

out/lingua-cli rebuild out/models.bin
while read -r code name class; do
  text=$data/$code/testdata/sentences.txt
  lines=$(awk 'END { print NR }' "$text")  # lingua-rs never returns when asked for more lines than there are
  mkdir -p "$tmp"/{rust,blood}/{train,testdata}/"$code"
  $writer train "$text" "$tmp/rust/train/$code" "$name" "$class"
  out/lingua-cli train "$text" "$tmp/blood/train/$code" "$class"
  echo -n "$name, trained: "; out/target/release/fstdump "$tmp"/{rust,blood}/train/"$code"/ngrams.fst
  $writer testdata "$text" "$tmp/rust/testdata/$code" "$class" "$lines"
  out/lingua-cli testdata "$text" "$tmp/blood/testdata/$code" "$class" "$lines"
done <<'LANGUAGES'
de German \p{L}
ru Russian \p{Cyrillic}
ja Japanese \p{Hiragana}\p{Katakana}\p{Han}
hi Hindi \p{L}
tr Turkish \p{L}
LANGUAGES
diff -r "$tmp"/{rust,blood}/testdata && echo "test data files: identical"

mkdir -p "$tmp"/{rust,blood}/{common,unique}
$writer mostcommon "$tmp/rust/common" 25 German,Russian,Japanese,Hindi,Turkish
out/lingua-cli mostcommon "$data" "$tmp/blood/common" 25 German,Russian,Japanese,Hindi,Turkish
diff -r "$tmp"/{rust,blood}/common && echo "most common ngrams: identical"
$writer unique "$data" "$tmp/rust/unique"
out/lingua-cli unique out/models.bin "$tmp/blood/unique"
diff -r "$tmp"/{rust,blood}/unique && echo "unique ngrams: identical"
