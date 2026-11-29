export type Redirect = { slug: string; url: string; label?: string };

export const HOME_URL = "https://dar4datascience.com";

const ALLOWED_KEYS = new Set(["slug", "url", "label"]);
const SLUG_PATTERN = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const MAX_SLUG_LENGTH = 64;

function isValidUrl(value: string): boolean {
  try {
    const parsed = new URL(value);
    return parsed.protocol === "https:" || parsed.protocol === "http:";
  } catch {
    return false;
  }
}

export function validateRedirects(data: unknown): string[] {
  if (!Array.isArray(data)) {
    return ["top level must be an array"];
  }
  if (data.length === 0) {
    return ["top level array must not be empty"];
  }

  const errors: string[] = [];
  const seen = new Set<string>();

  data.forEach((entry: unknown, index) => {
    if (typeof entry !== "object" || entry === null || Array.isArray(entry)) {
      errors.push(`entry ${index}: must be an object`);
      return;
    }
    const record = entry as Record<string, unknown>;
    const slug = record.slug;
    const name = typeof slug === "string" ? slug : "?";
    const fail = (message: string) => errors.push(`entry ${index} ("${name}"): ${message}`);

    for (const key of Object.keys(record)) {
      if (!ALLOWED_KEYS.has(key)) fail(`unknown key "${key}"`);
    }

    if (typeof slug !== "string") {
      fail("slug must be a string");
    } else {
      if (slug.length < 1 || slug.length > MAX_SLUG_LENGTH || !SLUG_PATTERN.test(slug)) {
        fail(`invalid slug (must match ${SLUG_PATTERN.source}, length 1-${MAX_SLUG_LENGTH})`);
      }
      if (seen.has(slug)) fail("duplicate slug");
      seen.add(slug);
    }

    if (typeof record.url !== "string") {
      fail("url must be a string");
    } else if (!isValidUrl(record.url)) {
      fail("url must be an absolute http(s) URL");
    }

    if (record.label !== undefined && typeof record.label !== "string") {
      fail("label must be a string");
    }
  });

  return errors;
}

export function buildTable(entries: Redirect[]): Map<string, string> {
  return new Map(entries.map((entry) => [entry.slug, entry.url]));
}

function extractSlug(pathname: string): string | null {
  let path = pathname.replace(/^\//, "").replace(/\/$/, "");
  try {
    path = decodeURIComponent(path);
  } catch {
    return null;
  }
  return path.toLowerCase();
}

function redirect(location: string, noStore: boolean): Response {
  const headers = new Headers({ Location: location });
  if (noStore) headers.set("Cache-Control", "no-store");
  return new Response(null, { status: 302, headers });
}

export function handleRequest(request: Request, table: Map<string, string>): Response {
  if (request.method !== "GET" && request.method !== "HEAD") {
    return new Response("Method Not Allowed", {
      status: 405,
      headers: { Allow: "GET, HEAD", "Content-Type": "text/plain; charset=utf-8" },
    });
  }

  const slug = extractSlug(new URL(request.url).pathname);
  if (slug === "") return redirect(HOME_URL, true);

  const target = slug === null ? undefined : table.get(slug);
  if (target !== undefined) return redirect(target, true);

  return new Response("Not Found", {
    status: 404,
    headers: { "Content-Type": "text/plain; charset=utf-8" },
  });
}
