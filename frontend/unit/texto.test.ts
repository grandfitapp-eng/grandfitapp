import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { test } from 'node:test';
import { servingText } from '../src/lib/utils/format.ts';

test('nenhuma tela corta nomes: o texto quebra a linha e aparece inteiro', () => {
  const src = new URL('../src/', import.meta.url);
  const cutting = /\btruncate\b|line-clamp|text-ellipsis|text-overflow/;
  const guilty = readdirSync(src, { recursive: true, encoding: 'utf8' })
    .filter((file) => /\.(svelte|css)$/.test(file))
    .filter((file) => cutting.test(readFileSync(new URL(file, src), 'utf8')));
  assert.deepEqual(guilty, []);
});

test('medidas em inglês aparecem em português', () => {
  const cases: Record<string, string> = {
    '1 portion (100 g)': '1 porção (100 g)',
    '2 portions (60g)': '2 porções (60 g)',
    '100gm': '100 g',
    '30.0g': '30 g',
    '12.5 g': '12,5 g',
    '200ML': '200 ml',
    '1 cup (200ml)': '1 xícara (200 ml)',
    '3 slices': '3 fatias',
    serving: 'porção',
    '1 porção (170 g)': '1 porção (170 g)',
    '1 colher de sopa (15 g)': '1 colher de sopa (15 g)',
    '1 unidade média (130 g)': '1 unidade média (130 g)',
    '1 lata (350 ml)': '1 lata (350 ml)',
    '1 fatia': '1 fatia'
  };
  for (const [label, expected] of Object.entries(cases)) assert.equal(servingText(label), expected);
});
