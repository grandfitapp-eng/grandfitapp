/**
 * Demonstrações próprias do GrandFit (`scripts/exercise_motion`). Fotos só restam no que o aparelho já tinha guardado.
 * O código do arquivo entra na busca porque há exercício com "motion" no próprio nome.
 */
const MOTION_FILE = /-motion-[0-9a-f]{8}(-mini|-poster)?\.webp$/;

export function isMotionUrl(url: string | null): boolean {
  return url !== null && MOTION_FILE.test(url);
}

/** Nas listas, a demonstração própria tem uma versão leve; as fotos usam o mesmo arquivo. */
export function motionThumbUrl(url: string | null): string | null {
  return url && isMotionUrl(url) ? url.replace(/\.webp$/, '-mini.webp') : url;
}
