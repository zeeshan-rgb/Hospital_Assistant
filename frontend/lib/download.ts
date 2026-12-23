// A spreadsheet treats a cell starting with these as a formula, so such cells are quoted out.
const cell = (value: string) => `"${(/^[=+\-@\t\r]/.test(value) ? `'${value}` : value).replace(/"/g, '""')}"`;

export const toCsv = (rows: (string | number)[][]) => rows.map((r) => r.map((v) => cell(String(v))).join(",")).join("\r\n");

export function saveFile(name: string, text: string, type: string) {
  const link = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob([text], { type })), download: name });
  link.click();
  URL.revokeObjectURL(link.href);
}
