import { noNegative, stripMinus } from "./inputs";

test("noNegative blocks minus, plus and exponent keys", () => {
  for (const key of ["-", "+", "e", "E"]) {
    const event = { key, preventDefault: vi.fn() };
    noNegative(event);
    expect(event.preventDefault).toHaveBeenCalled();
  }
});

test("noNegative lets digits through", () => {
  const event = { key: "5", preventDefault: vi.fn() };
  noNegative(event);
  expect(event.preventDefault).not.toHaveBeenCalled();
});

test("stripMinus removes pasted minus signs", () => {
  expect(stripMinus("-12")).toBe("12");
});
