import { render, screen, waitFor } from "@testing-library/react";
import App from "./App";
import { formatFpgaSpec, parseFpgaSpec } from "./api";

beforeEach(() => {
  global.fetch = jest.fn(() =>
    Promise.resolve({
      ok: true,
      headers: { get: () => "application/json" },
      json: () => Promise.resolve([]),
    })
  );
});

test("renders the navigation", async () => {
  const { unmount } = render(<App />);
  expect(screen.getByText("Config")).toBeInTheDocument();
  expect(screen.getByText("Jobs")).toBeInTheDocument();
  expect(screen.getByText("Cluster")).toBeInTheDocument();
  await waitFor(() => expect(global.fetch).toHaveBeenCalled());
  await waitFor(() => expect(screen.queryByText(/loading/i)).toBeNull());
  unmount();
});

test("parses and formats FPGA selections", () => {
  expect(parseFpgaSpec("1-3, 7, 10-8")).toEqual([1, 2, 3, 7, 8, 9, 10]);
  expect(formatFpgaSpec([1, 2, 3, 7, 8, 9, 10])).toBe("1-3, 7-10");
  expect(() => parseFpgaSpec("41")).toThrow();
  expect(() => parseFpgaSpec("a-b")).toThrow();
});

test("FPGA picker selects boards while typing a range", () => {
  const { fireEvent } = require("@testing-library/react");
  const FpgaPicker = require("./components/FpgaPicker").default;
  const boards = Array.from({ length: 40 }, (_, i) => ({
    id: i + 1,
    ip: `10.0.0.${i + 1}`,
    status: "free",
    in_pool: i < 24,
    broken: i + 1 === 4,
    group_id: null,
  }));
  let selected = [];
  const onChange = (ids) => (selected = ids);
  const { rerender } = render(<FpgaPicker boards={boards} value={selected} onChange={onChange} />);
  const input = screen.getByPlaceholderText(/1-10/);

  fireEvent.change(input, { target: { value: "17-20, 22" } });
  expect(selected).toEqual([17, 18, 19, 20, 22]);
  rerender(<FpgaPicker boards={boards} value={selected} onChange={onChange} />);
  expect(screen.getByText("5 selected")).toBeInTheDocument();

  // broken (4) and non-pool (30) boards are refused
  fireEvent.change(input, { target: { value: "3-5, 30" } });
  expect(selected).toEqual([3, 5]);
  expect(screen.getByText(/Not available: 4, 30/)).toBeInTheDocument();

  // half-typed input is not an error until the field loses focus
  fireEvent.change(input, { target: { value: "17-" } });
  fireEvent.blur(input);
  expect(screen.getByText(/./, { selector: ".text-status-offline" })).toBeInTheDocument();
});
