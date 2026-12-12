// Block characters that make no sense in a count/price field.
export const noNegative = (e) => ["-", "+", "e", "E"].includes(e.key) && e.preventDefault();
export const stripMinus = (value) => value.replace(/-/g, "");
