import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import App from "../App";

describe("CYBER-INTEL frontend", () => {
  it("renders the landing page", async () => {
    render(<App />);
    expect(await screen.findByText("CYBER-INTEL")).toBeInTheDocument();
    expect(screen.getByText(/Defensive cybersecurity intelligence prototype/i)).toBeInTheDocument();
  });
});
