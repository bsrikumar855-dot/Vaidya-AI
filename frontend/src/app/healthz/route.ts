/** Container liveness for the web process only. It says nothing about the backend. */
export const dynamic = "force-dynamic";

export function GET() {
  return Response.json({ status: "ok" });
}
