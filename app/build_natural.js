// Builds the "natural" meeting summary: the conversation as it went, part by part, with what mattered.
// The company fonts (Noto Sans Hebrew for Hebrew, Poppins for English), but its own soft pastel colors and look,
// not the Surpass colors or template.
//
// Usage: node build_natural.js spec.json   (NODE_PATH must reach the "docx" 9.5.1 package)
//
// spec: { output, title, subtitle, meta: [[label, value]], footer, sections: [section] }
// section: { title, kind?, time?, items: [item] }
//   kind "tldr"       a soft box at the top ("בקצרה")
//   kind "part"       one part of the conversation, on a timeline with its time range ("time": "00:00-08:30")
//   kind "highlights" the important things, each one a card
//   (none)            a plain section; the last one is usually "מה הלאה" with subs and a tasks table
// item: "text" | {bold} | {nested: [..]} | {sub} | {tasks: [[task, owner, due]]} | {table: {widths?, rows}}
//       | {quote, who?} | {callout, tone?: "key"|"decision"|"question"|"warning"} | {owner, text}
const fs = require("fs");
const {
  Document, Packer, Paragraph, TextRun, Footer, Table, TableRow, TableCell, PageNumber,
  AlignmentType, LevelFormat, BorderStyle, WidthType, ShadingType, VerticalAlign, LineRuleType,
} = require("docx");

const spec = JSON.parse(fs.readFileSync(process.argv[2], "utf-8"));

const F = { he: "Noto Sans Hebrew Light", heBold: "Noto Sans Hebrew SemiBold", en: "Poppins Light", enBold: "Poppins SemiBold" };

const INK = "2E2A35";
const MUTED = "7B7584";
const LINE = "E7E2EE";
const WHITE = "FFFFFF";
// soft fills, each with a deeper tone of the same color for text and accents
const P = {
  lavender: { fill: "EFEAFB", deep: "6E5CC0" },
  mint: { fill: "E3F4EB", deep: "34855F" },
  peach: { fill: "FDEBDF", deep: "C26A33" },
  sky: { fill: "E2EEFA", deep: "3F77B0" },
  butter: { fill: "FFF5D6", deep: "9C7A10" },
  rose: { fill: "FBE5EC", deep: "B5506F" },
};
const PART_COLORS = ["sky", "peach", "mint", "lavender", "rose", "butter"];
const TONES = {
  key: { c: "butter", label: "חשוב" },
  decision: { c: "mint", label: "הוחלט" },
  question: { c: "sky", label: "פתוח" },
  warning: { c: "peach", label: "שימו לב" },
};

const BODY = 21; // 10.5pt
const PAGE = { w: 11906, margin: 1134 };
const W = PAGE.w - 2 * PAGE.margin; // content width

const LATIN = /[A-Za-z][A-Za-z0-9]*(?:[-.&/+'][A-Za-z0-9]+)*(?: [A-Za-z0-9][A-Za-z0-9]*(?:[-.&/+'][A-Za-z0-9]+)*)*/g;
function runs(text, o = {}) {
  const size = o.size || BODY;
  const out = [];
  const mk = (t, latin) => {
    const font = latin ? (o.bold ? F.enBold : F.en) : (o.bold ? F.heBold : F.he);
    out.push(new TextRun({
      text: t, size, sizeComplexScript: size, color: o.color || INK,
      font: { ascii: font, hAnsi: font, cs: font, eastAsia: font },
      rightToLeft: !latin, characterSpacing: o.spacing,
    }));
  };
  const s = String(text ?? "");
  let last = 0;
  for (const m of s.matchAll(LATIN)) {
    if (m.index > last) mk(s.slice(last, m.index), false);
    mk(m[0], true);
    last = m.index + m[0].length;
  }
  if (last < s.length) mk(s.slice(last), false);
  return out;
}

function para(children, o = {}) {
  return new Paragraph({
    bidirectional: true,
    alignment: o.align || AlignmentType.START,
    spacing: { before: o.before ?? 0, after: o.after ?? 0, line: o.line ?? 300 },
    keepNext: !!o.keepNext,
    keepLines: true,
    indent: o.indent,
    numbering: o.numbering,
    children,
  });
}

