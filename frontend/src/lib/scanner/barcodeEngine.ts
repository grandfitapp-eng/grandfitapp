export interface BarcodeEngine {
  decodeFromVideo: (video: HTMLVideoElement) => Promise<string | null>;
  mode: 'native' | 'wasm';
}

interface NativeBarcodeDetector {
  detect: (source: ImageBitmapSource) => Promise<Array<{ rawValue?: string }>>;
}

declare global {
  interface Window {
    BarcodeDetector?: new (opts: { formats: string[] }) => NativeBarcodeDetector;
  }
}

/**
 * Lazy-loaded barcode engine (T-601).
 * Prefers native BarcodeDetector (0 KB on Android Chrome) and dynamically imports
 * zxing-wasm/reader only on browsers without native support (e.g., iOS Safari).
 */
export async function createBarcodeEngine(): Promise<BarcodeEngine> {
  if (typeof window !== 'undefined' && 'BarcodeDetector' in window && window.BarcodeDetector) {
    try {
      const detector = new window.BarcodeDetector({
        formats: ['ean_13', 'ean_8', 'upc_a', 'upc_e']
      });
      return {
        mode: 'native',
        async decodeFromVideo(video: HTMLVideoElement): Promise<string | null> {
          if (video.readyState < 2 || video.videoWidth === 0) return null;
          const hits = await detector.detect(video);
          const code = hits[0]?.rawValue?.replace(/\D/g, '') ?? '';
          return code.length >= 8 && code.length <= 14 ? code : null;
        }
      };
    } catch {
      // Fall through to zxing-wasm
    }
  }

  // Dynamic import keeps zxing-wasm 100% out of initial JS bundle!
  const { readBarcodes } = await import('zxing-wasm/reader');
  const canvas = document.createElement('canvas');
  const ctx = canvas.getContext('2d', { willReadFrequently: true });

  return {
    mode: 'wasm',
    async decodeFromVideo(video: HTMLVideoElement): Promise<string | null> {
      if (!ctx || video.readyState < 2 || video.videoWidth === 0) return null;
      const w = Math.min(video.videoWidth, 640);
      const h = Math.round((video.videoHeight / video.videoWidth) * w);
      canvas.width = w;
      canvas.height = h;
      ctx.drawImage(video, 0, 0, w, h);
      const imgData = ctx.getImageData(0, 0, w, h);
      const results = await readBarcodes(imgData, {
        formats: ['EAN-13', 'EAN-8', 'UPC-A', 'UPC-E'],
        tryHarder: false,
        maxNumberOfSymbols: 1
      });
      const raw = results[0]?.text?.replace(/\D/g, '') ?? '';
      return raw.length >= 8 && raw.length <= 14 ? raw : null;
    }
  };
}
