"use strict";

const data = window.TUTORLENS;
const view = document.getElementById("view");
const tooltip = document.getElementById("tooltip");
const classFilter = document.getElementById("class-filter");
const studentFilter = document.getElementById("student-filter");

const pct = (value) => `${value.toFixed(1)}%`;
const signed = (value) =>
  value === null ? "n/a" : `${value > 0 ? "+" : value < 0 ? "−" : ""}${Math.abs(value).toFixed(1)}`;
const monthName = (month) =>
  new Date(`${month}-01T00:00:00Z`).toLocaleDateString("en-GB", { month: "long", timeZone: "UTC" });
const longDate = (date) =>
  new Date(`${date}T00:00:00Z`).toLocaleDateString("en-GB", { dateStyle: "long", timeZone: "UTC" });
const count = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

// Charts are drawn at about their real size, so their text stays readable on a phone
const narrow = window.matchMedia("(max-width: 760px)");
const chartWidth = () => (narrow.matches ? 340 : 520);

/* ---------- Building elements ---------- */

function html(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

function svg(tag, attributes = {}, ...children) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  node.append(...children);
  return node;
}

function card(title, note, ...content) {
  return html("section", { className: "card" },
    html("h3", { textContent: title }),
    html("p", { className: "note", textContent: note }),
    ...content);
}

function tiles(items) {
  return html("div", { className: "tiles wide" }, ...items.map(([label, value, note]) =>
    html("div", { className: "card tile" },
      html("div", { className: "label", textContent: label }),
      html("div", { className: "value", textContent: value }),
      html("div", { className: "note", textContent: note }))));
}

function table(headings, rows) {
  const cell = (tag, content, index) => {
    const node = html(tag, { className: headings[index].number ? "number" : "" });
    node.append(content);
    return node;
  };
  return html("div", { className: "scroll" }, html("table", {},
    html("thead", {}, html("tr", {}, ...headings.map((h, i) => cell("th", h.label, i)))),
    html("tbody", {}, ...rows.map((row) => html("tr", {}, ...row.map((c, i) => cell("td", c, i)))))));
}

/* ---------- Tooltip, shown on hover and on keyboard focus ---------- */

function addTooltip(target, title, lines) {
  const show = (x, y) => {
    tooltip.replaceChildren(html("div", { textContent: title }), ...lines.map((line) => {
      const row = html("div");
      if (line.color) {
        const key = html("i");
        key.style.background = line.color;
        row.append(key);
      }
      row.append(html("strong", { textContent: line.value }), ` ${line.label}`);
      return row;
    }));
    tooltip.hidden = false;
    const left = Math.min(x + 14, window.innerWidth - tooltip.offsetWidth - 8);
    const top = y + 14 + tooltip.offsetHeight > window.innerHeight ? y - tooltip.offsetHeight - 14 : y + 14;
    tooltip.style.left = `${Math.max(8, left)}px`;
    tooltip.style.top = `${Math.max(8, top)}px`;
  };
  const hide = () => { tooltip.hidden = true; };
  target.addEventListener("pointermove", (event) => show(event.clientX, event.clientY));
  target.addEventListener("pointerleave", hide);
  target.addEventListener("focus", () => {
    const box = target.getBoundingClientRect();
    show(box.left + box.width / 2, box.top + box.height / 2);
  });
  target.addEventListener("blur", hide);
  target.setAttribute("tabindex", "0");
  target.setAttribute("role", "img");
  target.setAttribute("aria-label", `${title}: ${lines.map((l) => `${l.value} ${l.label}`).join(", ")}`);
}

/* ---------- Charts ---------- */

// A bar with a square end on the baseline and a rounded end at the value
function barPath(x0, x1, y, height) {
  const width = Math.abs(x1 - x0);
  const r = Math.min(4, width);
  const d = x1 >= x0 ? 1 : -1;
  return `M${x0},${y} H${x1 - d * r} Q${x1},${y} ${x1},${y + r} V${y + height - r} ` +
    `Q${x1},${y + height} ${x1 - d * r},${y + height} H${x0} Z`;
}

/* rows: { label, value, title, lines, student? }
   options: { width, labelWidth, min, max, step, format, references } */