const NONE = { style: BorderStyle.NONE, size: 0, color: WHITE };
const noBorders = { top: NONE, bottom: NONE, left: NONE, right: NONE };

// A one-cell table: the way to get a soft colored box in Word. accent draws a thick bar on the start (right) side.
function box(children, { fill, accent, pad = 200, padX = 260, width = W } = {}) {
  const bar = accent ? { style: BorderStyle.SINGLE, size: 24, color: accent } : NONE;
  return new Table({
    width: { size: width, type: WidthType.DXA },
    columnWidths: [width],
    visuallyRightToLeft: true,
    borders: { ...noBorders, insideHorizontal: NONE, insideVertical: NONE },
    rows: [new TableRow({
      cantSplit: true,
      children: [new TableCell({
        width: { size: width, type: WidthType.DXA },
        shading: fill ? { type: ShadingType.CLEAR, fill, color: "auto" } : undefined,
        margins: { top: pad, bottom: pad, left: padX, right: padX },
        borders: { top: NONE, bottom: NONE, left: NONE, right: bar },
        children,
      })],
    })],
  });
}

function gap(after = 160, keepNext = false) {
  return new Paragraph({ keepNext, spacing: { before: 0, after, line: 20, lineRule: LineRuleType.EXACT }, children: [new TextRun({ text: "", size: 2 })] });
}

function label(text, color, o = {}) {
  return para(runs(text, { bold: true, size: o.size || 18, color, spacing: 10 }), { after: o.after ?? 60, keepNext: true });
}

function bulletPara(children, level, color, o = {}) {
  return para(children, { numbering: { reference: `dots-${color}`, level }, after: level ? 40 : 80, keepNext: o.keepNext });
}

const usedBulletColors = new Set();
function bullet(item, color, level = 0, o = {}) {
  usedBulletColors.add(color);
  let children;
  if (typeof item === "string") children = runs(item);
  else if (item.owner) children = [...runs(item.owner + " ", { bold: true }), ...runs(item.text)];
  else children = runs(item.bold, { bold: true });
  return bulletPara(children, level, color, o);
}

function quote(it, c, width = W) {
  return [box([
    para(runs(it.quote, { size: 22, color: INK }), { after: it.who ? 40 : 0 }),
    ...(it.who ? [para(runs(it.who, { size: 17, color: P[c].deep, bold: true }))] : []),
  ], { fill: P[c].fill, accent: P[c].deep, pad: 140, padX: 240, width }), gap(120)];
}

function callout(it, width = W) {
  const t = TONES[it.tone] || TONES.key;
  const c = P[t.c];
  return [box([para([...runs(t.label + "  ", { bold: true, size: 18, color: c.deep }), ...runs(it.callout)])],
    { fill: c.fill, accent: c.deep, pad: 130, padX: 240, width }), gap(120)];
}

function cell(children, width, o = {}) {
  return new TableCell({
    width: { size: width, type: WidthType.DXA },
    shading: o.fill ? { type: ShadingType.CLEAR, fill: o.fill, color: "auto" } : undefined,
    verticalAlign: o.valign || VerticalAlign.CENTER,
    margins: o.margins || { top: 90, bottom: 90, left: 150, right: 150 },
    borders: { top: NONE, left: NONE, right: NONE, bottom: o.bottom || { style: BorderStyle.SINGLE, size: 4, color: LINE } },
    children,
  });
}

// Rough height of a section in body lines (a full page is about 34).
const lines = (t, per = 90) => Math.max(1, Math.ceil(String(t || "").length / per));
function sectionLines(s) {
  return s.items.reduce((n, it) => {
    if (typeof it === "string") return n + lines(it);
    if (it.sub) return n + 2;
    if (it.nested) return n + it.nested.reduce((m, x) => m + lines(typeof x === "string" ? x : x.bold || x.text), 0);
    if (it.tasks) return n + 2 + it.tasks.reduce((m, r) => m + lines(r[0], 50), 0);
    if (it.table) return n + 1 + it.table.rows.reduce((m, r) => m + Math.max(...r.map((c) => lines(c, 40))), 0);
    return n + 2 + lines(it.quote || it.callout || it.bold || it.text);
  }, 3);
}

