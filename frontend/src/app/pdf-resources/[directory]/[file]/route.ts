import { readFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";

const resolveInstalledPackage = createRequire(join(process.cwd(), "package.json")).resolve;
const pdfResources = dirname(resolveInstalledPackage("pdfjs-dist/package.json"));

export async function GET(_: Request, { params }: {
  params: Promise<{ directory: string; file: string }>;
}) {
  const { directory, file } = await params;
  const isCMap = directory === "cmaps" && /^[a-zA-Z0-9_-]+\.bcmap$/.test(file);
  const isFont = directory === "standard_fonts" && /^[a-zA-Z0-9_-]+\.(?:pfb|ttf)$/.test(file);
  if (!isCMap && !isFont) return new Response(null, { status: 404 });

  try {
    const bytes = await readFile(join(pdfResources, directory, file));
    return new Response(new Uint8Array(bytes), {
      headers: { "Content-Type": "application/octet-stream", "Cache-Control": "public, max-age=86400" },
    });
  } catch {
    return new Response(null, { status: 404 });
  }
}