function barChart(rows, options) {
  const { width, labelWidth, min, max, step, format, references = [] } = options;
  const rowHeight = 30;
  const top = references.length ? 24 : 6;
  const bottom = top + rows.length * rowHeight;
  const x = (value) => labelWidth + ((value - min) / (max - min)) * (width - labelWidth - 48);
  const chart = svg("svg", { viewBox: `0 0 ${width} ${bottom + 24}` });

  for (let tick = min; tick <= max; tick += step) {
    chart.append(
      svg("line", { x1: x(tick), x2: x(tick), y1: top, y2: bottom, class: tick === 0 ? "axis" : "grid" }),
      svg("text", { x: x(tick), y: bottom + 18, "text-anchor": "middle", class: "axis-label" }, String(tick).replace("-", "−")));
  }

  const bars = [];
  const values = [];
  rows.forEach((row, index) => {
    const y = top + index * rowHeight;
    const middle = y + rowHeight / 2;
    const negative = row.value < 0;
    const hit = svg("rect", { x: 0, y, width, height: rowHeight, class: "hit" });
    addTooltip(hit, row.title, row.lines);
    const group = svg("g", { class: row.student ? "row link" : "row" },
      svg("text", { x: labelWidth - 10, y: middle + 4.5, "text-anchor": "end" }, row.label),
      svg("path", {
        class: "bar",
        d: barPath(x(0), x(row.value), middle - 8, 16),
        style: `fill: var(${negative ? "--below" : "--series-1"})`,
      }),
      hit);
    values.push(svg("text", {
      x: x(row.value) + (negative ? -6 : 6), y: middle + 4.5, "text-anchor": negative ? "end" : "start", class: "value",
    }, format(row.value)));
    if (row.student) {
      hit.setAttribute("role", "link");
      hit.addEventListener("click", () => openStudent(row.student));
      hit.addEventListener("keydown", (event) => { if (event.key === "Enter") openStudent(row.student); });
    }
    bars.push(group);
  });

  const lines = references.flatMap((reference, index) => [
    svg("line", { x1: x(reference.value), x2: x(reference.value), y1: top - 4, y2: bottom, class: "reference" }),
    svg("text", { x: x(reference.value), y: 13, "text-anchor": index ? "start" : "end", class: "axis-label" }, reference.label),
  ]);
  // Drawn over the bars, but ignoring the pointer so the rows keep their tooltips
  chart.append(...bars, svg("g", { "pointer-events": "none" }, ...lines, ...values));
  return chart;
}

function monthChart(student) {
  const series = [
    { key: "average", label: student.student_id, color: "var(--series-1)" },
    { key: "classmates", label: "Classmates on the same topics", color: "var(--series-2)" },
  ].filter((s) => student.months.every((m) => m[s.key] !== null));

  const width = chartWidth(), left = 40, right = 60, top = 14, bottom = 230;
  const x = (i) => left + 30 + (i / Math.max(1, student.months.length - 1)) * (width - left - right - 30);
  const y = (value) => bottom - (value / 100) * (bottom - top);
  const chart = svg("svg", { viewBox: `0 0 ${width} ${bottom + 28}` });

  for (let tick = 0; tick <= 100; tick += 25) {
    chart.append(
      svg("line", { x1: left, x2: width, y1: y(tick), y2: y(tick), class: tick === 0 ? "axis" : "grid" }),
      svg("text", { x: left - 8, y: y(tick) + 4, "text-anchor": "end", class: "axis-label" }, tick));
  }
  const columns = student.months.map((month, i) => {
    const spacing = (width - left - right) / student.months.length;
    const hit = svg("rect", { x: x(i) - spacing / 2, y: top, width: spacing, height: bottom - top, class: "hit" });
    addTooltip(hit, `${monthName(month.month)}, ${count(month.assessments, "assessment")}`,
      series.map((s) => ({ value: pct(month[s.key]), label: s.label, color: s.color })));
    return svg("g", { class: "column" },
      svg("line", { x1: x(i), x2: x(i), y1: top, y2: bottom, class: "crosshair" }), hit);
  });
  const drawn = series.map((s) => svg("g", { "pointer-events": "none" },
    svg("polyline", {
      points: student.months.map((m, i) => `${x(i)},${y(m[s.key])}`).join(" "),
      style: `fill: none; stroke: ${s.color}; stroke-width: 2; stroke-linejoin: round; stroke-linecap: round`,
    }),
    ...student.months.map((m, i) => svg("circle", {
      cx: x(i), cy: y(m[s.key]), r: 5, style: `fill: ${s.color}; stroke: var(--surface); stroke-width: 2`,
    }))));

  const last = student.months.length - 1;
  const ends = series.map((s) => ({ value: student.months[last][s.key] }));
  // Skip the end labels when they would overlap; the tooltip and table have the values
  const apart = ends.length < 2 || Math.abs(y(ends[0].value) - y(ends[1].value)) > 16;
  const labels = apart ? ends.map((e) => svg("text", { x: x(last) + 11, y: y(e.value) + 4.5 }, pct(e.value))) : [];
  const names = student.months.map((m, i) =>
    svg("text", { x: x(i), y: bottom + 20, "text-anchor": "middle", class: "axis-label" }, monthName(m.month)));
  chart.append(...columns, ...drawn, ...labels, ...names);

  const legend = html("div", { className: "legend" }, ...series.map((s) => {
    const key = html("i");
    key.style.background = s.color;
    return html("span", {}, key, s.label);
  }));
  return series.length > 1 ? [legend, chart] : [chart];
}

