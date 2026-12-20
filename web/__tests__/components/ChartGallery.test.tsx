import { expect, it } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { ChartGallery } from "@/charts/ChartGallery";

it("supports arbitrary slide counts, keyboard inspection and changes to the slide list", () => {
    const slides = ["Visits", "Sales", "Bookings"].map((label) => ({
        label,
        src: "/sample.svg",
        observations: [{ label: "Jan", value: "15", x: 0.5, y: 0.5, width: 0.25, height: 0.25 }],
    }));
    const { rerender } = render(<ChartGallery title="Season" slides={slides} />);
    fireEvent.click(screen.getByRole("button", { name: "Previous chart" }));
    const image = screen.getByRole("img", { name: "Bookings" });
    fireEvent.keyDown(image.parentElement!, { key: "ArrowRight" });
    expect(screen.getByRole("tooltip")).toHaveTextContent("Jan15");
    rerender(<ChartGallery title="Season" slides={slides.slice(0, 1)} />);
    expect(screen.getByRole("img", { name: "Visits" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Next chart" })).toBeNull();
});
