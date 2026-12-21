const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");

// ============================================================
// Icon rendering
// ============================================================
const {
  FaLightbulb, FaProjectDiagram, FaLayerGroup, FaDatabase,
  FaBalanceScale, FaChartLine, FaLeaf, FaCogs, FaGlobeAsia,
  FaChartBar, FaCheckCircle, FaRocket, FaBolt, FaHistory,
  FaClock, FaExclamationTriangle, FaArrowRight, FaSolarPanel
} = require("react-icons/fa");

function renderIconSvg(IconComponent, color, size = 256) {
  return ReactDOMServer.renderToStaticMarkup(
    React.createElement(IconComponent, { color, size: String(size) })
  );
}

async function iconToBase64Png(IconComponent, color, size = 256) {
  const svg = renderIconSvg(IconComponent, color, size);
  const pngBuffer = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + pngBuffer.toString("base64");
}

// ============================================================
// Color palette — Ocean Gradient
// ============================================================
const C = {
  darkBg:    "0D3B66",
  navy:      "1A4B8C",
  teal:      "1C7293",
  tealLight: "2E9CCA",
  gold:      "F4D35E",
  goldDark:  "D4A017",
  lightBg:   "F7F9FC",
  cardBg:    "FFFFFF",
  textDark:  "1E293B",
  textMed:   "475569",
  textLight: "94A3B8",
  white:     "FFFFFF",
  red:       "DC2626",
  green:     "059669",
  orange:    "D97706",
};

// ============================================================
// Helpers — fresh options every call (no object reuse)
// ============================================================
const makeShadow = () => ({
  type: "outer", color: "000000", blur: 6, offset: 2, angle: 135, opacity: 0.12
});

const makeCardShadow = () => ({
  type: "outer", color: "000000", blur: 8, offset: 3, angle: 135, opacity: 0.10
});

// ============================================================
// Slide dimensions: LAYOUT_16x9 = 10" × 5.625"
// ============================================================
const SW = 10;
const SH = 5.625;
const MARGIN = 0.6;

