import { act, renderHook, waitFor } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { useImportProgress } from "@/hooks/useSSE";
import { api } from "@/services/api";
import type { ArchiveImportProgress } from "@/types";

vi.mock("@/services/api", () => ({ api: { getImportProgress: vi.fn() } }));

it("ignores an unfinished poll from the previous upload", async () => {
  const pending = { status: "pending", current: 0, total: 0, percent: 0, message: null } as const;
  const current = { ...pending, status: "complete", percent: 100, message: "Second run" } as const;
  let finishOldPoll!: (value: ArchiveImportProgress) => void;
  const oldPoll = new Promise<ArchiveImportProgress>((resolve) => { finishOldPoll = resolve; });
  vi.mocked(api.getImportProgress).mockReturnValueOnce(oldPoll).mockResolvedValueOnce(current);

  const { result, rerender } = renderHook(({ upload }) => useImportProgress(upload), {
    initialProps: { upload: { ...pending } },
  });
  rerender({ upload: { ...pending } });
  await waitFor(() => expect(result.current).toEqual(current));
  await act(async () => { finishOldPoll({ ...current, message: "Old run" }); });
  expect(result.current).toEqual(current);
});
