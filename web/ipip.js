// Port of IPIPBigFiveQuestionnaire.score_responses (src/emotion_ai/core.py).
import DATA from './data.js';
import { pyRound } from './pyround.js';

export const IPIP = DATA.ipip;

// Python prints floats like 3.0 with one decimal; match it in the prompt text.
const pyStr = (x) => (Number.isInteger(x) ? x.toFixed(1) : String(x));

export function scoreResponses(responses, language = 'en') {
  const bank = IPIP.banks[language];
  if (!bank) throw new Error(`language must be one of ${Object.keys(IPIP.banks).join(', ')}.`);
  const answers = Object.fromEntries(Object.entries(responses).map(([k, v]) => [String(k), v]));
  if (Object.keys(answers).length !== 50) throw new Error(`Expected 50 Likert responses (1..5), received ${Object.keys(answers).length}.`);
  const totals = Object.fromEntries(IPIP.factors.map((f) => [f, []]));
  for (const item of bank) {
    const val = answers[String(item.id)];
    if (![1, 2, 3, 4, 5].includes(val)) throw new Error(`Item ${item.id} score must be 1..5, got ${val}.`);
    totals[item.factor].push(item.reverse ? 6 - val : val);
  }
  const averages = Object.fromEntries(IPIP.factors.map((f) => [f, pyRound(totals[f].reduce((a, b) => a + b, 0) / totals[f].length, 2)]));
  let top = IPIP.factors[0];
  for (const f of IPIP.factors) if (averages[f] > averages[top]) top = f;
  return {
    factor_averages_1_to_5: averages,
    reflection_prompt: `Your self-reported ${IPIP.factorNames[top]} averaged ${pyStr(averages[top])}/5.0. How did that trait shape how you experienced today's communication moments?`,
  };
}
