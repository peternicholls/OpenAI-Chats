import { act, fireEvent, render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { afterEach, expect, it, vi } from "vitest";
import { ImportDialog } from "@/components/import/ImportDialog";
import { queryKeys } from "@/hooks/queryKeys";
import { api } from "@/services/api";
import { toast } from "sonner";

vi.mock("@/services/api", () => ({
  api: { uploadArchiveWithProgress: vi.fn(), getImportProgress: vi.fn() },
}));
vi.mock("sonner", () => ({ toast: { success: vi.fn(), error: vi.fn() } }));

afterEach(() => vi.useRealTimers());

it("handles two accepted imports whose first poll is already complete", async () => {
  vi.useFakeTimers();
  const pending = { status: "pending", current: 0, total: 0, percent: 0, message: null } as const;
  const complete = { status: "complete", current: 1, total: 1, percent: 100 } as const;
  const delta = { conversations_added: 1, conversations_updated: 0,
    conversations_unchanged: 0, messages_added: 2, no_changes: false };
  vi.mocked(api.uploadArchiveWithProgress).mockImplementation(async () => ({ ...pending }));
  vi.mocked(api.getImportProgress)
    .mockResolvedValueOnce({ ...complete, message: "Archive refresh complete.", delta })
    .mockResolvedValueOnce({ ...complete, message: "No changes to the archive.", delta: {
      ...delta, conversations_added: 0, conversations_unchanged: 1, messages_added: 0, no_changes: true,
    } });
  const client = new QueryClient();
  const invalidate = vi.spyOn(client, "invalidateQueries");
  render(<QueryClientProvider client={client}><ImportDialog /></QueryClientProvider>);
  fireEvent.click(screen.getByRole("button", { name: "Import Archive" }));
  fireEvent.change(screen.getByRole("dialog").querySelector('input[type="file"]')!, {
    target: { files: [new File(["export"], "test.zip", { type: "application/zip" })] },
  });

  const start = async () => {
    await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Start Import" })); });
    await act(async () => { await vi.advanceTimersByTimeAsync(2000); });
  };
  await start();
  expect(screen.getByText("Conversations added")).toBeInTheDocument();
  expect(invalidate.mock.calls.filter(([arg]) => arg?.queryKey === queryKeys.search.all)).toHaveLength(1);

  const invalidations = invalidate.mock.calls.length;
  await start();
  expect(screen.getByText("No changes to the archive.")).toBeInTheDocument();
  expect(invalidate).toHaveBeenCalledTimes(invalidations);
  expect(vi.mocked(toast.success).mock.calls.filter(([message]) => message === "No changes to the archive.")).toHaveLength(1);
  expect(api.getImportProgress).toHaveBeenCalledTimes(2);
});
