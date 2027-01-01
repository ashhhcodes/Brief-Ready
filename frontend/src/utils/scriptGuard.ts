export const NON_LATIN_NOTICE =
  "Non-English script detected. BriefReady's hosted rules-only engine currently audits English briefs to preserve verbatim quote offsets. Paste an English version to audit — our offset_unit (unicode_code_point) is already built for future multilingual support.";

/** True only when text contains a Unicode letter outside the Latin script. */
export function hasSubstantiveNonLatinScript(text: string): boolean {
  for (const char of text) {
    if (/\p{L}/u.test(char) && !/\p{Script=Latin}/u.test(char)) return true;
  }
  return false;
}