function grid(widths, rows, { head = P.lavender, keepAll = false, width = W } = {}) {
  const total = widths.reduce((a, b) => a + b, 0);
  const ws = widths.map((x) => Math.round((x * width) / total));
  return new Table({
    width: { size: width, type: WidthType.DXA },
    columnWidths: ws,
    visuallyRightToLeft: true,
    borders: { ...noBorders, insideHorizontal: NONE, insideVertical: NONE },
    rows: rows.map((r, i) => new TableRow({
      tableHeader: i === 0,
      cantSplit: true,
      children: r.map((t, j) => cell(
        [para(runs(t, { bold: i === 0, size: i === 0 ? 18 : 19, color: i === 0 ? head.deep : INK }),
          // a long table may break between rows (the header repeats), but never right after the header
          { line: 270, keepNext: keepAll || (rows.length > 12 ? i < 2 : i < rows.length - 1) })],
        ws[j], i === 0 ? { fill: head.fill, bottom: NONE } : { fill: i % 2 === 0 ? "FAF8FD" : undefined },
      )),
    })),
  });
}

// o.width: the space the items sit in (narrower inside a timeline part); o.keepAll: keep the whole list on one
// page when it fits (the closing section, so decisions, open issues and tasks are read together)
function items(list, color, o = {}) {
  const out = [];
  const width = o.width || W;
  list.forEach((it, k) => {
    const last = k === list.length - 1;
    const next = list[k + 1];
    const keep = (o.keepAll && !last) || !!(next && typeof next === "object" && (next.nested || next.tasks || next.table));
    if (it && typeof it === "object") {
      if (it.nested) it.nested.forEach((n, m) => out.push(bullet(n, color, 1, { keepNext: m < it.nested.length - 1 || keep })));
      else if (it.sub) out.push(label(it.sub, P[o.subColor || color].deep, { size: 20, after: 80 }));
      else if (it.tasks) out.push(grid([5.4, 2, 1.6], [["משימה", "באחריות", "מועד"], ...it.tasks], { width, keepAll: keep }), gap(160));
      else if (it.table) out.push(grid(it.table.widths || it.table.rows[0].map(() => 1), it.table.rows, { head: P[color], width, keepAll: keep }), gap(160));
      else if ("quote" in it) out.push(...quote(it, color === "rose" ? "lavender" : "rose", width));
      else if ("callout" in it) out.push(...callout(it, width));
      else out.push(bullet(it, color, 0, { keepNext: keep }));
    } else out.push(bullet(it, color, 0, { keepNext: keep }));
  });
  return out;
}

// ---------- the document ----------
const children = [];

// cover: a soft lavender card with the meeting name and its details
children.push(box([
  label(spec.title || "סיכום שיחה", P.lavender.deep, { size: 19, after: 80 }),
  para(runs(spec.subtitle || "", { bold: true, size: 38 }), { after: 160, line: 280 }),
  ...(spec.meta || []).map(([k, v]) => para([...runs(k + "   ", { bold: true, size: 18, color: P.lavender.deep }), ...runs(v, { size: 19 })], { after: 50 })),
], { fill: P.lavender.fill, pad: 320, padX: 380 }), gap(280));

