import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { test } from 'node:test';

const src = new URL('../src/', import.meta.url);
const screens = readdirSync(src, { recursive: true, encoding: 'utf8' })
  .filter((file) => file.endsWith('.svelte'))
  .map((file) => ({ file, code: readFileSync(new URL(file, src), 'utf8').replace(/<!--[\s\S]*?-->|\/\*[\s\S]*?\*\//g, '') }));

/** O mesmo erro do mesmo campo, em formulários diferentes, precisa ter as mesmas palavras. */
const ALLOWED = [
  'Informe a altura em centímetros, como 176.',
  'Informe o peso em quilos, como 78,4.',
  'Digite os 6 dígitos enviados para o seu e-mail.',
  'A nova senha deve ter pelo menos 8 caracteres.'
];

test('o convite para criar conta existe em um lugar só', () => {
  const inviting = screens.filter(({ code }) => /<AccountInvite\b/.test(code)).map(({ file }) => file);
  assert.deepEqual(inviting, ['lib/screens/ProfileScreen.svelte']);
  const copies = screens.filter(({ code }) => /Cri(?:e|ar) (?:sua|uma) conta para/i.test(code)).map(({ file }) => file);
  assert.deepEqual(copies, [], 'explique o que a conta libera só no AccountInvite');
});

test('nenhuma frase aparece em duas telas', () => {
  const places = new Map<string, Set<string>>();
  for (const { file, code } of screens) {
    for (const [, text, single, double] of code.matchAll(/>([^<>{}]+)<|'([^'\n]+)'|"([^"\n]+)"/g)) {
      const phrase = (text ?? single ?? double).replace(/\s+/g, ' ').trim();
      const words = phrase.split(' ');
      if (words.length < 6 || !/^[A-ZÀ-Ú]/.test(phrase) || /[=;{}]/.test(phrase)) continue;
      places.set(phrase, (places.get(phrase) ?? new Set()).add(file));
    }
  }
  const repeated = [...places].filter(([phrase, files]) => files.size > 1 && !ALLOWED.includes(phrase));
  assert.deepEqual(repeated.map(([phrase, files]) => `${phrase} → ${[...files].join(', ')}`), []);
});
