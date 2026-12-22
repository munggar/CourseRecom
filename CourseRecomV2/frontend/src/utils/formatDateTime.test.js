import assert from 'node:assert/strict';
import test from 'node:test';
import { PROGRAM_INTERESTS, canonicalizeInterests } from '../data/programInterests.js';
import { formatWibDateTime } from './formatDateTime.js';

test('STI presents exactly the two selected specialization labels', () => {
  assert.deepEqual(PROGRAM_INTERESTS['Sistem dan Teknologi Informasi'].options, [
    'Manajemen Sistem Informasi',
    'Kecerdasan Bisnis',
  ]);
});

test('legacy STI interest labels normalize to Manajemen Sistem Informasi', () => {
  assert.equal(canonicalizeInterests('Manajemen Teknologi Informasi'), 'Manajemen Sistem Informasi');
  assert.equal(canonicalizeInterests('Manajemen Sistem Informasi'), 'Manajemen Sistem Informasi');
});

test('timestamps display in WIB regardless of the host timezone', () => {
  assert.equal(formatWibDateTime('2026-01-01T00:00:00+00:00'), '1/1/2026, 07.00.00');
  assert.equal(formatWibDateTime('2026-12-22T16:49:00'), '22/12/2026, 23.49.00');
  assert.equal(formatWibDateTime('2026-12-22T23:49:00+07:00'), '22/12/2026, 23.49.00');
  assert.equal(formatWibDateTime('2026-12-22T17:01:00Z'), '23/12/2026, 00.01.00');
});
