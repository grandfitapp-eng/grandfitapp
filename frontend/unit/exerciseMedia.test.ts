import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { isMotionUrl, motionThumbUrl } from '../src/lib/utils/exerciseMedia.ts';

test('todo exercício do catálogo tem demonstração própria', () => {
  const file = new URL('../../backend/data/workout_exercises_br.json', import.meta.url);
  const catalog: { slug: string; media_url: string | null; poster_url: string | null }[] = JSON.parse(readFileSync(file, 'utf8'));
  assert.deepEqual(catalog.filter((e) => !isMotionUrl(e.media_url) || !isMotionUrl(e.poster_url)).map((e) => e.slug), []);
});

test('foto antiga guardada no aparelho continua com o próprio endereço', () => {
  const photo = '/media/exercises/donkey-calf-raises.webp';
  assert.equal(motionThumbUrl(photo), photo);
  assert.equal(motionThumbUrl('/media/exercises/x-motion-0123abcd.webp'), '/media/exercises/x-motion-0123abcd-mini.webp');
  assert.equal(motionThumbUrl(null), null);
});
