import { describe, expect, it } from "vitest";

import { formatUtc, shortHash } from "./format";

describe("format helpers", () => {
  it("treats naive timestamps as UTC", () => {
    expect(formatUtc("2026-01-01T00:00:00")).toBe(
      new Intl.DateTimeFormat("zh-CN", { dateStyle: "medium", timeStyle: "medium" }).format(
        new Date("2026-01-01T00:00:00Z"),
      ),
    );
  });

  it("returns the original value for invalid timestamps", () => {
    expect(formatUtc("not-a-date")).toBe("not-a-date");
    expect(formatUtc("")).toBe("—");
  });

  it("shortens long hashes", () => {
    expect(shortHash("a".repeat(64))).toBe("aaaaaaaa…aaaaaa");
    expect(shortHash("abc")).toBe("abc");
  });
});
