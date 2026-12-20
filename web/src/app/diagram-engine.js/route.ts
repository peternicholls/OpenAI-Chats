import { readFile } from "node:fs/promises";
import path from "node:path";

// Keep the diagram engine out of the main client bundle and the transcript DOM.
export const dynamic = "force-static";

export async function GET() {
    const engine = await readFile(path.join(process.cwd(), "node_modules/mermaid/dist/mermaid.min.js"));
    return new Response(new Uint8Array(engine), {
        headers: { "Content-Type": "application/javascript", "X-Content-Type-Options": "nosniff" },
    });
}
