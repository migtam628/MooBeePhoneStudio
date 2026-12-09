import {review} from './report.mjs';
import {reviewHardware} from './hardwareReport.mjs';

export const pages = Object.freeze(['home','host','android','servicing','report','recovery','cases','drivers']);
export function reviewEvidence(raw) {
  if (typeof raw !== 'string' || new TextEncoder().encode(raw).length > 1048576) throw Error('size');
  const value = JSON.parse(raw);
  if (value?.schema === 'moobee.hardware.inventory.v1') return {kind:'hardware', data:reviewHardware(raw)};
  return {kind:'diagnostic', data:review(raw)};
}
export const MAX_PACKAGE_BYTES = 32 * 1024 * 1024;
export async function digestPackage(file, cryptoProvider = globalThis.crypto) {
  if (!file || !Number.isSafeInteger(file.size) || file.size < 0 || file.size > MAX_PACKAGE_BYTES || !cryptoProvider?.subtle) throw Error('unavailable');
  const bytes = await file.arrayBuffer();
  if (bytes.byteLength !== file.size) throw Error('size');
  const hash = await cryptoProvider.subtle.digest('SHA-256', bytes);
  return Array.from(new Uint8Array(hash), x=>x.toString(16).padStart(2,'0')).join('');
}
export function compareDigest(actual, expected) {
  if (!/^[a-f0-9]{64}$/.test(actual) || typeof expected !== 'string' || !/^[a-f0-9]{64}$/i.test(expected.trim())) throw Error('reference');
  return actual === expected.trim().toLowerCase();
}
