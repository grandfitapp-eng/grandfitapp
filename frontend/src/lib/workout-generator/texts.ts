/** Textos do gerador de treinos. */
import type { Notice, PlannedExercise } from './generate';
import type { Accessory, Equipment, Goal, Level, Minutes, Part } from './rules';

export const PART_TEXT: Record<Part, { name: string; works: string; purpose: string }> = {
  chest: {
    name: 'Peito',
    works: 'o peito',
    purpose: 'Empurrar: uma porta, um carrinho, o próprio corpo do chão.'
  },
  back: { name: 'Costas', works: 'as costas', purpose: 'Puxar e carregar. Ajuda a sustentar a postura.' },
  shoulders: {
    name: 'Ombros',
    works: 'os ombros',
    purpose: 'Levantar e alcançar coisas acima da cabeça.'
  },
  biceps: { name: 'Bíceps', works: 'o bíceps', purpose: 'Dobrar o braço e trazer peso para perto.' },
  triceps: {
    name: 'Tríceps',
    works: 'o tríceps',
    purpose: 'Esticar o braço. Ajuda em tudo que é empurrar.'
  },
  forearms: {
    name: 'Antebraços',
    works: 'os antebraços',
    purpose: 'Segurar firme: sacola, barra, ferramenta.'
  },
  core: {
    name: 'Abdômen',
    works: 'o abdômen',
    purpose: 'Manter o tronco firme quando você se move ou carrega peso.'
  },
  quads: {
    name: 'Quadríceps',
    works: 'a frente da coxa',
    purpose: 'Frente da coxa: levantar da cadeira e subir escada.'
  },
  hamstrings: {
    name: 'Posterior de coxa',
    works: 'a parte de trás da coxa',
    purpose: 'Parte de trás da coxa: abaixar para pegar algo e correr.'
  },
  glutes: {
    name: 'Glúteos',
    works: 'os glúteos',
    purpose: 'Impulso do quadril para subir, caminhar e correr.'
  },
  calves: {
    name: 'Panturrilha',
    works: 'a panturrilha',
    purpose: 'Impulso do pé em cada passo e estabilidade do tornozelo.'
  }
};

export const EQUIPMENT_TEXT: Record<Equipment, string> = {
  bodyweight: 'Peso do corpo',
  dumbbell: 'Halteres',
  barbell: 'Barra',
  machine: 'Máquinas',
  cable: 'Polia',
  kettlebell: 'Kettlebell',
  band: 'Elástico',
  other: 'Outros acessórios'
};

export const ACCESSORY_TEXT: Record<Accessory, string> = {
  gym: 'Estrutura de academia',
  bench: 'Banco',
  incline_bench: 'Banco que inclina',
  pullup_bar: 'Barra fixa',
  dip_bars: 'Barras paralelas',
  anchor: 'Onde prender o elástico'
};
/** Ordem na tela. A estrutura de academia já inclui os demais. */
export const ACCESSORY_ORDER: readonly Accessory[] = [
  'gym',
  'bench',
  'incline_bench',
  'pullup_bar',
  'dip_bars',
  'anchor'
];

export const LEVEL_TEXT: Record<Level, { name: string; detail: string }> = {
  beginner: { name: 'Iniciante', detail: 'Estou começando ou voltando agora' },
  intermediate: { name: 'Intermediário', detail: 'Treino com frequência há mais de 6 meses' },
  advanced: { name: 'Avançado', detail: 'Treino há mais de 2 anos e domino os movimentos' }
};

export const GOAL_TEXT: Record<Goal, { name: string; short: string }> = {
  health: { name: 'Saúde e disposição', short: 'cuidar da saúde e ter mais disposição' },
  muscle: { name: 'Ganhar massa muscular', short: 'ganhar massa muscular' },
  strength: { name: 'Ganhar força', short: 'ganhar força' }
};

export const SHORTCUTS: readonly { name: string; parts: readonly Part[] }[] = [
  { name: 'Corpo inteiro', parts: ['quads', 'chest', 'back', 'hamstrings', 'shoulders', 'core', 'calves'] },
  { name: 'Parte de cima', parts: ['chest', 'back', 'shoulders', 'biceps', 'triceps'] },
  { name: 'Pernas e glúteos', parts: ['quads', 'hamstrings', 'glutes', 'calves'] }
];

