// Reads one uncompressed, little-endian, greyscale DICOM image. Enough for teaching files; not a diagnostic viewer.
export type Image = { rows: number; columns: number; pixels: Float32Array; centre: number; width: number; inverted: boolean; tags: [string, string][] };

const LONG = new Set(["OB", "OW", "OF", "SQ", "UT", "UN", "OD", "OL", "UC", "UR"]);
const NAMES: Record<string, string> = { "00080060": "Modality", "00100010": "Patient name", "00081030": "Study", "00280010": "Rows", "00280011": "Columns", "00280100": "Bits per pixel" };

export function parse(buffer: ArrayBuffer): Image {
  const view = new DataView(buffer);
  const text = (at: number, length: number) => new TextDecoder("latin1").decode(new Uint8Array(buffer, at, length)).replace(/\0+$/, "").trim();
  if (buffer.byteLength < 140 || text(128, 4) !== "DICM") throw new Error("This is not a DICOM file.");
  const values = new Map<string, { at: number; length: number }>();
  let at = 132, explicit = true, syntax = "";
  while (at + 8 <= buffer.byteLength) {
    const group = view.getUint16(at, true), element = view.getUint16(at + 2, true);
    const tag = (group.toString(16).padStart(4, "0") + element.toString(16).padStart(4, "0")).toUpperCase();
    if (group > 2 && syntax === "1.2.840.10008.1.2") explicit = false;
    let length: number;
    if (group === 2 || explicit) {
      const vr = text(at + 4, 2);
      if (LONG.has(vr)) { length = view.getUint32(at + 8, true); at += 12; }
      else { length = view.getUint16(at + 6, true); at += 8; }
    } else { length = view.getUint32(at + 4, true); at += 8; }
    if (length === 0xffffffff || at + length > buffer.byteLength) throw new Error("Compressed or nested files are not supported.");
    values.set(tag, { at, length });
    if (tag === "00020010") syntax = text(at, length);
    at += length;
  }
  if (!["1.2.840.10008.1.2", "1.2.840.10008.1.2.1"].includes(syntax)) throw new Error("Only uncompressed files are supported.");
  const number = (tag: string, fallback: number) => { const v = values.get(tag); return v ? view.getUint16(v.at, true) : fallback; };
  const decimal = (tag: string, fallback: number) => { const v = values.get(tag); const n = v ? Number(text(v.at, v.length).split("\\")[0]) : NaN; return Number.isFinite(n) ? n : fallback; };
  const rows = number("00280010", 0), columns = number("00280011", 0), bits = number("00280100", 16), signed = number("00280103", 0) === 1;
  const data = values.get("7FE00010");
  if (!data || !rows || !columns || rows * columns > 4096 * 4096 || number("00280002", 1) !== 1 || (bits !== 8 && bits !== 16) || data.length < rows * columns * (bits / 8))
    throw new Error("This image layout is not supported (greyscale, 8 or 16 bit only).");
  const slope = decimal("00281053", 1), shift = decimal("00281052", 0);
  const pixels = new Float32Array(rows * columns);
  let low = Infinity, high = -Infinity;
  for (let i = 0; i < pixels.length; i++) {
    const raw = bits === 8 ? view.getUint8(data.at + i) : signed ? view.getInt16(data.at + i * 2, true) : view.getUint16(data.at + i * 2, true);
    pixels[i] = raw * slope + shift;
    low = Math.min(low, pixels[i]); high = Math.max(high, pixels[i]);
  }
  const photometric = values.get("00280004");
  return {
    rows, columns, pixels, centre: decimal("00281050", (low + high) / 2), width: decimal("00281051", high - low || 1),
    inverted: !!photometric && text(photometric.at, photometric.length) === "MONOCHROME1",
    tags: Object.entries(NAMES).flatMap(([tag, name]) => {
      const v = values.get(tag);
      return v ? [[name, tag.startsWith("0028") ? String(view.getUint16(v.at, true)) : text(v.at, v.length)] as [string, string]] : [];
    }),
  };
}

/** A drawn test pattern wrapped as a DICOM file, so the viewer can be shown without any real scan. */
export function sample(): ArrayBuffer {
  const size = 256, out: number[] = new Array(128).fill(0);
  const ascii = (s: string) => [...s].map((c) => c.charCodeAt(0));
  const u16 = (n: number) => [n & 255, (n >> 8) & 255];
  const element = (group: number, id: number, vr: string, body: number[]) => {
    if (body.length % 2) body.push(vr === "UI" || vr === "OB" ? 0 : 32);
    out.push(...u16(group), ...u16(id), ...ascii(vr), ...(LONG.has(vr) ? [0, 0, ...u16(body.length), ...u16(body.length >>> 16)] : u16(body.length)));
    for (const byte of body) out.push(byte);
  };
  out.push(...ascii("DICM"));
  element(2, 0x10, "UI", ascii("1.2.840.10008.1.2.1"));
  element(8, 0x60, "CS", ascii("OT"));
  element(8, 0x1030, "LO", ascii("Drawn test pattern"));
  element(0x10, 0x10, "PN", ascii("SYNTHETIC^NOT A PATIENT"));
  element(0x28, 2, "US", u16(1));
  element(0x28, 4, "CS", ascii("MONOCHROME2"));
  element(0x28, 0x10, "US", u16(size));
  element(0x28, 0x11, "US", u16(size));
  element(0x28, 0x100, "US", u16(16));
  element(0x28, 0x103, "US", u16(0));
  const pixels: number[] = [];
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const r = Math.hypot(x - size / 2, y - size / 2);
    pixels.push(...u16(r < 40 ? 3000 : r < 90 ? 1600 : r < 110 ? 2400 : Math.round((x / size) * 800)));
  }
  element(0x7fe0, 0x10, "OW", pixels);
  return new Uint8Array(out).buffer;
}
