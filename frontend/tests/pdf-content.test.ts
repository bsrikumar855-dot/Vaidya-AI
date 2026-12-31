// @vitest-environment node
import { expect, it, vi } from "vitest";
import { PdfPreviewTooLarge, readPdfContent } from "@/features/documents/pdf-content";

it("preserves the bytes of a streamed PDF", async () => {
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      controller.enqueue(Uint8Array.of(37, 80, 68));
      controller.enqueue(Uint8Array.of(70, 0, 255));
      controller.close();
    },
  });
  await expect(readPdfContent(new Response(stream))).resolves.toEqual(Uint8Array.of(37, 80, 68, 70, 0, 255));
});

it("cancels a response whose advertised size exceeds the PDF limit", async () => {
  const cancel = vi.fn();
  const stream = new ReadableStream<Uint8Array>({ cancel });
  const response = new Response(stream, { headers: { "content-length": String(50 * 1024 * 1024 + 1) } });

  await expect(readPdfContent(response)).rejects.toBeInstanceOf(PdfPreviewTooLarge);
  expect(cancel).toHaveBeenCalledOnce();
});

it("does not trust a small advertised length when actual bytes exceed the PDF limit", async () => {
  let produced = 0;
  const cancel = vi.fn();
  const block = new Uint8Array(1024 * 1024);
  const stream = new ReadableStream<Uint8Array>({
    pull(controller) {
      produced += 1;
      controller.enqueue(block);
    },
    cancel,
  });

  await expect(readPdfContent(new Response(stream, { headers: { "content-length": "10" } })))
    .rejects.toBeInstanceOf(PdfPreviewTooLarge);
  expect(cancel).toHaveBeenCalledOnce();
  expect(produced).toBeLessThanOrEqual(52);
});