let partNo = 0;
let partsHeader = false;
(spec.sections || []).forEach((s) => {
  const kind = s.kind || "";
  if (kind === "tldr") {
    children.push(box([label(s.title || "בקצרה", P.mint.deep, { size: 20, after: 90 }),
      ...s.items.map((it) => para(runs(typeof it === "string" ? it : it.bold || it.text || "", { bold: typeof it === "object" && !!it.bold }), { after: 70 }))],
    { fill: P.mint.fill, pad: 220, padX: 320 }), gap(300));
    return;
  }
  if (kind === "part") {
    if (!partsHeader) {
      children.push(para(runs("מהלך השיחה", { bold: true, size: 28 }), { after: 160, keepNext: true }));
      partsHeader = true;
    }
    const c = PART_COLORS[partNo % PART_COLORS.length];
    partNo += 1;
    const side = 1250;
    const inner = W - side - 400; // the content cell minus its side margins
    const body = [para(runs(s.title, { bold: true, size: 24 }), { after: 90, keepNext: true }), ...items(s.items, c, { width: inner })];
    const [from, to] = String(s.time || "").split(/\s*[-–]\s*/);
    children.push(new Table({
      width: { size: W, type: WidthType.DXA },
      columnWidths: [side, W - side],
      visuallyRightToLeft: true,
      borders: { ...noBorders, insideHorizontal: NONE, insideVertical: NONE },
      rows: [new TableRow({
        children: [
          cell([
            para(runs(String(partNo), { bold: true, size: 36, color: P[c].deep }), { align: AlignmentType.CENTER, line: 260 }),
            ...[from, to].filter(Boolean).map((t) => para(runs(t, { size: 15, color: P[c].deep }), { align: AlignmentType.CENTER, line: 230 })),
          ], side, { fill: P[c].fill, valign: VerticalAlign.TOP, bottom: NONE, margins: { top: 160, bottom: 160, left: 80, right: 80 } }),
          cell(body, W - side, {
            valign: VerticalAlign.TOP, bottom: NONE,
            margins: { top: 140, bottom: 120, left: 120, right: 280 },
          }),
        ],
      })],
    }), gap(200));
    return;
  }
  if (kind === "highlights") {
    children.push(para(runs(s.title || "הדברים החשובים", { bold: true, size: 28 }), { before: 160, after: 160, keepNext: true }));
    s.items.forEach((it, i) => {
      if (it && typeof it === "object" && ("callout" in it || "quote" in it || it.nested || it.tasks || it.table)) {
        children.push(...items([it], "butter"));
        return;
      }
      const text = typeof it === "string" ? it : it.bold || it.text || "";
      // the cards stay on one page together, so the last one is never left alone on the next page
      const more = i < s.items.length - 1;
      children.push(box([para(runs(text), { keepNext: more })], { fill: P.butter.fill, accent: P.butter.deep, pad: 130, padX: 240 }),
        gap(110, more));
    });
    children.push(gap(160));
    return;
  }
  // a plain section, e.g. "מה הלאה": a title with a soft underline, subs in rotating colors
  const closing = s === spec.sections[spec.sections.length - 1];
  children.push(para(runs(s.title, { bold: true, size: 28 }), {
    before: 200, after: 160, keepNext: true,
  }));
  // kept on one page only when it fits: Word cannot keep more than a page together, and then breaks it badly
  children.push(...items(s.items, "lavender", { subColor: "lavender", keepAll: s.keepTogether ?? (closing && sectionLines(s) <= 30) }));
  children.push(gap(160));
});

const bulletLevels = (color) => [
  { level: 0, format: LevelFormat.BULLET, text: "●", alignment: AlignmentType.START,
    style: { paragraph: { indent: { start: 360, hanging: 260 } }, run: { color: P[color].deep, font: "Arial", size: 14 } } },
  { level: 1, format: LevelFormat.BULLET, text: "○", alignment: AlignmentType.START,
    style: { paragraph: { indent: { start: 760, hanging: 260 } }, run: { color: P[color].deep, font: "Arial", size: 14 } } },
];

const footerText = spec.footer || [spec.title || "סיכום שיחה", spec.subtitle].filter(Boolean).join("  ·  ");
const doc = new Document({
  creator: spec.author || "Amit Cohen",
  title: `${spec.title || "סיכום שיחה"} - ${spec.subtitle || ""}`,
  styles: { default: { document: { run: { font: F.he, size: BODY, color: INK } } } },
  numbering: { config: Object.keys(P).map((c) => ({ reference: `dots-${c}`, levels: bulletLevels(c) })) },
  sections: [{
    properties: { page: { margin: { top: PAGE.margin, bottom: PAGE.margin, left: PAGE.margin, right: PAGE.margin, header: 500, footer: 500 } } },
    footers: {
      default: new Footer({
        children: [new Paragraph({
          bidirectional: true,
          alignment: AlignmentType.CENTER,
          border: { top: { style: BorderStyle.SINGLE, size: 4, color: LINE, space: 6 } },
          children: [
            ...runs(footerText + "   ·   ", { size: 15, color: MUTED }),
            new TextRun({ children: [PageNumber.CURRENT], size: 15, color: MUTED, font: { ascii: F.en, hAnsi: F.en, cs: F.en } }),
          ],
        })],
      }),
    },
    children,
  }],
});

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(spec.output, buf);
  console.log("wrote", spec.output, buf.length, "bytes");
});
