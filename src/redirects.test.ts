import { describe, expect, it } from "vitest";
import redirectsData from "../redirects.json";
import { HOME_URL, handleRequest, validateRedirects } from "./redirects";

const YT = "https://www.youtube.com/watch?v=FGBhQbmPwH8&list=RDFGBhQbmPwH8&start_radio=1";
const table = new Map([["music", YT]]);
const valid = { slug: "music", url: "https://example.com/" };

describe("redirects.json", () => {
  it("is valid (gate before deploy)", () => {
    expect(validateRedirects(redirectsData)).toEqual([]);
  });
});

describe("validateRedirects", () => {
  it("accepts an entry without label", () => {
    expect(validateRedirects([valid])).toEqual([]);
  });

  it("accepts an entry with label", () => {
    expect(validateRedirects([{ ...valid, label: "Music" }])).toEqual([]);
  });

  it.each([
    ["non-array", { slug: "a", url: "https://a.com" }],
    ["empty array", []],
    ["missing url", [{ slug: "music" }]],
    ["javascript url", [{ slug: "music", url: "javascript:alert(1)" }]],
    ["relative url", [{ slug: "music", url: "/foo" }]],
    ["empty url", [{ slug: "music", url: "" }]],
    ["uppercase slug", [{ slug: "Music", url: "https://a.com" }]],
    ["slash in slug", [{ slug: "a/b", url: "https://a.com" }]],
    ["dot in slug", [{ slug: "a.b", url: "https://a.com" }]],
    ["leading hyphen slug", [{ slug: "-a", url: "https://a.com" }]],
    ["slug too long", [{ slug: "a".repeat(65), url: "https://a.com" }]],
    ["duplicate slugs", [valid, valid]],
    ["unknown key", [{ slug: "music", URL: "https://a.com" }]],
    ["non-string label", [{ ...valid, label: 5 }]],
  ])("rejects %s", (_name, data) => {
    expect(validateRedirects(data).length).toBeGreaterThan(0);
  });

  it("names the entry index and slug", () => {
    const errors = validateRedirects([valid, { slug: "poemz", url: "https://a.com" }, valid]);
    expect(errors).toEqual(['entry 2 ("music"): duplicate slug']);
  });
});

describe("handleRequest", () => {
  const get = (path: string, method = "GET") =>
    handleRequest(new Request(`https://redirects.dar4datascience.com${path}`, { method }), table);

  it("redirects a known slug with the exact target", () => {
    const res = get("/music");
    expect(res.status).toBe(302);
    expect(res.headers.get("Location")).toBe(YT);
    expect(res.headers.get("Cache-Control")).toBe("no-store");
  });

  it.each(["/Music", "/music/", "/music?x=1"])("normalises %s", (path) => {
    const res = get(path);
    expect(res.status).toBe(302);
    expect(res.headers.get("Location")).toBe(YT);
    expect(res.headers.get("Cache-Control")).toBe("no-store");
  });

  it("handles HEAD", () => {
    expect(get("/music", "HEAD").status).toBe(302);
  });

  it("redirects root to the home page", () => {
    const res = get("/");
    expect(res.status).toBe(302);
    expect(res.headers.get("Location")).toBe(HOME_URL);
  });

  it.each(["/nope", "/music/extra", "/%E0%A4%A"])("404s for %s", async (path) => {
    const res = get(path);
    expect(res.status).toBe(404);
    expect(res.headers.get("Content-Type")).toBe("text/plain; charset=utf-8");
    expect(await res.text()).toBe("Not Found");
  });

  it("405s for POST", () => {
    const res = get("/music", "POST");
    expect(res.status).toBe(405);
    expect(res.headers.get("Allow")).toBe("GET, HEAD");
  });
});
