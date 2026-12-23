export interface ConfidenceValue {
  language: string;
  value: number;
}
/** Offsets count characters (Unicode scalar values), as in lingua-rs, not UTF-16 units. */
export interface DetectionResult {
  startIndex: number;
  endIndex: number;
  wordCount: number;
  language: string;
}
export class LanguageDetectorBuilder {
  private constructor();
  free(): void;
  [Symbol.dispose](): void;
  static fromAllLanguages(): LanguageDetectorBuilder;
  static fromAllSpokenLanguages(): LanguageDetectorBuilder;
  static fromAllLanguagesWithArabicScript(): LanguageDetectorBuilder;
  static fromAllLanguagesWithCyrillicScript(): LanguageDetectorBuilder;
  static fromAllLanguagesWithDevanagariScript(): LanguageDetectorBuilder;
  static fromAllLanguagesWithLatinScript(): LanguageDetectorBuilder;
  static fromAllLanguagesWithout(...languages: string[]): LanguageDetectorBuilder;
  static fromLanguages(...languages: string[]): LanguageDetectorBuilder;
  static fromISOCodes6391(...isoCodes: string[]): LanguageDetectorBuilder;
  static fromISOCodes6393(...isoCodes: string[]): LanguageDetectorBuilder;
  withMinimumRelativeDistance(distance: number): LanguageDetectorBuilder;
  withPreloadedLanguageModels(): LanguageDetectorBuilder;
  withLowAccuracyMode(): LanguageDetectorBuilder;
  build(): LanguageDetector;
}
export class LanguageDetector {
  private constructor();
  free(): void;
  [Symbol.dispose](): void;
  detectLanguageOf(text: string): string | undefined;
  detectMultipleLanguagesOf(text: string): DetectionResult[];
  computeLanguageConfidenceValues(text: string): ConfidenceValue[];
  computeLanguageConfidence(text: string, language: string): number;
}