/* ---------- Pages ---------- */

function overviewPage(students) {
  const assessments = students.reduce((sum, s) => sum + s.assessments, 0);
  const average = students.reduce((sum, s) => sum + s.average, 0) / students.length;
  const attention = students.filter((s) => s.needs_attention);
  const topics = students.flatMap((s) => s.topics);
  const weak = topics.filter((t) => t.status === "Weak");
  const byAverage = [...students].sort((a, b) => b.average - a.average);
  const compared = students.filter((s) => s.gap !== null).sort((a, b) => b.gap - a.gap);

  const link = (s) => html("a", { href: `#${s.student_id}`, textContent: s.student_id });
  const page = [
    tiles([
      ["Students", students.length, count(assessments, "assessment")],
      ["Average score", pct(average), "Each student counts equally"],
      ["Need attention", attention.length, attention.map((s) => s.student_id).join(", ") || "Nobody right now"],
      ["Weak topics", weak.length, `${weak.filter((t) => t.assessments === 1).length} of them assessed only once`],
    ]),
    card("Average score", "Percent. Select a student to open their page.",
      barChart(byAverage.map((s) => ({
        label: s.student_id, value: s.average, student: s.student_id,
        title: `${s.student_id}, class ${s.class}`,
        lines: [{ value: pct(s.average), label: "average" }, { value: s.assessments, label: "assessments" }],
      })), {
        width: chartWidth(), labelWidth: 48, min: 0, max: 100, step: 25, format: pct,
        references: [
          { value: data.weak_below, label: `Weak ${data.weak_below}` },
          { value: data.strong_from, label: `Strong ${data.strong_from}` },
        ],
      })),
    card("Distance from classmates", "Points above or below classmates on the same topics.",
      compared.length
        ? barChart(compared.map((s) => ({
          label: s.student_id, value: s.gap, student: s.student_id,
          title: `${s.student_id}, class ${s.class}`,
          lines: [{ value: signed(s.gap), label: "points from classmates" }],
        })), { width: chartWidth(), labelWidth: 48, min: -30, max: 30, step: 10, format: signed })
        : html("p", { textContent: "No shared topics to compare." }),
      ...students.filter((s) => s.gap === null).map((s) => html("p", {
        className: "note", textContent: `${s.student_id} is not shown: nobody else studies the ${s.board} topics.`,
      }))),
    card("All students", "Change is the last month's average minus the first month's, in points.",
      table([
        { label: "Student" }, { label: "Class", number: true }, { label: "Board" },
        { label: "Assessments", number: true }, { label: "Average", number: true },
        { label: "Change", number: true }, { label: "Trend" },
        { label: "From classmates", number: true }, { label: "Weak topics", number: true },
      ], students.map((s) => [
        link(s), s.class, s.board, s.assessments, pct(s.average),
        signed(s.change), s.trend.direction, signed(s.gap), s.weak_topics,
      ]))),
  ];
  page.at(-1).classList.add("wide");
  return page;
}

function trendNote(student) {
  const raw = student.trend.direction;
  const gap = student.gap_trend.direction;
  if (student.gap === null) return "No classmates study the same topics, so there is no comparison.";
  if (raw === "Falling" && gap !== "Falling") {
    return "Scores fell, but the gap to classmates shows no clear widening. Harder topics may explain much of the drop.";
  }
  if (raw === "Rising" && gap !== "Rising") {
    return "Scores rose, but the lead over classmates shows no clear growth. Easier topics may explain much of the rise.";
  }
  return "Classmates' averages are for the same topics, so harder months affect both lines.";
}