// ============================================================
// Main
// ============================================================
async function main() {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9";
  pres.author = "xxs210";
  pres.title = "交直流混合微电网储能容量优化配置";

  // Pre-render icons
  const icons = {};
  const iconDefs = [
    ["lightbulb",    FaLightbulb,    C.white],
    ["layer",        FaLayerGroup,   C.teal],
    ["database",     FaDatabase,     C.teal],
    ["balance",      FaBalanceScale, C.teal],
    ["chartLine",    FaChartLine,    C.teal],
    ["leaf",         FaLeaf,         C.teal],
    ["cogs",         FaCogs,         C.teal],
    ["globe",        FaGlobeAsia,    C.teal],
    ["chartBar",     FaChartBar,     C.teal],
    ["check",        FaCheckCircle,  C.teal],
    ["rocket",       FaRocket,       C.white],
    ["bolt",         FaBolt,         C.teal],
    ["history",      FaHistory,      C.teal],
    ["clock",        FaClock,        C.teal],
    ["solar",        FaSolarPanel,   C.teal],
    ["checkWhite",   FaCheckCircle,  C.white],
    ["cogsWhite",    FaCogs,         C.white],
    ["boltWhite",    FaBolt,         C.white],
    ["chartWhite",   FaChartBar,     C.white],
    ["rocketWhite",  FaRocket,       C.white],
    ["leafGreen",    FaLeaf,         C.green],
    ["warning",      FaExclamationTriangle, C.orange],
    ["arrow",        FaArrowRight,   C.teal],
  ];
  for (const [name, comp, color] of iconDefs) {
    icons[name] = await iconToBase64Png(comp, "#" + color);
  }

  // ==========================================================
  // Slide 1 — Title (dark bg)
  // ==========================================================
  {
    const slide = pres.addSlide();
    slide.background = { color: C.darkBg };

    // Top accent bar
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 0, y: 0, w: 10, h: 0.06, fill: { color: C.gold }
    });

    // Decorative large circle (subtle)
    slide.addShape(pres.shapes.OVAL, {
      x: 7.2, y: -0.8, w: 4.0, h: 4.0,
      fill: { color: C.navy, transparency: 60 }
    });

    // Icon row
    slide.addImage({ data: icons.boltWhite, x: 1.0, y: 1.0, w: 0.5, h: 0.5 });
    slide.addImage({ data: icons.cogsWhite, x: 1.7, y: 1.0, w: 0.5, h: 0.5 });
    slide.addImage({ data: icons.chartWhite, x: 2.4, y: 1.0, w: 0.5, h: 0.5 });

    // Main title
    slide.addText("交直流混合微电网\n储能容量优化配置", {
      x: MARGIN, y: 1.6, w: 7.5, h: 2.0,
      fontSize: 40, fontFace: "Georgia", color: C.white, bold: true,
      lineSpacingMultiple: 1.3, margin: 0
    });

    // Subtitle
    slide.addText("基于双层优化与多算法交叉验证的全寿命周期成本最小化研究", {
      x: MARGIN, y: 3.5, w: 7.5, h: 0.6,
      fontSize: 16, fontFace: "Calibri", color: C.tealLight, margin: 0
    });

    // Bottom info bar
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 0, y: 4.8, w: 10, h: 0.825, fill: { color: C.navy }
    });
    slide.addText([
      { text: "黑龙江大庆 · 交直流混合微电网  ", options: { bold: true, fontSize: 13 } },
      { text: "|  5种储能  |  3种聚类  |  3种算法  |  4个Phase  |  3个跨区域场景", options: { fontSize: 12 } },
    ], {
      x: MARGIN, y: 4.95, w: 8.8, h: 0.5,
      fontFace: "Calibri", color: C.white, margin: 0
    });

    // Bottom gold accent
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 0, y: 5.565, w: 10, h: 0.06, fill: { color: C.gold }
    });
  }

  // ==========================================================
  // Slide 2 — 目录 (light bg, 2-column grid)
  // ==========================================================
  {
    const slide = pres.addSlide();
    slide.background = { color: C.lightBg };

    // Top accent bar
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 0, y: 0, w: 10, h: 0.05, fill: { color: C.navy }
    });

    slide.addText("目录", {
      x: MARGIN, y: 0.25, w: 4, h: 0.7,
      fontSize: 36, fontFace: "Georgia", color: C.textDark, bold: true, margin: 0
    });

    const tocItems = [
      ["01", "研究背景与问题定义"],
      ["02", "系统架构与储能选型"],
      ["03", "方法论：双层优化框架"],
      ["04", "数据预处理：场景削减"],
      ["05", "内层LP模型与TOU电价"],
      ["06", "研究演进：v1 → v2 → v3"],
      ["07", "碳排放约束与电池老化"],
      ["08", "多算法交叉验证"],
      ["09", "跨区域压力测试"],
      ["10", "核心结果与储能选型建议"],
    ];

    // 2-column layout: 5 left, 5 right
    const colX = [MARGIN, 5.2];
    const startY = 1.2;
    const rowH = 0.38;

    tocItems.forEach((item, i) => {
      const col = i < 5 ? 0 : 1;
      const row = i < 5 ? i : i - 5;
      const x = colX[col];
      const y = startY + row * rowH;

      // Number circle
      slide.addShape(pres.shapes.OVAL, {
        x: x, y: y + 0.04, w: 0.3, h: 0.3,
        fill: { color: C.navy }
      });
      slide.addText(item[0], {
        x: x, y: y + 0.04, w: 0.3, h: 0.3,
        fontSize: 11, fontFace: "Calibri", color: C.white, bold: true,
        align: "center", valign: "middle", margin: 0
      });
      // Item text
      slide.addText(item[1], {
        x: x + 0.42, y: y, w: 3.5, h: 0.38,
        fontSize: 14, fontFace: "Calibri", color: C.textDark, valign: "middle", margin: 0
      });
    });
  }

  // ==========================================================
  // Slide 3 — 研究背景 (light bg, icon rows)
  // ==========================================================
  {
    const slide = pres.addSlide();
    slide.background = { color: C.lightBg };
    slide.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.05, fill: { color: C.navy } });

    slide.addText("研究背景与问题定义", {
      x: MARGIN, y: 0.25, w: 8, h: 0.7,
      fontSize: 34, fontFace: "Georgia", color: C.textDark, bold: true, margin: 0
    });

    // Core problem statement — card
    slide.addShape(pres.shapes.RECTANGLE, {
      x: MARGIN, y: 1.1, w: 8.8, h: 0.85,
      fill: { color: C.cardBg }, shadow: makeCardShadow()
    });
    slide.addShape(pres.shapes.RECTANGLE, {
      x: MARGIN, y: 1.1, w: 0.08, h: 0.85, fill: { color: C.gold }
    });
    slide.addText([
      { text: "核心问题：", options: { bold: true, fontSize: 15, color: C.navy } },
      { text: "每种储能该配多大容量、多大功率，才能在保证供电可靠性的前提下，实现20年全寿命周期成本最低？", options: { fontSize: 14, color: C.textMed } },
    ], {
      x: MARGIN + 0.25, y: 1.15, w: 8.3, h: 0.75,
      fontFace: "Calibri", margin: 0, valign: "middle"
    });

    // Three reason cards
    const reasons = [
      { icon: "bolt", title: "光伏间歇性", desc: "白天出力高峰、夜间为零，\n阴雨天仅晴天的10-20%" },
      { icon: "layer", title: "多时间尺度", desc: "单一储能无法同时应对\n毫秒级到跨季节的波动" },
      { icon: "balance", title: "经济性约束", desc: "LCC = 投资+运维+更换\n-残值+运行成本" },
    ];

    reasons.forEach((r, i) => {
      const x = MARGIN + i * 3.0;
      const y = 2.2;

      slide.addShape(pres.shapes.RECTANGLE, {
        x: x, y: y, w: 2.7, h: 1.6,
        fill: { color: C.cardBg }, shadow: makeCardShadow()
      });
      // Icon in circle
      slide.addShape(pres.shapes.OVAL, {
        x: x + 1.05, y: y + 0.2, w: 0.6, h: 0.6,
        fill: { color: C.navy }
      });
      slide.addImage({ data: icons[r.icon], x: x + 1.17, y: y + 0.32, w: 0.36, h: 0.36 });
      slide.addText(r.title, {
        x: x + 0.15, y: y + 0.9, w: 2.4, h: 0.35,
        fontSize: 15, fontFace: "Calibri", color: C.textDark, bold: true, align: "center", margin: 0
      });
      slide.addText(r.desc, {
        x: x + 0.15, y: y + 1.22, w: 2.4, h: 0.4,
        fontSize: 11, fontFace: "Calibri", color: C.textMed, align: "center", margin: 0
      });
    });

    // Bottom: 5 storage types
    slide.addText("储能技术选型：5种储能覆盖全时间尺度", {
      x: MARGIN, y: 4.0, w: 5, h: 0.4,
      fontSize: 13, fontFace: "Calibri", color: C.textDark, bold: true, margin: 0
    });

    const storageTypes = [
      ["LFP锂电池", "主力能量\n管理", "850元/kWh"],
      ["VRB钒液流", "长时\n调峰", "3800元/kWh"],
      ["H2燃料电池", "跨日/跨季\n平衡", "5000元/kWh"],
      ["超级电容SC", "毫秒级\n频率调控", "10000元/kWh"],
      ["飞轮FW", "秒级\n功率支撑", "8000元/kWh"],
    ];

    storageTypes.forEach((s, i) => {
      const x = MARGIN + i * 1.82;
      slide.addShape(pres.shapes.RECTANGLE, {
        x: x, y: 4.4, w: 1.62, h: 0.95,
        fill: { color: i === 0 ? C.navy : C.cardBg },
        shadow: makeCardShadow()
      });
      const txtColor = i === 0 ? C.white : C.textDark;
      const descColor = i === 0 ? "CADCFC" : C.textMed;
      slide.addText([
        { text: s[0], options: { bold: true, fontSize: 11, color: txtColor, breakLine: true } },
        { text: s[1], options: { fontSize: 9, color: descColor } },
      ], {
        x: x + 0.08, y: 4.45, w: 1.46, h: 0.55,
        fontFace: "Calibri", align: "center", margin: 0
      });
      slide.addText(s[2], {
        x: x + 0.08, y: 5.0, w: 1.46, h: 0.25,
        fontSize: 9, fontFace: "Calibri", color: C.teal, align: "center", margin: 0
      });
    });
  }

  // ==========================================================
  // Slide 4 — 系统架构 (light bg, diagram-style)
  // ==========================================================
  {
    const slide = pres.addSlide();
    slide.background = { color: C.lightBg };
    slide.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.05, fill: { color: C.navy } });

    slide.addText("系统架构：交直流混合微电网", {
      x: MARGIN, y: 0.25, w: 8, h: 0.7,
      fontSize: 34, fontFace: "Georgia", color: C.textDark, bold: true, margin: 0
    });

    // DC Bus section (left)
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 0.4, y: 1.15, w: 4.4, h: 3.6,
      fill: { color: C.white }, shadow: makeCardShadow()
    });
    // DC header bar
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 0.4, y: 1.15, w: 4.4, h: 0.45, fill: { color: C.teal }
    });
    slide.addText("直流母线 (DC Bus) — 能量型储能", {
      x: 0.55, y: 1.18, w: 4, h: 0.4,
      fontSize: 14, fontFace: "Calibri", color: C.white, bold: true, margin: 0
    });

    // DC components
    const dcComps = [
      ["光伏阵列", "(PV)", "天然直流输出"],
      ["LFP锂电池", "能量型", "低成本主力"],
      ["VRB钒液流", "能量型", "超长寿命"],
      ["H2燃料电池", "长时型", "零碳基荷"],
    ];
    dcComps.forEach((c, i) => {
      const y = 1.75 + i * 0.68;
      slide.addShape(pres.shapes.RECTANGLE, {
        x: 0.6, y: y, w: 4.0, h: 0.55,
        fill: { color: i === 0 ? C.gold : C.navy, transparency: i === 0 ? 90 : 95 }
      });
      slide.addImage({ data: icons[i === 0 ? "solar" : "bolt"], x: 0.72, y: y + 0.1, w: 0.32, h: 0.32 });
      slide.addText([
        { text: c[0] + " ", options: { bold: true, fontSize: 13, color: C.textDark } },
        { text: c[1] + "  ", options: { fontSize: 11, color: C.teal, italic: true } },
        { text: c[2], options: { fontSize: 11, color: C.textMed } },
      ], {
        x: 1.15, y: y + 0.08, w: 3.3, h: 0.4,
        fontFace: "Calibri", valign: "middle", margin: 0
      });
    });

    // Center: DC/AC converter
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 4.5, y: 2.6, w: 1.0, h: 0.7,
      fill: { color: C.navy }
    });
    slide.addText("DC/AC\n变换器", {
      x: 4.5, y: 2.6, w: 1.0, h: 0.7,
      fontSize: 11, fontFace: "Calibri", color: C.white, bold: true,
      align: "center", valign: "middle", margin: 0
    });

    // AC Bus section (right)
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 5.2, y: 1.15, w: 4.4, h: 3.6,
      fill: { color: C.white }, shadow: makeCardShadow()
    });
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 5.2, y: 1.15, w: 4.4, h: 0.45, fill: { color: C.goldDark }
    });
    slide.addText("交流母线 (AC Bus) — 功率型储能", {
      x: 5.35, y: 1.18, w: 4, h: 0.4,
      fontSize: 14, fontFace: "Calibri", color: C.white, bold: true, margin: 0
    });

    const acComps = [
      ["超级电容 SC", "功率型", "响应 < 10ms"],
      ["飞轮 FW", "功率型", "20年长寿"],
      ["负载", "(负荷)", "96点/日"],
      ["主电网", "(并网点)", "TOU电价"],
    ];
    acComps.forEach((c, i) => {
      const y = 1.75 + i * 0.68;
      const bgColor = i >= 2 ? C.gold : C.navy; const bgTransp = i >= 2 ? 90 : 95;
      slide.addShape(pres.shapes.RECTANGLE, {
        x: 5.4, y: y, w: 4.0, h: 0.55,
        fill: { color: bgColor, transparency: bgTransp }
      });
      const iconName = i === 0 ? "bolt" : (i === 1 ? "cogs" : (i === 2 ? "chartBar" : "globe"));
      slide.addImage({ data: icons[iconName], x: 5.52, y: y + 0.1, w: 0.32, h: 0.32 });
      slide.addText([
        { text: c[0] + " ", options: { bold: true, fontSize: 13, color: C.textDark } },
        { text: c[1] + "  ", options: { fontSize: 11, color: C.orange, italic: true } },
        { text: c[2], options: { fontSize: 11, color: C.textMed } },
      ], {
        x: 5.95, y: y + 0.08, w: 3.3, h: 0.4,
        fontFace: "Calibri", valign: "middle", margin: 0
      });
    });

    // Design principle
    slide.addShape(pres.shapes.RECTANGLE, {
      x: MARGIN, y: 4.85, w: 8.8, h: 0.5,
      fill: { color: C.cardBg }, shadow: makeCardShadow()
    });
    slide.addText([
      { text: "设计原则：", options: { bold: true, color: C.navy } },
      { text: "能量型储能(LFP/VRB/H2)接直流侧减少AC/DC转换损耗  |  功率型储能(SC/FW)接交流侧靠近负载快速响应", options: { color: C.textMed } },
    ], {
      x: MARGIN + 0.15, y: 4.88, w: 8.5, h: 0.44,
      fontSize: 11, fontFace: "Calibri", valign: "middle", margin: 0
    });
  }

  // ==========================================================
  // Slide 5 — 方法论：双层优化 (light bg)
  // ==========================================================
  {
    const slide = pres.addSlide();
    slide.background = { color: C.lightBg };
    slide.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.05, fill: { color: C.navy } });

    slide.addText("方法论：双层优化框架", {
      x: MARGIN, y: 0.25, w: 8, h: 0.7,
      fontSize: 34, fontFace: "Georgia", color: C.textDark, bold: true, margin: 0
    });

    slide.addText("为什么需要双层？容量配置和运行调度是两个不同层次的问题，嵌套耦合。", {
      x: MARGIN, y: 0.85, w: 8.8, h: 0.35,
      fontSize: 12, fontFace: "Calibri", color: C.textMed, margin: 0
    });

    // Outer layer card
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 0.5, y: 1.35, w: 9.0, h: 1.5,
      fill: { color: C.cardBg }, shadow: makeCardShadow()
    });
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 0.5, y: 1.35, w: 0.08, h: 1.5, fill: { color: C.teal }
    });
    slide.addImage({ data: icons.cogs, x: 0.8, y: 1.55, w: 0.42, h: 0.42 });
    slide.addText("外层：启发式搜索 (GA / PSO / DE)", {
      x: 1.35, y: 1.45, w: 5, h: 0.4,
      fontSize: 18, fontFace: "Calibri", color: C.navy, bold: true, margin: 0
    });
    slide.addText([
      { text: "决策变量：", options: { bold: true } },
      { text: "[E_LFP, E_VRB, E_H2, E_SC, E_FW, P_LFP, P_VRB, P_H2, P_SC, P_FW, P_grid]  共11维\n", options: {} },
      { text: "目标函数：", options: { bold: true } },
      { text: "min LCC + Penalty(LER > 1%)\n", options: {} },
      { text: "搜索策略：", options: { bold: true } },
      { text: "30个体 × 25代，每代评估→选择→交叉→变异→精英保留", options: {} },
    ], {
      x: 1.35, y: 1.85, w: 7.8, h: 0.9,
      fontSize: 12, fontFace: "Calibri", color: C.textMed, margin: 0
    });

    // Arrow between layers
    slide.addText("容量参数  E, P  ↓        ↑  运行成本, LER", {
      x: 2.5, y: 2.88, w: 5, h: 0.3,
      fontSize: 11, fontFace: "Calibri", color: C.teal, align: "center", italic: true, margin: 0
    });

    // Inner layer card
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 0.5, y: 3.15, w: 9.0, h: 1.5,
      fill: { color: C.cardBg }, shadow: makeCardShadow()
    });
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 0.5, y: 3.15, w: 0.08, h: 1.5, fill: { color: C.goldDark }
    });
    slide.addImage({ data: icons.balance, x: 0.8, y: 3.35, w: 0.42, h: 0.42 });
    slide.addText("内层：线性规划 (LP / GLPK / HiGHS)", {
      x: 1.35, y: 3.25, w: 5.5, h: 0.4,
      fontSize: 18, fontFace: "Calibri", color: C.navy, bold: true, margin: 0
    });
    slide.addText([
      { text: "决策变量：", options: { bold: true } },
      { text: "充放电功率、SOC、购售电量、弃光、失电  ≈ 1824个连续变量\n", options: {} },
      { text: "目标函数：", options: { bold: true } },
      { text: "min 日运行成本(电量费用 + 失电惩罚 × 1000 + 弃光惩罚 × 0.1)\n", options: {} },
      { text: "求解策略：", options: { bold: true } },
      { text: "LP模板缓存 + 参数热替换 → 单次LP < 0.05s  |  MILP→LP放松（效率<100%时自动避免同时充放）", options: {} },
    ], {
      x: 1.35, y: 3.65, w: 7.8, h: 0.9,
      fontSize: 12, fontFace: "Calibri", color: C.textMed, margin: 0
    });

    // Bottom key insight
    slide.addShape(pres.shapes.RECTANGLE, {
      x: MARGIN, y: 4.85, w: 8.8, h: 0.5,
      fill: { color: C.navy, transparency: 92 }
    });
    slide.addText([
      { text: "核心洞察：", options: { bold: true, color: C.navy } },
      { text: "外层非凸非光滑 → 启发式全局搜索  |  内层线性 → LP精确求解  |  \"外层搜索 + 内层精确\"兼具全局搜索与局部最优性", options: { color: C.textMed } },
    ], {
      x: MARGIN + 0.12, y: 4.88, w: 8.56, h: 0.44,
      fontSize: 11, fontFace: "Calibri", valign: "middle", margin: 0
    });
  }

  // ==========================================================
  // Slide 6 — 数据预处理 (light bg)
  // ==========================================================
  {
    const slide = pres.addSlide();
    slide.background = { color: C.lightBg };
    slide.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.05, fill: { color: C.navy } });

    slide.addText("数据预处理：场景削减", {
      x: MARGIN, y: 0.25, w: 8, h: 0.7,
      fontSize: 34, fontFace: "Georgia", color: C.textDark, bold: true, margin: 0
    });

    // Z-score vs 3σ comparison
    slide.addShape(pres.shapes.RECTANGLE, {
      x: MARGIN, y: 1.1, w: 4.2, h: 1.8,
      fill: { color: C.cardBg }, shadow: makeCardShadow()
    });
    slide.addShape(pres.shapes.RECTANGLE, {
      x: MARGIN, y: 1.1, w: 4.2, h: 0.42, fill: { color: C.red }
    });
    slide.addText("v1: 3σ清洗 (已弃用)", {
      x: MARGIN + 0.15, y: 1.12, w: 3.9, h: 0.38,
      fontSize: 14, fontFace: "Calibri", color: C.white, bold: true, margin: 0
    });
    slide.addText([
      { text: "按日总出力偏离均值 > 3σ → 直接删除整天\n", options: { breakLine: true } },
      { text: "后果：阴雨天全部删除，优化器未见过极端天气，配的储能刚好够晴天用，极端天气即断电", options: {} },
    ], {
      x: MARGIN + 0.15, y: 1.65, w: 3.8, h: 1.1,
      fontSize: 11, fontFace: "Calibri", color: C.textMed, margin: 0
    });

    // Z-score
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 5.2, y: 1.1, w: 4.2, h: 1.8,
      fill: { color: C.cardBg }, shadow: makeCardShadow()
    });
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 5.2, y: 1.1, w: 4.2, h: 0.42, fill: { color: C.green }
    });
    slide.addText("v2+: Z-score清洗 (当前)", {
      x: 5.35, y: 1.12, w: 3.9, h: 0.38,
      fontSize: 14, fontFace: "Calibri", color: C.white, bold: true, margin: 0
    });
    slide.addText([
      { text: "逐时间点检测 |Z| > 4 → 仅修复传感器异常\n", options: { breakLine: true } },
      { text: "孤立零出力日(前后天均正常) → 传感器故障，移除\n", options: { breakLine: true } },
      { text: "连续低出力期(前后天也低) → 极端天气，保留\n", options: { breakLine: true } },
      { text: "结果：360天保留，含真实极端天气场景", options: {} },
    ], {
      x: 5.35, y: 1.65, w: 3.8, h: 1.1,
      fontSize: 11, fontFace: "Calibri", color: C.textMed, margin: 0
    });

    // Three clustering methods
    slide.addText("三种聚类方法对比（数据 → 8维特征 → PCA降维 → 聚类 → 3-4典型日）", {
      x: MARGIN, y: 3.05, w: 8.8, h: 0.4,
      fontSize: 14, fontFace: "Calibri", color: C.textDark, bold: true, margin: 0
    });

    const clusterMethods = [
      { name: "K-means", sub: "基于质心划分", key: "wc = 28%/39%/33%\n权重均衡 → 保守安全 → 高LCC", color: C.teal },
      { name: "层次聚类", sub: "Ward距离合并", key: "wc = 30%/0.3%/70%\n权重集中 → 追随主流 → 低LCC", color: C.goldDark },
      { name: "DBSCAN", sub: "密度连接", key: "wc = 0.8%/0.8%/0.8%/97.6%\n极端倾斜 → 忽视风险 → 最低LCC", color: C.orange },
    ];

    clusterMethods.forEach((m, i) => {
      const x = MARGIN + i * 3.0;
      slide.addShape(pres.shapes.RECTANGLE, {
        x: x, y: 3.5, w: 2.7, h: 1.8,
        fill: { color: C.cardBg }, shadow: makeCardShadow()
      });
      slide.addShape(pres.shapes.RECTANGLE, {
        x: x, y: 3.5, w: 2.7, h: 0.4, fill: { color: m.color }
      });
      slide.addText(m.name + " · " + m.sub, {
        x: x + 0.15, y: 3.52, w: 2.4, h: 0.35,
        fontSize: 13, fontFace: "Calibri", color: C.white, bold: true, margin: 0
      });
      slide.addText(m.key, {
        x: x + 0.15, y: 4.0, w: 2.4, h: 1.15,
        fontSize: 11, fontFace: "Calibri", color: C.textMed, margin: 0
      });
    });
  }

  // ==========================================================
  // Slide 7 — 内层LP模型 (light bg)
  // ==========================================================
  {
    const slide = pres.addSlide();
    slide.background = { color: C.lightBg };
    slide.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.05, fill: { color: C.navy } });

    slide.addText("内层LP模型与TOU电价", {
      x: MARGIN, y: 0.25, w: 8, h: 0.7,
      fontSize: 34, fontFace: "Georgia", color: C.textDark, bold: true, margin: 0
    });

    // LCC formula
    slide.addShape(pres.shapes.RECTANGLE, {
      x: MARGIN, y: 1.05, w: 8.8, h: 0.55,
      fill: { color: C.navy }
    });
    slide.addText("LCC = C_INV + C_OM + C_REP − C_RES + C_RUN", {
      x: MARGIN, y: 1.05, w: 8.8, h: 0.55,
      fontSize: 18, fontFace: "Georgia", color: C.white, bold: true,
      align: "center", valign: "middle", margin: 0
    });

    // Key constraints as cards
    const constraints = [
      { title: "设备容量约束", items: "P ≤ P_rated  (功率上限)\nP ≤ E × C_max  (C-rate约束)" },
      { title: "SOC状态约束", items: "SOC(t) = SOC(t-1) + η·Pc·Δt − Pd/η·Δt\nSOC ∈ [E·SOCmin, E·SOCmax]" },
      { title: "功率平衡(等式)", items: "P_PV + Σ(Pd−Pc) + P_buy − P_sell\n+ P_shortage = P_load + P_curtailment" },
      { title: "电网交互约束", items: "购/售电 ≤ P_grid_max\nTOU分时电价 6时段" },
    ];

    constraints.forEach((c, i) => {
      const col = i % 2;
      const row = Math.floor(i / 2);
      const x = MARGIN + col * 4.5;
      const y = 1.75 + row * 1.2;

      slide.addShape(pres.shapes.RECTANGLE, {
        x: x, y: y, w: 4.2, h: 1.05,
        fill: { color: C.cardBg }, shadow: makeCardShadow()
      });
      slide.addShape(pres.shapes.RECTANGLE, {
        x: x, y: y, w: 0.07, h: 1.05, fill: { color: C.teal }
      });
      slide.addText(c.title, {
        x: x + 0.18, y: y + 0.05, w: 3.8, h: 0.3,
        fontSize: 13, fontFace: "Calibri", color: C.navy, bold: true, margin: 0
      });
      slide.addText(c.items, {
        x: x + 0.18, y: y + 0.35, w: 3.8, h: 0.65,
        fontSize: 10, fontFace: "Consolas", color: C.textMed, margin: 0
      });
    });

    // TOU table
    slide.addText("TOU分时电价 (6时段)", {
      x: MARGIN, y: 4.2, w: 3, h: 0.35,
      fontSize: 12, fontFace: "Calibri", color: C.textDark, bold: true, margin: 0
    });

    const touData = [
      ["谷时", "23:00-07:00", "0.35 元/kWh", "0.30"],
      ["平时", "07:00-10:00", "0.70 元/kWh", "0.30"],
      ["峰时", "10:00-15:00", "1.20 元/kWh", "0.30"],
      ["平时", "15:00-18:00", "0.70 元/kWh", "0.30"],
      ["尖峰", "18:00-21:00", "1.50 元/kWh", "0.30"],
      ["谷时", "21:00-23:00", "0.35 元/kWh", "0.30"],
    ];

    const touHeader = [
      { text: "时段", options: { bold: true, color: C.white, fontSize: 10 } },
      { text: "时间", options: { bold: true, color: C.white, fontSize: 10 } },
      { text: "购电价", options: { bold: true, color: C.white, fontSize: 10 } },
      { text: "售电价", options: { bold: true, color: C.white, fontSize: 10 } },
    ];

    const touRows = [];
    touRows.push(touHeader.map(h => ({ text: h.text, options: h.options })));
    touData.forEach(row => {
      touRows.push(row.map((cell, ci) => ({
        text: cell,
        options: { fontSize: 10, color: ci === 2 && row[0] === "尖峰" ? C.red : C.textDark, bold: ci === 2 && row[0] === "尖峰" }
      })));
    });

    slide.addTable(touRows, {
      x: 5.0, y: 4.15, w: 4.4,
      colW: [0.7, 1.2, 1.3, 1.0],
      border: { pt: 0.5, color: "D1D5DB" },
      rowH: [0.28, 0.25, 0.25, 0.25, 0.25, 0.25, 0.25],
      fill: { color: C.cardBg },
      autoPage: false
    });

    // Color header row
    // Key insight below
    slide.addText([
      { text: "关键设计：", options: { bold: true, color: C.navy } },
      { text: "售电价 0.30 元 < 谷时购电 0.35 元 → 防止套利  |  MILP→LP放松，充放电效率 < 100% 保证自动避免同时充放", options: { color: C.textMed } },
    ], {
      x: MARGIN, y: 4.85, w: 8.8, h: 0.5,
      fontSize: 10, fontFace: "Calibri", margin: 0
    });
  }

  // ==========================================================
  // Slide 8 — 研究演进 v1→v2→v3 (light bg, timeline)
  // ==========================================================
  {
    const slide = pres.addSlide();
    slide.background = { color: C.lightBg };
    slide.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.05, fill: { color: C.navy } });

    slide.addText("研究演进：v1 → v2 → v3", {
      x: MARGIN, y: 0.25, w: 8, h: 0.7,
      fontSize: 34, fontFace: "Georgia", color: C.textDark, bold: true, margin: 0
    });

    // Timeline line
    slide.addShape(pres.shapes.LINE, {
      x: 1.2, y: 1.6, w: 7.6, h: 0,
      line: { color: C.tealLight, width: 3 }
    });

    const versions = [
      {
        v: "v1 基线", x: 0.5, w: 2.6, color: C.textLight,
        items: "3σ清洗 + K-means\nGA + GLPK LP\nLCC = 523.86 万\nLER = 1.00%\n→ 极端天气被删除\n→ 鲁棒性不足"
      },
      {
        v: "v2 数据方法", x: 3.5, w: 2.8, color: C.teal,
        items: "Z-score + 3种聚类\nGA + GLPK LP\nK-means: 526万\n层次: 467万\nDBSCAN: 325万\n→ 权重分布是关键"
      },
      {
        v: "v3 Phase 1-4", x: 6.8, w: 2.8, color: C.navy,
        items: "P1: 电网+TOU → 338万\nP2: 碳排放+碳税\nP3: 动态寿命模型\nP4: GA/PSO/DE对比\n→ 全局最优 412.91万"
      },
    ];

    versions.forEach((ver) => {
      // Circle on timeline
      slide.addShape(pres.shapes.OVAL, {
        x: ver.x + 0.95, y: 1.45, w: 0.3, h: 0.3,
        fill: { color: ver.color === C.textLight ? C.textLight : ver.color }
      });
      // Version label
      slide.addText(ver.v, {
        x: ver.x + 0.1, y: 1.05, w: ver.w - 0.2, h: 0.35,
        fontSize: 15, fontFace: "Calibri", color: ver.color === C.textLight ? C.textMed : ver.color,
        bold: true, align: "center", margin: 0
      });
      // Card
      slide.addShape(pres.shapes.RECTANGLE, {
        x: ver.x, y: 1.9, w: ver.w, h: 2.15,
        fill: { color: C.cardBg }, shadow: makeCardShadow()
      });
      slide.addShape(pres.shapes.RECTANGLE, {
        x: ver.x, y: 1.9, w: ver.w, h: 0.06, fill: { color: ver.color === C.textLight ? C.textLight : ver.color }
      });
      slide.addText(ver.items, {
        x: ver.x + 0.12, y: 2.05, w: ver.w - 0.24, h: 1.9,
        fontSize: 10, fontFace: "Calibri", color: C.textMed, margin: 0
      });
    });

    // Bottom summary
    slide.addShape(pres.shapes.RECTANGLE, {
      x: MARGIN, y: 4.25, w: 8.8, h: 0.75,
      fill: { color: C.navy, transparency: 92 }
    });
    slide.addText([
      { text: "演进核心：", options: { bold: true, color: C.navy, fontSize: 12 } },
      { text: "数据清洗从粗放到精细 → 电网交互引入降低36%成本 → 碳约束+老化使模型更接近真实 → 多算法验证增强可信度\n", options: { breakLine: true, fontSize: 11, color: C.textMed } },
      { text: "代码层面：", options: { bold: true, color: C.navy, fontSize: 12 } },
      { text: "solve_inner_model 保持核心结构不变，逐Phase扩展约束和目标项  →  统一实验框架保证各Phase结果可比", options: { fontSize: 11, color: C.textMed } },
    ], {
      x: MARGIN + 0.15, y: 4.28, w: 8.5, h: 0.7,
      fontFace: "Calibri", margin: 0
    });

    // Big numbers
    slide.addText("523万", {
      x: 0.6, y: 5.0, w: 1.8, h: 0.45,
      fontSize: 22, fontFace: "Georgia", color: C.textLight, bold: true, align: "center", margin: 0
    });
    slide.addText("v1 LCC", { x: 0.6, y: 5.3, w: 1.8, h: 0.2, fontSize: 8, fontFace: "Calibri", color: C.textLight, align: "center", margin: 0 });

    slide.addText("338万", {
      x: 3.5, y: 5.0, w: 2.0, h: 0.45,
      fontSize: 22, fontFace: "Georgia", color: C.teal, bold: true, align: "center", margin: 0
    });
    slide.addText("v3+电网 (K-means)", { x: 3.5, y: 5.3, w: 2.0, h: 0.2, fontSize: 8, fontFace: "Calibri", color: C.teal, align: "center", margin: 0 });

    slide.addText("412.91万", {
      x: 6.5, y: 5.0, w: 2.2, h: 0.45,
      fontSize: 22, fontFace: "Georgia", color: C.navy, bold: true, align: "center", margin: 0
    });
    slide.addText("全局最优 (PSO+Hier)", { x: 6.5, y: 5.3, w: 2.2, h: 0.2, fontSize: 8, fontFace: "Calibri", color: C.navy, align: "center", margin: 0 });
  }

  // ==========================================================
  // Slide 9 — 碳排放与老化模型 (light bg)
  // ==========================================================
  {
    const slide = pres.addSlide();
    slide.background = { color: C.lightBg };
    slide.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.05, fill: { color: C.navy } });

    slide.addText("碳排放约束与电池老化模型", {
      x: MARGIN, y: 0.25, w: 8.5, h: 0.7,
      fontSize: 34, fontFace: "Georgia", color: C.textDark, bold: true, margin: 0
    });

    // Left: Carbon
    slide.addShape(pres.shapes.RECTANGLE, {
      x: MARGIN, y: 1.1, w: 4.2, h: 2.6,
      fill: { color: C.cardBg }, shadow: makeCardShadow()
    });
    slide.addShape(pres.shapes.RECTANGLE, {
      x: MARGIN, y: 1.1, w: 4.2, h: 0.42, fill: { color: C.green }
    });
    slide.addImage({ data: icons.leafGreen, x: MARGIN + 0.12, y: 1.14, w: 0.3, h: 0.3 });
    slide.addText("碳排放约束 (Phase 2)", {
      x: MARGIN + 0.5, y: 1.13, w: 3.5, h: 0.38,
      fontSize: 15, fontFace: "Calibri", color: C.white, bold: true, margin: 0
    });

    slide.addText([
      { text: "碳预算约束（硬约束）：\n", options: { bold: true, fontSize: 11 } },
      { text: "Σ P_grid(t) × 0.25h × 0.785 kgCO2/kWh ≤ CB_daily\n\n", options: { fontSize: 11 } },
      { text: "碳税机制（软约束）：\n", options: { bold: true, fontSize: 11 } },
      { text: "超出碳预算 × 0.05 元/kgCO2 → 内化到购电成本\n\n", options: { fontSize: 11 } },
      { text: "4个等级：无约束 | 800 | 500 | 300 kgCO2/天\n", options: { fontSize: 11 } },
      { text: "发现：DBSCAN碳排放始终最低(1.1吨/年)\n→ 权重集中在高光伏日，电网购电本身就少", options: { fontSize: 11, color: C.teal } },
    ], {
      x: MARGIN + 0.15, y: 1.65, w: 3.8, h: 2.0,
      fontFace: "Calibri", color: C.textMed, margin: 0
    });

    // Right: Aging
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 5.2, y: 1.1, w: 4.2, h: 2.6,
      fill: { color: C.cardBg }, shadow: makeCardShadow()
    });
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 5.2, y: 1.1, w: 4.2, h: 0.42, fill: { color: C.orange }
    });
    slide.addImage({ data: icons.clock, x: 5.32, y: 1.14, w: 0.3, h: 0.3 });
    slide.addText("电池老化模型 (Phase 3)", {
      x: 5.7, y: 1.13, w: 3.5, h: 0.38,
      fontSize: 15, fontFace: "Calibri", color: C.white, bold: true, margin: 0
    });

    slide.addText([
      { text: "固定寿命 → 动态寿命：\n", options: { bold: true, fontSize: 11 } },
      { text: "日循环次数 = 日放电量 / 可用容量\n循环寿命 = 标称次数 / 年循环次数\n动态寿命 = min(循环寿命, 日历寿命)\n\n", options: { fontSize: 11 } },
      { text: "老化系数嵌入内层LP目标函数：\n", options: { bold: true, fontSize: 11 } },
      { text: "LFP: 0.0002 元/kWh (最高)\nSC: 0.000005 元/kWh (最低)\n→ LP调度时感知老化成本差异\n\n", options: { fontSize: 11 } },
      { text: "结果：LCC普遍上升15-20%\n固定寿命模型低估了真实成本", options: { fontSize: 11, color: C.red } },
    ], {
      x: 5.35, y: 1.65, w: 3.8, h: 2.0,
      fontFace: "Calibri", color: C.textMed, margin: 0
    });

    // Bottom: Dynamic lifespan example
    slide.addShape(pres.shapes.RECTANGLE, {
      x: MARGIN, y: 3.95, w: 8.8, h: 1.4,
      fill: { color: C.cardBg }, shadow: makeCardShadow()
    });
    slide.addText("动态寿命数值示例：LFP 标称3000次/日历10年", {
      x: MARGIN + 0.15, y: 4.0, w: 5, h: 0.3,
      fontSize: 12, fontFace: "Calibri", color: C.navy, bold: true, margin: 0
    });

    const agingExample = [
      ["使用强度", "日循环次数", "循环寿命", "动态寿命", "20年更换次数"],
      ["轻度使用", "0.5次/天", "16.4年", "10年(日历限制)", "1次"],
      ["中度使用", "1次/天", "8.2年", "8.2年", "2次"],
      ["重度使用", "2次/天", "4.1年", "4.1年", "4次"],
    ];

    const agingTable = agingExample.map((row, ri) =>
      row.map(cell => ({
        text: cell,
        options: {
          fontSize: 10,
          color: ri === 0 ? C.white : C.textDark,
          bold: ri === 0,
          fill: ri === 0 ? { color: C.navy } : undefined
        }
      }))
    );

    slide.addTable(agingTable, {
      x: MARGIN + 0.15, y: 4.3, w: 8.5,
      colW: [1.5, 1.8, 1.6, 2.0, 1.6],
      border: { pt: 0.5, color: "D1D5DB" },
      rowH: [0.28, 0.25, 0.25, 0.25],
    });
  }

  // ==========================================================
  // Slide 10 — 多算法交叉验证 (light bg)
  // ==========================================================
  {
    const slide = pres.addSlide();
    slide.background = { color: C.lightBg };
    slide.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.05, fill: { color: C.navy } });

    slide.addText("多算法交叉验证", {
      x: MARGIN, y: 0.25, w: 8, h: 0.7,
      fontSize: 34, fontFace: "Georgia", color: C.textDark, bold: true, margin: 0
    });

    slide.addText("三种启发式算法求解同一问题 → 交叉验证避免局部最优", {
      x: MARGIN, y: 0.85, w: 8.8, h: 0.3,
      fontSize: 12, fontFace: "Calibri", color: C.textMed, margin: 0
    });

    // Algorithm cards
    const algos = [
      {
        name: "遗传算法 (GA)", color: C.teal,
        desc: "选择·交叉·变异",
        formula: "child = p1 + α·(p2−p1)\ngene += N(0, 0.1×range)",
        result: "平均: 504万\n最优: 415.85万\n耗时: 23 min",
        insight: "收敛最快、结果稳定"
      },
      {
        name: "粒子群 (PSO)", color: C.goldDark,
        desc: "个体+社会认知",
        formula: "v = w·v + c1·r1·(pbest−x)\n     + c2·r2·(gbest−x)\nw: 0.9→0.4",
        result: "平均: 514万\n最优: 412.91万\n耗时: 26 min",
        insight: "全局搜索最强"
      },
      {
        name: "差分进化 (DE)", color: C.orange,
        desc: "差分向量变异",
        formula: "trial[j] = x_r1[j]\n  + F·(x_r2[j]−x_r3[j])\nF=0.8, CR=0.9",
        result: "平均: 596万\n最优: 557.28万\n耗时: 25 min",
        insight: "收敛较慢、易局部最优"
      },
    ];

    algos.forEach((a, i) => {
      const x = MARGIN + i * 3.0;

      slide.addShape(pres.shapes.RECTANGLE, {
        x: x, y: 1.25, w: 2.7, h: 2.6,
        fill: { color: C.cardBg }, shadow: makeCardShadow()
      });
      slide.addShape(pres.shapes.RECTANGLE, {
        x: x, y: 1.25, w: 2.7, h: 0.45, fill: { color: a.color }
      });
      slide.addText(a.name, {
        x: x + 0.1, y: 1.27, w: 2.5, h: 0.4,
        fontSize: 13, fontFace: "Calibri", color: C.white, bold: true, margin: 0
      });
      slide.addText(a.desc, {
        x: x + 0.1, y: 1.78, w: 2.5, h: 0.25,
        fontSize: 10, fontFace: "Calibri", color: a.color, italic: true, margin: 0
      });
      slide.addText(a.formula, {
        x: x + 0.1, y: 2.05, w: 2.5, h: 0.85,
        fontSize: 9, fontFace: "Consolas", color: C.textMed, margin: 0
      });
      // Result highlight
      slide.addShape(pres.shapes.RECTANGLE, {
        x: x + 0.1, y: 2.95, w: 2.5, h: 0.78,
        fill: { color: C.lightBg }
      });
      slide.addText([
        { text: a.result, options: { fontSize: 9, color: C.textDark } },
        { text: "\n" + a.insight, options: { fontSize: 9, color: a.color, bold: true, italic: true } },
      ], {
        x: x + 0.18, y: 2.95, w: 2.34, h: 0.78,
        fontFace: "Calibri", margin: 0
      });
    });

    // Bottom result highlight
    slide.addShape(pres.shapes.RECTANGLE, {
      x: MARGIN, y: 4.1, w: 8.8, h: 0.75,
      fill: { color: C.navy }
    });
    slide.addText([
      { text: "全局最优解：", options: { bold: true, fontSize: 16, color: C.gold } },
      { text: "PSO + 层次聚类  →  LCC = 412.91 万元  →  LFP: 1235 kWh / 141 kW  |  电网: 276 kW  |  其他储能几乎不配置", options: { fontSize: 13, color: C.white } },
    ], {
      x: MARGIN + 0.2, y: 4.13, w: 8.4, h: 0.7,
      fontFace: "Calibri", valign: "middle", margin: 0
    });

    // Additional algorithm comparison data
    const algoData = [
      ["× K-means", "428.03万 (GA)", "486.42万 (PSO)", "568.60万 (DE)"],
      ["× 层次聚类", "415.85万 (GA)", "412.91万 (PSO)", "557.28万 (DE)"],
      ["× DBSCAN", "428.02万 (GA)", "490.58万 (PSO)", "602.20万 (DE)"],
    ];

    const algoHeader = [
      { text: "组合", options: { bold: true, color: C.white, fontSize: 9 } },
      { text: "GA", options: { bold: true, color: C.white, fontSize: 9 } },
      { text: "PSO", options: { bold: true, color: C.white, fontSize: 9 } },
      { text: "DE", options: { bold: true, color: C.white, fontSize: 9 } },
    ];

    const algoTable = [algoHeader, ...algoData.map(row =>
      row.map((cell, ci) => ({
        text: cell,
        options: {
          fontSize: 9,
          color: ci === 0 ? C.textDark : (row[1] && row[1].includes("412") ? C.goldDark : C.textMed),
          bold: ci === 0 || (ci > 1 && row[ci - 1] && row[ci - 1].includes("412"))
        }
      }))
    )];

    slide.addTable(algoTable, {
      x: MARGIN, y: 5.0, w: 8.8,
      colW: [2.2, 2.2, 2.2, 2.2],
      border: { pt: 0.5, color: "D1D5DB" },
      rowH: [0.25, 0.22, 0.22, 0.22],
      fill: { color: C.cardBg },
      autoPage: false
    });
  }

  // ==========================================================
  // Slide 11 — 跨区域压力测试 (light bg)
  // ==========================================================
  {
    const slide = pres.addSlide();
    slide.background = { color: C.lightBg };
    slide.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.05, fill: { color: C.navy } });

    slide.addText("跨区域压力测试", {
      x: MARGIN, y: 0.25, w: 8, h: 0.7,
      fontSize: 34, fontFace: "Georgia", color: C.textDark, bold: true, margin: 0
    });

    slide.addText("大庆方法推广至Kaggle印度数据 → 4种气候区域 → 验证泛化能力", {
      x: MARGIN, y: 0.85, w: 8.8, h: 0.3,
      fontSize: 12, fontFace: "Calibri", color: C.textMed, margin: 0
    });

    const regions = [
      { name: "大庆 (温带)", icon: "cogs", desc: "四季分明\n中等辐照", lcc: "412.91万", color: C.navy },
      { name: "Desert (沙漠)", icon: "solar", desc: "高辐照 >2000\n光伏过剩", lcc: "141.59万", color: C.orange },
      { name: "Nordic (北欧)", icon: "globe", desc: "低辐照 <1000\n光伏不足", lcc: "322.51万", color: C.teal },
      { name: "Monsoon (季风)", icon: "bolt", desc: "雨季旱季分明\n出力剧烈波动", lcc: "308.74万", color: C.green },
    ];

    regions.forEach((r, i) => {
      const x = MARGIN + i * 2.3;
      slide.addShape(pres.shapes.RECTANGLE, {
        x: x, y: 1.3, w: 2.0, h: 2.4,
        fill: { color: C.cardBg }, shadow: makeCardShadow()
      });
      // Icon circle
      slide.addShape(pres.shapes.OVAL, {
        x: x + 0.7, y: 1.45, w: 0.6, h: 0.6,
        fill: { color: r.color }
      });
      slide.addImage({ data: icons[r.icon], x: x + 0.82, y: 1.57, w: 0.36, h: 0.36 });
      slide.addText(r.name, {
        x: x + 0.1, y: 2.15, w: 1.8, h: 0.35,
        fontSize: 13, fontFace: "Calibri", color: C.textDark, bold: true, align: "center", margin: 0
      });
      slide.addText(r.desc, {
        x: x + 0.1, y: 2.5, w: 1.8, h: 0.55,
        fontSize: 10, fontFace: "Calibri", color: C.textMed, align: "center", margin: 0
      });
      // LCC callout
      slide.addText(r.lcc, {
        x: x + 0.1, y: 3.15, w: 1.8, h: 0.4,
        fontSize: 18, fontFace: "Georgia", color: r.color, bold: true, align: "center", margin: 0
      });
    });

    // Cross-region results table
    const crossData = [
      ["Desert", "K-means", "755.33万", "0.00%", "349.5"],
      ["Desert", "Hierarchical", "141.59万", "0.00%", "393.2"],
      ["Nordic", "K-means", "322.51万", "0.00%", "273.4"],
      ["Nordic", "Hierarchical", "424.82万", "0.00%", "266.7"],
      ["Monsoon", "K-means", "448.47万", "0.00%", "265.5"],
      ["Monsoon", "Hierarchical", "308.74万", "0.00%", "187.9"],
    ];

    const crossHeader = [
      { text: "区域", options: { bold: true, color: C.white, fontSize: 10 } },
      { text: "聚类", options: { bold: true, color: C.white, fontSize: 10 } },
      { text: "LCC", options: { bold: true, color: C.white, fontSize: 10 } },
      { text: "LER", options: { bold: true, color: C.white, fontSize: 10 } },
      { text: "Grid(kW)", options: { bold: true, color: C.white, fontSize: 10 } },
    ];

    const crossTable = [crossHeader, ...crossData.map(row =>
      row.map(cell => ({
        text: cell,
        options: { fontSize: 9, color: C.textDark }
      }))
    )];

    slide.addTable(crossTable, {
      x: 1.0, y: 3.85, w: 8.0,
      colW: [1.5, 1.8, 1.5, 1.2, 1.5],
      border: { pt: 0.5, color: "D1D5DB" },
      rowH: [0.28, 0.25, 0.25, 0.25, 0.25, 0.25, 0.25],
      fill: { color: C.cardBg },
      autoPage: false
    });

    // Key finding
    slide.addShape(pres.shapes.RECTANGLE, {
      x: MARGIN, y: 5.1, w: 8.8, h: 0.35,
      fill: { color: C.navy, transparency: 92 }
    });
    slide.addText([
      { text: "核心发现：", options: { bold: true, color: C.navy } },
      { text: "所有6个场景 LER = 0% → 模型泛化能力验证通过  |  Desert区域LCC跨度极大(142-755万) → 高辐照场景对聚类方法极度敏感", options: { color: C.textMed } },
    ], {
      x: MARGIN + 0.12, y: 5.1, w: 8.56, h: 0.35,
      fontSize: 10, fontFace: "Calibri", valign: "middle", margin: 0
    });
  }

  // ==========================================================
  // Slide 12 — 核心结果 (light bg)
  // ==========================================================
  {
    const slide = pres.addSlide();
    slide.background = { color: C.lightBg };
    slide.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.05, fill: { color: C.navy } });

    slide.addText("核心结果与成本分析", {
      x: MARGIN, y: 0.25, w: 8, h: 0.7,
      fontSize: 34, fontFace: "Georgia", color: C.textDark, bold: true, margin: 0
    });

    // Big stat callouts
    const stats = [
      { value: "412.91万", label: "全局最优LCC (PSO+Hier)", color: C.navy },
      { value: "0.00%", label: "LER (全部场景)", color: C.green },
      { value: "~570元/天", label: "日均综合成本", color: C.teal },
      { value: "99%+", label: "LFP容量占比", color: C.goldDark },
    ];

    stats.forEach((s, i) => {
      const x = MARGIN + i * 2.3;
      slide.addShape(pres.shapes.RECTANGLE, {
        x: x, y: 1.1, w: 2.0, h: 1.2,
        fill: { color: C.cardBg }, shadow: makeCardShadow()
      });
      slide.addText(s.value, {
        x: x, y: 1.15, w: 2.0, h: 0.65,
        fontSize: 28, fontFace: "Georgia", color: s.color, bold: true, align: "center", margin: 0
      });
      slide.addText(s.label, {
        x: x, y: 1.75, w: 2.0, h: 0.4,
        fontSize: 9, fontFace: "Calibri", color: C.textMed, align: "center", margin: 0
      });
    });

    // Three key findings
    const findings = [
      {
        title: "发现一：LFP是绝对主力",
        color: C.teal,
        body: "所有场景LFP容量占比 > 99%，VRB/H2/SC/FW几乎不配置。\n原因：单位成本最低(850元/kWh)、C-rate=0.5覆盖光伏波动时间尺度。\n功率型储能(SC/FW)在15分钟分辨率下秒级优势无法体现。"
      },
      {
        title: "发现二：权重分布是隐性关键",
        color: C.goldDark,
        body: "聚类权重比聚类质量更影响优化结果。\nK-means (均衡) → 安全但贵 | 层次 (集中) → 便宜但偏激\nDBSCAN (极端倾斜) → 识别了危险但选择性忽视 → LCC最低但极端日LER达58%"
      },
      {
        title: "发现三：电网大幅降低系统成本",
        color: C.navy,
        body: "引入电网交互后 LCC从526万降至338万 (降36%)。\n电网充当\"无限大储能\"，LFP容量从3279→1311 kWh (降60%)。\nLER从1%波动降至全局0%，供电可靠性提升到100%。"
      },
    ];

    findings.forEach((f, i) => {
      const x = MARGIN + i * 3.0;
      slide.addShape(pres.shapes.RECTANGLE, {
        x: x, y: 2.5, w: 2.7, h: 2.1,
        fill: { color: C.cardBg }, shadow: makeCardShadow()
      });
      slide.addShape(pres.shapes.RECTANGLE, {
        x: x, y: 2.5, w: 2.7, h: 0.06, fill: { color: f.color }
      });
      slide.addText(f.title, {
        x: x + 0.12, y: 2.62, w: 2.46, h: 0.32,
        fontSize: 12, fontFace: "Calibri", color: f.color, bold: true, margin: 0
      });
      slide.addText(f.body, {
        x: x + 0.12, y: 2.98, w: 2.46, h: 1.55,
        fontSize: 9, fontFace: "Calibri", color: C.textMed, margin: 0
      });
    });

    // Cost breakdown at bottom
    slide.addText("最优解成本分解 (PSO+Hierarchical, LCC=412.91万)", {
      x: MARGIN, y: 4.7, w: 6, h: 0.3,
      fontSize: 11, fontFace: "Calibri", color: C.textDark, bold: true, margin: 0
    });

    const costBreakdown = [
      ["投资 C_INV", "运维 C_OM", "更换 C_REP", "残值 C_RES", "运行 C_RUN"],
      ["~168万 (41%)", "~53万 (13%)", "~67万 (16%)", "~−13万 (−3%)", "~138万 (33%)"],
    ];

    const costTable = costBreakdown.map((row, ri) =>
      row.map(cell => ({
        text: cell,
        options: {
          fontSize: 9,
          color: ri === 0 ? C.white : C.textDark,
          bold: ri === 0,
          fill: ri === 0 ? { color: C.navy } : undefined,
          align: "center"
        }
      }))
    );

    slide.addTable(costTable, {
      x: MARGIN, y: 5.03, w: 8.8,
      colW: [1.76, 1.76, 1.76, 1.76, 1.76],
      border: { pt: 0.5, color: "D1D5DB" },
      rowH: [0.25, 0.25],
      autoPage: false
    });
  }

  // ==========================================================
  // Slide 13 — 储能选型建议 (light bg)
  // ==========================================================
  {
    const slide = pres.addSlide();
    slide.background = { color: C.lightBg };
    slide.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.05, fill: { color: C.navy } });

    slide.addText("储能选型建议与工程指导", {
      x: MARGIN, y: 0.25, w: 8, h: 0.7,
      fontSize: 34, fontFace: "Georgia", color: C.textDark, bold: true, margin: 0
    });

    // Recommendation cards
    const recs = [
      {
        icon: "check", title: "LFP锂电池 — 主力配置",
        color: C.teal,
        rec: "E = 1200-1300 kWh, P = 140-360 kW\n成本占比 > 90%，占总投资的绝对主导\n每kWh成本最低，性价比无可替代"
      },
      {
        icon: "warning", title: "VRB钒液流 — 辅助调峰",
        color: C.orange,
        rec: "E = 2-85 kWh（仅严格碳预算时需要）\n当前电价结构下经济性不占优\n若碳税大幅上升或VRB成本下降→重新评估"
      },
      {
        icon: "warning", title: "SC超级电容 + FW飞轮 — 不建议",
        color: C.red,
        rec: "当前数据分辨率15分钟 → 秒级波动被平滑\n毫秒级响应优势在模型中无法体现\n需提高时间分辨率(1分钟)后重新评估"
      },
      {
        icon: "check", title: "电网接口 — 必须保留",
        color: C.navy,
        rec: "P ≈ 275 kW，提供供电保障\n电网使LCC降低36%，LER降至0%\n建议售电价政策层面适当调整"
      },
    ];

    recs.forEach((r, i) => {
      const col = i % 2;
      const row = Math.floor(i / 2);
      const x = MARGIN + col * 4.5;
      const y = 1.1 + row * 1.1;

      slide.addShape(pres.shapes.RECTANGLE, {
        x: x, y: y, w: 4.2, h: 0.95,
        fill: { color: C.cardBg }, shadow: makeCardShadow()
      });
      slide.addShape(pres.shapes.RECTANGLE, {
        x: x, y: y, w: 0.07, h: 0.95, fill: { color: r.color }
      });
      slide.addImage({ data: icons[r.icon], x: x + 0.2, y: y + 0.2, w: 0.3, h: 0.3 });
      slide.addText(r.title, {
        x: x + 0.6, y: y + 0.08, w: 3.3, h: 0.3,
        fontSize: 13, fontFace: "Calibri", color: r.color, bold: true, margin: 0
      });
      slide.addText(r.rec, {
        x: x + 0.2, y: y + 0.42, w: 3.8, h: 0.48,
        fontSize: 9, fontFace: "Calibri", color: C.textMed, margin: 0
      });
    });

    // Final takeaway
    slide.addShape(pres.shapes.RECTANGLE, {
      x: MARGIN, y: 3.4, w: 8.8, h: 1.2,
      fill: { color: C.navy }
    });
    slide.addText([
      { text: "最终结论\n", options: { bold: true, fontSize: 18, color: C.gold } },
      { text: "在当前技术经济条件下，交直流混合微电网的最优储能配置是以LFP锂电池为主力（1200-1300 kWh）\n辅以适度电网接口（~275 kW）即可实现LER=0%且LCC最优。VRB/H2/SC/FW在当前成本结构下\n不具备经济竞争力，但技术进步或政策变化可能改变这一结论。", options: { fontSize: 13, color: C.white } },
    ], {
      x: MARGIN + 0.3, y: 3.5, w: 8.2, h: 1.0,
      fontFace: "Calibri", margin: 0, valign: "middle"
    });

    // Bottom metrics
    const finalStats = [
      { value: "412.91万", label: "20年总成本", sub: "~2.06万/年" },
      { value: "~570", label: "元/天", sub: "综合日成本" },
      { value: "0%", label: "失电率", sub: "供电可靠性100%" },
      { value: "36%", label: "成本降幅", sub: "电网引入后" },
    ];

    finalStats.forEach((s, i) => {
      const x = MARGIN + i * 2.3;
      slide.addText(s.value, {
        x: x, y: 4.75, w: 2.0, h: 0.4,
        fontSize: 20, fontFace: "Georgia", color: C.navy, bold: true, align: "center", margin: 0
      });
      slide.addText(s.label + "  " + s.sub, {
        x: x, y: 5.15, w: 2.0, h: 0.35,
        fontSize: 9, fontFace: "Calibri", color: C.textMed, align: "center", margin: 0
      });
    });
  }

  // ==========================================================
  // Slide 14 — 可拓展方向 + 致谢 (dark bg)
  // ==========================================================
  {
    const slide = pres.addSlide();
    slide.background = { color: C.darkBg };
    slide.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 10, h: 0.06, fill: { color: C.gold } });

    slide.addText("可拓展方向", {
      x: MARGIN, y: 0.3, w: 5, h: 0.65,
      fontSize: 34, fontFace: "Georgia", color: C.white, bold: true, margin: 0
    });

    // Three columns of future work
    const futureCols = [
      {
        title: "方法论层面",
        items: [
          "更高时间分辨率 (1min)\n体现SC/FW秒级价值",
          "随机规划替代确定\n典型日 · 场景树采样",
          "鲁棒优化 (min-max)\n针对最差场景优化",
          "多目标真帕累托前沿\n放宽电网约束使LER可变化",
        ]
      },
      {
        title: "应用层面",
        items: [
          "更多气候区域验证\n热带 · 高山 · 极地",
          "需求响应整合\n负载侧弹性建模",
          "氢储能完整建模\n电解槽+储氢+燃料电池",
          "光伏+储能联合规划\n同时优化装机与储配",
        ]
      },
      {
        title: "工程层面",
        items: [
          "实时能量管理策略\nMPC模型预测控制",
          "V2G电动汽车接入\n分布式储能灵活性",
          "多微网互联\n区域能源市场设计",
          "全生命周期评估 (LCA)\n制造→运营→回收",
        ]
      },
    ];

    futureCols.forEach((col, ci) => {
      const x = MARGIN + ci * 3.0;
      slide.addText(col.title, {
        x: x, y: 1.1, w: 2.5, h: 0.35,
        fontSize: 15, fontFace: "Calibri", color: C.gold, bold: true, margin: 0
      });
      col.items.forEach((item, ii) => {
        slide.addShape(pres.shapes.RECTANGLE, {
          x: x, y: 1.55 + ii * 0.82, w: 2.7, h: 0.7,
          fill: { color: C.navy, transparency: 40 }
        });
        slide.addText(item, {
          x: x + 0.12, y: 1.55 + ii * 0.82, w: 2.46, h: 0.7,
          fontSize: 9, fontFace: "Calibri", color: C.white, valign: "middle", margin: 0
        });
      });
    });

    // Thank you section
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 0, y: 4.5, w: 10, h: 1.125, fill: { color: C.navy }
    });

    slide.addImage({ data: icons.rocketWhite, x: 1.5, y: 4.7, w: 0.55, h: 0.55 });

    slide.addText("感谢聆听 · 欢迎提问", {
      x: 2.3, y: 4.55, w: 5.5, h: 0.7,
      fontSize: 30, fontFace: "Georgia", color: C.white, bold: true, margin: 0
    });

    slide.addText("交直流混合微电网储能容量优化配置  |  基于双层优化与多算法交叉验证", {
      x: 2.3, y: 5.15, w: 6, h: 0.3,
      fontSize: 11, fontFace: "Calibri", color: C.tealLight, margin: 0
    });

    // Bottom gold accent
    slide.addShape(pres.shapes.RECTANGLE, {
      x: 0, y: 5.565, w: 10, h: 0.06, fill: { color: C.gold }
    });
  }

  // ==========================================================
  // Write file
  // ==========================================================
  const outPath = "d:/能源互联网综合实验/实验结果_v3/汇报PPT_交直流混合微电网.pptx";
  await pres.writeFile({ fileName: outPath });
  console.log("PPTX written to: " + outPath);
}

main().catch(err => { console.error(err); process.exit(1); });
