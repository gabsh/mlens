// LIME always returns a fixed number of words, so on a short review filler words
// such as "the" come back with a weight close to zero. Keep only the words that
// reach a tenth of the strongest one.
const MIN_SHARE = 0.1

export function significantWords(explanation) {
  const max = Math.max(0, ...explanation.map(([, w]) => Math.abs(w)))
  return explanation
    .filter(([, w]) => w !== 0 && Math.abs(w) >= max * MIN_SHARE)
    .map(([word, weight]) => [word, weight, Math.abs(weight) / max])
}

// Splits a review into segments and tags the significant words.
// LIME splits on non-word characters and is case-sensitive, so we do the same.
export function highlight(text, explanation) {
  const words = new Map(significantWords(explanation).map(([word, weight, share]) => [word, { weight, share }]))
  return text.split(/([\p{L}\p{N}_]+)/u).filter(Boolean).map(part => {
    const found = words.get(part)
    return { text: part, tone: found ? (found.weight > 0 ? 'pos' : 'neg') : null, ...found }
  })
}
