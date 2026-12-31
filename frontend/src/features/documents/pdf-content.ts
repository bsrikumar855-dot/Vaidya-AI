const MAX_PDF_BYTES = 50 * 1024 * 1024;

export class PdfPreviewTooLarge extends Error {}

export async function readPdfContent(response: Response): Promise<Uint8Array<ArrayBuffer>> {
  if (Number(response.headers.get("content-length")) > MAX_PDF_BYTES) {
    void response.body?.cancel().catch(() => undefined);
    throw new PdfPreviewTooLarge();
  }
  const reader = response.body?.getReader();
  if (!reader) return new Uint8Array();

  let data = new Uint8Array();
  let size = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      const nextSize = size + value.byteLength;
      if (nextSize > MAX_PDF_BYTES) {
        void reader.cancel().catch(() => undefined);
        throw new PdfPreviewTooLarge();
      }
      if (nextSize > data.length) {
        const expanded = new Uint8Array(Math.min(MAX_PDF_BYTES, Math.max(nextSize, data.length * 2)));
        expanded.set(data);
        data = expanded;
      }
      data.set(value, size);
      size = nextSize;
    }
  } finally {
    reader.releaseLock();
  }

  return data.subarray(0, size);
}