export const SAFETY: readonly string[] = [
  'Aqueça por 5 minutos e faça a primeira série com pouco peso.',
  'Comece leve. Aumente o peso quando completar todas as repetições com facilidade, e termine cada série sentindo que ainda faria mais duas.',
  'Pare se sentir dor, tontura, enjoo ou falta de ar fora do normal, e procure um profissional de saúde.',
  'Se você tem alguma condição de saúde, está grávida ou voltando de uma lesão, converse com um profissional antes.',
  'Este treino é uma sugestão geral e não substitui a orientação de um profissional de Educação Física.'
];

export function joinList(words: readonly string[], last = 'e'): string {
  if (words.length < 2) return words[0] ?? '';
  return `${words.slice(0, -1).join(', ')} ${last} ${words[words.length - 1]}`;
}

const lower = (part: Part) => PART_TEXT[part].name.toLowerCase();

export function sameParts(a: readonly Part[], b: readonly Part[]): boolean {
  return a.length === b.length && a.every((p) => b.includes(p));
}

export function planTitle(chosen: readonly Part[], trained: readonly Part[], fullBody: boolean): string {
  if (fullBody) return 'Corpo inteiro';
  const shortcut = SHORTCUTS.find((s) => sameParts(s.parts, chosen));
  if (shortcut) return shortcut.name;
  const names = trained.map((p, i) => (i === 0 ? PART_TEXT[p].name : lower(p)));
  return names.length > 3 ? `${names.slice(0, 2).join(', ')} e mais ${names.length - 2}` : joinList(names);
}

export function planPurpose(trained: readonly Part[], fullBody: boolean, goal: Goal): string {
  const aim = `As séries e os descansos foram escolhidos para ${GOAL_TEXT[goal].short}.`;
  if (fullBody) {
    return `Este treino passa pelo corpo inteiro. É uma boa escolha para quem treina de duas a três vezes por semana. ${aim}`;
  }
  return `Este treino trabalha ${joinList(trained.map((p) => PART_TEXT[p].works))}. ${aim}`;
}

export function doseText(item: PlannedExercise): string {
  const unit = item.byTime ? 'segundos' : 'repetições';
  const side = item.isUnilateral ? ' de cada lado' : '';
  return `${item.sets} séries de ${item.repsMin} a ${item.repsMax} ${unit}${side}`;
}

export function restText(seconds: number): string {
  if (seconds < 120) return `Descanso de ${seconds} segundos`;
  return seconds % 60 === 0
    ? `Descanso de ${seconds / 60} minutos`
    : `Descanso de ${Math.floor(seconds / 60)} minutos e ${seconds % 60} segundos`;
}

/** Só o fato: nada de cobrança, e a pessoa decide se inclui. */
export function missedText(parts: readonly Part[]): string {
  return `Nos últimos 7 dias, você não fez exercícios de ${joinList(parts.map(lower), 'nem de')}.`;
}

export function includePartsText(parts: readonly Part[]): string {
  return `Incluir ${joinList(parts.map(lower))}`;
}

/** Frase de cada aviso. `minutes` é o tempo mostrado na tela, e `asked` o que a pessoa pediu. */
export function noticeText(
  notice: Notice,
  info: { equipment: readonly Equipment[]; level: Level; minutes: number; asked: Minutes; parts: readonly Part[] }
): string {
  switch (notice.kind) {
    case 'missing': {
      const using =
        info.equipment.length <= 2
          ? `só com ${joinList(info.equipment.map((e) => EQUIPMENT_TEXT[e].toLowerCase()))}`
          : 'com o que você marcou';
      return `Não há exercícios de ${joinList(notice.parts.map(lower), 'nem de')} ${using} no nível ${LEVEL_TEXT[info.level].name.toLowerCase()}.`;
    }
    case 'noTime':
      return `Em ${info.asked} minutos não coube ${joinList(notice.parts.map(lower), 'nem')}.`;
    case 'shorter': {
      const add = notice.add.length > 0 ? ` Para usar o tempo todo, some ${joinList(notice.add.map(lower), 'ou')}.` : '';
      const what = info.parts.length === 1 ? `Só ${lower(info.parts[0])} cabe` : 'Este treino cabe';
      return `${what} em cerca de ${info.minutes} minutos.${add}`;
    }
    case 'strengthNeedsLoad':
      return 'Para ganhar força, exercícios com peso ajudam mais do que só o peso do corpo.';
    case 'trainedRecently':
      return `Você treinou ${joinList(notice.parts.map(lower))} ${notice.days === 0 ? 'hoje' : 'ontem'}. Pode valer dar mais um dia de descanso.`;
  }
}
