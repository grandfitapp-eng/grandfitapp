import type { MealSlot } from '../types';

const HOLD_MS = 320;
const SLOP_PX = 8;
const EDGE_PX = 64;

/** Copia a lista com o item `from` na posição `to`. */
export function moved<T>(list: T[], from: number, to: number): T[] {
  const copy = [...list];
  copy.splice(to, 0, ...copy.splice(from, 1));
  return copy;
}

/** `ids` é a nova ordem das que estão na tela. As apagadas ficam no lugar em que estavam. */
export function reordered(meals: MealSlot[], ids: string[]): MealSlot[] {
  const next = ids.flatMap((id) => meals.find((m) => m.id === id) ?? []);
  return meals
    .map((m) => (ids.includes(m.id) ? next.shift()! : m))
    .map((m, i) => ({ ...m, sortOrder: i + 1 }));
}

/**
 * Segurar e arrastar os filhos diretos de `list`. Rolar a tela e tocar nos botões continuam iguais:
 * o arraste só começa depois de segurar parado. Quem não consegue arrastar usa as setas em `Organizar`.
 */
export function reorderable(list: HTMLElement, onMove: (from: number, to: number) => void): () => void {
  let hold: ReturnType<typeof setTimeout> | undefined;
  let frame = 0;
  let pointer = { id: -1, x: 0, y: 0 };
  let startY = 0;
  let drag: {
    row: HTMLElement;
    rows: HTMLElement[];
    boxes: Array<{ top: number; height: number }>;
    from: number;
    to: number;
    scroller: Element;
    scrollStart: number;
  } | null = null;

  const scrollerOf = (el: HTMLElement): Element => {
    for (let node = el.parentElement; node; node = node.parentElement) {
      if (/auto|scroll/.test(getComputedStyle(node).overflowY) && node.scrollHeight > node.clientHeight) return node;
    }
    return document.scrollingElement ?? document.documentElement;
  };

  function pick(row: HTMLElement) {
    const rows = [...list.children] as HTMLElement[];
    const from = rows.indexOf(row);
    if (rows.length < 2 || from < 0) return;
    const scroller = scrollerOf(list);
    const boxes = rows.map((r) => {
      const { top, height } = r.getBoundingClientRect();
      return { top, height };
    });
    try {
      list.setPointerCapture(pointer.id);
    } catch {
      return; // o dedo já saiu da tela
    }
    drag = { row, rows, boxes, from, to: from, scroller, scrollStart: scroller.scrollTop };
    startY = pointer.y;
    const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
    for (const r of rows) {
      r.style.transition = r === row || still ? 'none' : 'transform 180ms cubic-bezier(0.22, 1, 0.36, 1)';
    }
    Object.assign(row.style, {
      position: 'relative',
      zIndex: '2',
      background: 'var(--bg-surface)',
      boxShadow: '0 0 0 1.5px var(--accent), 0 10px 24px -8px oklch(0.12 0.02 260 / 0.35)',
      borderRadius: '16px'
    });
    navigator.vibrate?.(12);
    frame = requestAnimationFrame(follow);
  }

  function follow() {
    if (!drag) return;
    const { row, rows, boxes, from, scroller, scrollStart } = drag;
    const page = scroller === document.scrollingElement;
    const view = page ? { top: 0, bottom: innerHeight - 80 } : scroller.getBoundingClientRect();
    if (pointer.y < view.top + EDGE_PX) scroller.scrollTop -= 7;
    else if (pointer.y > view.bottom - EDGE_PX) scroller.scrollTop += 7;

    const last = boxes[boxes.length - 1];
    const own = boxes[from];
    const wanted = pointer.y - startY + scroller.scrollTop - scrollStart;
    const dy = Math.min(Math.max(wanted, boxes[0].top - own.top), last.top + last.height - own.top - own.height);
    row.style.transform = `translateY(${dy}px)`;

    // Passa da vizinha quando a borda da frente cruza o meio dela.
    let to = from;
    while (to < boxes.length - 1 && own.top + own.height + dy > boxes[to + 1].top + boxes[to + 1].height / 2) to++;
    while (to > 0 && own.top + dy < boxes[to - 1].top + boxes[to - 1].height / 2) to--;
    if (to !== drag.to) navigator.vibrate?.(6);
    drag.to = to;
    rows.forEach((r, i) => {
      if (r === row) return;
      const shift = i > from && i <= to ? -own.height : i < from && i >= to ? own.height : 0;
      r.style.transform = shift ? `translateY(${shift}px)` : '';
    });
    frame = requestAnimationFrame(follow);
  }

  function finish(keep: boolean) {
    clearTimeout(hold);
    hold = undefined;
    if (!drag) return;
    cancelAnimationFrame(frame);
    const { rows, from, to } = drag;
    drag = null;
    for (const r of rows) {
      for (const p of ['transition', 'transform', 'position', 'z-index', 'background', 'box-shadow', 'border-radius']) {
        r.style.removeProperty(p);
      }
    }
    // Soltar o dedo não pode abrir a refeição.
    const swallow = (e: Event) => {
      e.stopPropagation();
      e.preventDefault();
    };
    addEventListener('click', swallow, { capture: true, once: true });
    setTimeout(() => removeEventListener('click', swallow, { capture: true }), 60);
    if (keep && from !== to) onMove(from, to);
  }

  const down = (e: PointerEvent) => {
    if (!e.isPrimary || e.button !== 0 || drag) return;
    let row = e.target as HTMLElement | null;
    while (row && row.parentElement !== list) row = row.parentElement;
    if (!row) return;
    pointer = { id: e.pointerId, x: e.clientX, y: e.clientY };
    startY = e.clientY;
    const picked = row;
    clearTimeout(hold);
    hold = setTimeout(() => pick(picked), HOLD_MS);
  };
  const move = (e: PointerEvent) => {
    if (e.pointerId !== pointer.id) return;
    if (!drag && Math.hypot(e.clientX - pointer.x, e.clientY - startY) > SLOP_PX) clearTimeout(hold);
    if (drag) pointer.y = e.clientY;
  };
  const up = () => finish(true);
  const cancel = () => finish(false);
  const key = (e: KeyboardEvent) => {
    if (drag && e.key === 'Escape') {
      e.stopPropagation();
      cancel();
    }
  };
  /** Enquanto arrasta, a página não rola e o menu de toque longo não abre. */
  const block = (e: Event) => {
    if (drag) e.preventDefault();
  };

  list.style.userSelect = 'none';
  list.style.setProperty('-webkit-user-select', 'none');
  list.style.setProperty('-webkit-touch-callout', 'none');
  list.addEventListener('pointerdown', down);
  list.addEventListener('pointermove', move);
  list.addEventListener('pointerup', up);
  list.addEventListener('pointercancel', cancel);
  list.addEventListener('touchmove', block, { passive: false });
  list.addEventListener('contextmenu', block);
  addEventListener('keydown', key, true);
  return () => {
    finish(false);
    list.removeEventListener('pointerdown', down);
    list.removeEventListener('pointermove', move);
    list.removeEventListener('pointerup', up);
    list.removeEventListener('pointercancel', cancel);
    list.removeEventListener('touchmove', block);
    list.removeEventListener('contextmenu', block);
    removeEventListener('keydown', key, true);
  };
}
