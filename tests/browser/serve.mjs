// Serves dist/ on 127.0.0.1 with the edge's response headers (edge-headers.json), the way CloudFront does: index.html
// for "/", the site's 404.html with status 404 for a missing file, and a file without a suffix (the clean address of a
// legal page, /privacy) as HTML, the content type the deploy uploads it with. Test helper only (no dependency, Node 22).
// "upgrade-insecure-requests" is dropped here: it would upgrade the local http:// requests; it restricts nothing that
// the other directives allow, so the check stays the production policy.
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";

const here = fileURLToPath(new URL(".", import.meta.url));
const dist = join(here, "..", "..", process.env.SITE_DIST || "dist");
const port = Number(process.env.PORT || 4178);
const edge = JSON.parse(await readFile(join(here, "edge-headers.json"), "utf8")).headers;
const headers = { ...edge };
headers["Content-Security-Policy"] = edge["Content-Security-Policy"]
  .split(";").map((d) => d.trim()).filter((d) => d && d !== "upgrade-insecure-requests").join("; ");

const TYPES = {
  ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8",
  ".png": "image/png", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8",
};

createServer(async (req, res) => {
  const path = decodeURIComponent(new URL(req.url, "http://localhost").pathname);
  const rel = normalize(path === "/" ? "/index.html" : path).replace(/^([/\\])+/, "");
  if (rel.startsWith("..")) { res.writeHead(400); res.end(); return; }
  try {
    const body = await readFile(join(dist, rel));
    res.writeHead(200, { ...headers, "Content-Type": (extname(rel) === "" ? TYPES[".html"] : TYPES[extname(rel)]) || "application/octet-stream" });
    res.end(body);
  } catch {
    const body = await readFile(join(dist, "404.html"));
    res.writeHead(404, { ...headers, "Content-Type": TYPES[".html"] });
    res.end(body);
  }
}).listen(port, "127.0.0.1", () => console.log(`serving ${dist} on http://127.0.0.1:${port}`));