// The report text uses only paragraphs, "- " lists and **bold**
function reportBody(text) {
  const inline = (line) => line.split("**").map((part, i) => (i % 2 ? html("strong", { textContent: part }) : part));
  return html("div", { className: "report" }, ...text.split("\n\n").map((block) => (
    block.startsWith("- ")
      ? html("ul", {}, ...block.split("\n").map((line) => html("li", {}, ...inline(line.slice(2)))))
      : html("p", {}, ...inline(block)))));
}

function studentPage(s) {
  const first = monthName(s.months[0].month);
  const last = monthName(s.months.at(-1).month);
  const heading = html("div", { className: "wide" },
    html("a", { href: "#", textContent: "← All students" }),
    html("h2", { textContent: s.student_id }),
    html("p", { className: "note", textContent: `Class ${s.class} · ${s.board}` }));
  const months = html("details", {},
    html("summary", { textContent: "Show as table" }),
    table([
      { label: "Month" }, { label: "Assessments", number: true }, { label: "Average", number: true },
      { label: "Classmates", number: true }, { label: "Gap", number: true },
    ], s.months.map((m) => [
      monthName(m.month), m.assessments, pct(m.average), m.classmates === null ? "n/a" : pct(m.classmates), signed(m.gap),
    ])));

  const topicDetails = html("details", {},
    html("summary", { textContent: "Show as table" }),
    table([
      { label: "Topic" }, { label: "Chapter" }, { label: "Average", number: true },
      { label: "Assessments", number: true }, { label: "Status" },
    ], s.topics.map((t) => [t.topic, t.chapter, pct(t.average), t.assessments, t.status])));

  return [
    heading,
    tiles([
      ["Average score", pct(s.average), count(s.assessments, "assessment")],
      [`Change, ${first} to ${last}`, signed(s.change), `Points. ${s.trend.direction}`],
      ["From classmates", signed(s.gap), "Points, on the same topics"],
      ["Weak topics", s.weak_topics, `Below ${data.weak_below}%, out of ${s.topics.length} assessed`],
    ]),
    card("Monthly average", trendNote(s), ...monthChart(s), months),
    card("Report for parents", "Written from a template, using only this student's figures.", reportBody(s.report)),
    (() => {
      const topics = card("Topics, weakest first", "Average percent. The number of assessments is in brackets.",
        barChart(s.topics.map((t) => ({
          label: `${t.topic} (${t.assessments})`, value: t.average,
          title: `${t.topic}, ${t.chapter}`,
          lines: [{ value: pct(t.average), label: t.status.toLowerCase() }, { value: t.assessments, label: t.assessments === 1 ? "assessment" : "assessments" }],
        })), {
          width: narrow.matches ? chartWidth() : 1080, labelWidth: narrow.matches ? 204 : 220, min: 0, max: 100, step: narrow.matches ? 50 : 25, format: pct,
          references: [
            { value: data.weak_below, label: `Weak ${data.weak_below}` },
            { value: data.strong_from, label: `Strong ${data.strong_from}` },
          ],
        }), topicDetails);
      topics.classList.add("wide");
      return topics;
    })(),
  ];
}

/* ---------- Filters and navigation: the address holds the open student ---------- */

function openStudent(id) {
  location.hash = id;
}

function visibleStudents() {
  return data.students.filter((s) => !classFilter.value || s.class === Number(classFilter.value));
}

function render() {
  tooltip.hidden = true;
  const student = data.students.find((s) => s.student_id === location.hash.slice(1));
  if (student && !visibleStudents().includes(student)) classFilter.value = "";
  const students = visibleStudents();
  studentFilter.replaceChildren(new Option("All students", ""),
    ...students.map((s) => new Option(s.student_id, s.student_id)));
  studentFilter.value = student ? student.student_id : "";
  document.title = student ? `${student.student_id} · TutorLens` : "TutorLens dashboard";
  view.replaceChildren(...(student ? studentPage(student) : overviewPage(students)));
}

const classes = [...new Set(data.students.map((s) => s.class))].sort((a, b) => a - b);
classFilter.append(new Option("All classes", ""), ...classes.map((c) => new Option(`Class ${c}`, c)));
document.getElementById("period").textContent =
  `Maths progress from ${longDate(data.first_date)} to ${longDate(data.last_date)}`;

classFilter.addEventListener("change", () => {
  if (location.hash.length > 1) location.hash = "";
  else render();
});
studentFilter.addEventListener("change", () => openStudent(studentFilter.value));
window.addEventListener("hashchange", () => { render(); window.scrollTo(0, 0); });
narrow.addEventListener("change", render);
render();
