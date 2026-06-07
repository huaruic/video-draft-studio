import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { App } from "./App";

vi.stubGlobal(
  "fetch",
  vi.fn(() =>
    Promise.resolve({
      ok: true,
      json: () => Promise.resolve([])
    })
  )
);

describe("App", () => {
  it("renders the upload workspace", async () => {
    render(<App />);
    expect(await screen.findByText("Video Draft Studio")).toBeInTheDocument();
    expect(screen.getByText("拖入视频或音频")).toBeInTheDocument();
    expect(screen.getByText("语言策略")).toBeInTheDocument();
  });
});
