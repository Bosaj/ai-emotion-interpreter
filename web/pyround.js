// Python's round(x, n) for the values used here: half-to-even on exact binary ties,
// otherwise the exact decimal value rounded to n places (like Number#toFixed).
export function pyRound(x, n = 0) {
  const m = 10 ** n;
  const y = x * m;
  const t = Math.trunc(y);
  if (Math.abs(y - t) === 0.5 && (t + Math.sign(y) * 0.5) / m === x) {
    const even = t % 2 === 0 ? t : t + Math.sign(y);
    return (even / m) + 0;
  }
  return Number(x.toFixed(n)) + 0;
}
