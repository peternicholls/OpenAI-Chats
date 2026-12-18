import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { ImportProgress } from "@/components/import/ImportProgress";

it("shows a failure without showing a committed summary", () => {
  render(<ImportProgress progress={{
    status: "error", current: 0, total: 0, percent: 0, message: "Invalid conversation record",
  }} />);
  expect(screen.getByText("Invalid conversation record")).toBeInTheDocument();
  expect(screen.queryByText("Conversations added")).not.toBeInTheDocument();
});
