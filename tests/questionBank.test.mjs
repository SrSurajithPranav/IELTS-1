import test from 'node:test';
import assert from 'node:assert/strict';
import { normalizeTrainingBankData } from '../src/data/questionBankUtils.js';
import {
  READING_QUESTIONS,
  LISTENING_QUESTIONS,
  WRITING_QUESTIONS,
  SPEAKING_QUESTIONS,
  ALL_QUESTIONS,
} from '../src/data/questionBank.js';

test('normalizeTrainingBankData flattens object-based training bank payloads', () => {
  const payload = {
    reading: [{ id: 1, question: 'Q1' }],
    listening: [{ id: 2, question: 'Q2' }],
  };

  const result = normalizeTrainingBankData(payload);

  assert.equal(result.length, 2);
  assert.deepEqual(result.map((item) => item.id), [1, 2]);
});

test('questionBank exports non-empty clean IELTS sections without template garbage', () => {
  for (const [name, list] of [
    ['reading', READING_QUESTIONS],
    ['listening', LISTENING_QUESTIONS],
    ['writing', WRITING_QUESTIONS],
    ['speaking', SPEAKING_QUESTIONS],
  ]) {
    assert.ok(list.length >= 3, `${name} should have at least 3 curated items`);
    for (const item of list) {
      assert.ok(item.q && item.q.length >= 15);
      assert.ok(Array.isArray(item.opts) && item.opts.length >= 2);
      assert.ok(!/analysis phase|verified-\d+|context set \d+/i.test(item.q));
    }
  }
  assert.ok(ALL_QUESTIONS.length >= 35);
});
