// Splits a review into segments and tags the words LIME gave a weight to.
// LIME splits on non-word characters and is case-sensitive, so we do the same.
export function highlight(text, explanation) {
  const weights = new Map(explanation)
  return text.split(/([\p{L}\p{N}_]+)/u).filter(Boolean).map(part => {
    const weight = weights.get(part)
    return { text: part, tone: weight == null || weight === 0 ? null : weight > 0 ? 'pos' : 'neg', weight }
  })
}
