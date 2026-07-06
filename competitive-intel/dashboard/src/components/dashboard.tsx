"use client";

import { useState } from "react";
import { themes, Theme } from "@/lib/theme";
import { CompetitorData, DashboardSummary, Recommendation, ContentGap } from "@/lib/data";

type View = "overview" | "diff" | "matrix" | "competitors" | "recs" | "gaps" | "narrative";
type Audience = "founder" | "product" | "marketing";
type Layout = "console" | "briefing";
type Layer = "raw" | "narrative" | "comparison";
type MatrixFocus = "all" | "lose" | "win";
type MatrixSort = "name" | "threat" | "lead";

interface Props {
  data: {
    summary: DashboardSummary | null;
    competitors: CompetitorData[];
    recommendations: Recommendation[];
    contentGaps: ContentGap[];
    narrative: Record<string, any> | null;
  };
}

export function Dashboard({ data }: Props) {
  const { summary, competitors, recommendations, contentGaps } = data;

  const [theme, setTheme] = useState<Theme>("dark");
  const [layout, setLayout] = useState<Layout>("console");
  const [view, setView] = useState<View>("overview");
  const [audience, setAudience] = useState<Audience>("founder");
  const [selectedComp, setSelectedComp] = useState(0);
  const [layer, setLayer] = useState<Layer>("raw");
  const [matrixFocus, setMatrixFocus] = useState<MatrixFocus>("all");
  const [matrixSort, setMatrixSort] = useState<MatrixSort>("name");
  const [cellSel, setCellSel] = useState<any>(null);

  const t = themes[theme];
  const themeStyle = Object.fromEntries(Object.entries(t)) as React.CSSProperties;
  const snapshot = summary?.last_updated ? new Date(summary.last_updated).toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" }) : "—";

  const featureKeys = competitors.length > 0 ? [...new Set(competitors.flatMap((c) => Object.keys(c.features || {})))] : [];
  const sel = competitors[selectedComp] || null;

  // Compute win/loss per competitor
  const compStats = competitors.map((c) => {
    let winUs = 0, winThem = 0;
    featureKeys.forEach((f) => {
      const feat = c.features?.[f];
      if (!feat) return;
      const vs = feat.vs_neatlogs || "";
      if (vs === "we_win" || vs === "weaker" || vs === "they_lack") winUs++;
      if (vs === "they_win" || vs === "stronger" || vs === "we_lack") winThem++;
    });
    return { winUs, winThem };
  });

  // Stats
  const stats = [
    { value: String(summary?.competitors_analyzed || competitors.length), label: "TRACKED" },
    { value: String(summary?.recommendations_summary?.build || recommendations.filter(r => r.verdict === "BUILD").length), label: "TO BUILD" },
    { value: String(summary?.recommendations_summary?.double_down || recommendations.filter(r => r.verdict?.includes("DOUBLE")).length), label: "MOATS" },
    { value: String(summary?.recommendations_summary?.monitor || recommendations.filter(r => r.verdict === "MONITOR").length), label: "MONITORING" },
    { value: String(summary?.content_gaps_count || contentGaps.length), label: "CONTENT GAPS" },
  ];

  // Navigation items
  const navItems: { id: View; label: string; icon: string }[] = [
    { id: "overview", label: "Overview", icon: "grid" },
    { id: "diff", label: "What Changed", icon: "alert" },
    { id: "matrix", label: "Feature Matrix", icon: "table" },
    { id: "competitors", label: "Competitors", icon: "users" },
    { id: "recs", label: "Recommendations", icon: "diamond" },
    { id: "gaps", label: "Content Gaps", icon: "dashed" },
    { id: "narrative", label: "Narrative", icon: "lines" },
  ];

  const mono = "font-family: 'JetBrains Mono', monospace";
  const sans = "font-family: 'Hanken Grotesk', system-ui, sans-serif";

  // Audience toggle
  const toggleAudience = (a: Audience) => {
    setAudience(audience === a ? "founder" : a);
  };

  return (
    <div style={themeStyle as any}>
      <div style={{ minHeight: "100vh", background: "var(--bg)", color: "var(--text)", fontFamily: "'Hanken Grotesk', system-ui, sans-serif", fontSize: 14, lineHeight: 1.5 }}>
        <div style={{ display: "flex", flexDirection: layout === "briefing" ? "column" : "row", minHeight: "100vh" }}>

          {/* ===== CONSOLE SIDEBAR ===== */}
          {layout === "console" && (
            <aside style={{ width: 248, flexShrink: 0, background: "var(--panel)", borderRight: "1px solid var(--border)", display: "flex", flexDirection: "column", position: "sticky", top: 0, height: "100vh" }}>
              {/* Logo */}
              <div style={{ padding: "20px 18px 16px", borderBottom: "1px solid var(--border)" }}>
                <div style={{ display: "flex", alignItems: "center", gap: 9 }}>
                  <div style={{ width: 26, height: 26, borderRadius: 7, background: "var(--accent)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                    <div style={{ width: 11, height: 11, border: "2px solid var(--accent-fg)", borderRadius: 3 }} />
                  </div>
                  <div>
                    <div style={{ fontWeight: 800, letterSpacing: "-0.02em", fontSize: 15 }}>Neatlogs</div>
                    <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9.5px", color: "var(--text-3)", letterSpacing: "0.04em" }}>COMPETITIVE INTEL</div>
                  </div>
                </div>
              </div>

              {/* Lens Switcher */}
              <div style={{ padding: "16px 14px 6px" }}>
                <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9.5px", color: "var(--text-3)", letterSpacing: "0.08em", padding: "0 4px 8px" }}>
                  LENS · {audience.toUpperCase()} {audience === "founder" ? "DEFAULT" : ""}
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
                  {(["product", "marketing"] as const).map((a) => (
                    <div key={a} onClick={() => toggleAudience(a)} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "8px 10px", borderRadius: 7, cursor: "pointer", background: audience === a ? "var(--panel-2)" : "transparent", border: audience === a ? "1px solid var(--border)" : "1px solid transparent" }}>
                      <span style={{ fontWeight: 500, textTransform: "capitalize" }}>{a}</span>
                      <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9.5px", color: "var(--text-3)" }}>{a === "product" ? "matrix · build" : "narrative · gaps"}</span>
                    </div>
                  ))}
                </div>
                <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9px", color: "var(--text-3)", padding: "9px 4px 0" }}>tap a lens again to return to Founder</div>
              </div>

              {/* Nav */}
              <nav style={{ padding: "14px 14px", display: "flex", flexDirection: "column", gap: 3, flex: 1 }}>
                {navItems.map((item) => (
                  <div key={item.id} onClick={() => setView(item.id)} style={{ display: "flex", alignItems: "center", gap: 10, padding: "8px 10px", borderRadius: 7, cursor: "pointer", fontSize: "13px", fontWeight: 500, background: view === item.id ? "var(--panel-2)" : "transparent", color: view === item.id ? "var(--text)" : "var(--text-2)", border: view === item.id ? "1px solid var(--border)" : "1px solid transparent" }}>
                    <span>{item.label}</span>
                  </div>
                ))}
              </nav>

              {/* Footer */}
              <div style={{ padding: 14, borderTop: "1px solid var(--border)", display: "flex", flexDirection: "column", gap: 10 }}>
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontFamily: "'JetBrains Mono', monospace", fontSize: "10px", color: "var(--text-3)" }}>
                  <span>weekly snapshot</span>
                  <span style={{ color: "var(--text-2)" }}>{snapshot}</span>
                </div>
                <div style={{ display: "flex", gap: 8 }}>
                  <button onClick={() => setTheme(theme === "dark" ? "light" : "dark")} style={{ flex: 1, cursor: "pointer", background: "var(--panel-2)", border: "1px solid var(--border)", color: "var(--text-2)", borderRadius: 7, padding: 7, fontFamily: "'JetBrains Mono', monospace", fontSize: "10.5px" }}>
                    {theme === "dark" ? "☀ Light" : "● Dark"}
                  </button>
                  <button onClick={() => setLayout("briefing")} style={{ flex: 1, cursor: "pointer", background: "var(--panel-2)", border: "1px solid var(--border)", color: "var(--text-2)", borderRadius: 7, padding: 7, fontFamily: "'JetBrains Mono', monospace", fontSize: "10.5px" }}>
                    Briefing ▸
                  </button>
                </div>
              </div>
            </aside>
          )}

          {/* ===== BRIEFING TOP RAIL ===== */}
          {layout === "briefing" && (
            <header style={{ background: "var(--panel)", borderBottom: "1px solid var(--border)", position: "sticky", top: 0, zIndex: 20 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 18, padding: "12px 26px" }}>
                <div style={{ display: "flex", alignItems: "center", gap: 9 }}>
                  <div style={{ width: 26, height: 26, borderRadius: 7, background: "var(--accent)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                    <div style={{ width: 11, height: 11, border: "2px solid var(--accent-fg)", borderRadius: 3 }} />
                  </div>
                  <div style={{ fontWeight: 800, letterSpacing: "-0.02em", fontSize: 15 }}>Neatlogs <span style={{ color: "var(--text-3)", fontWeight: 500 }}>Intel</span></div>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: 10, marginLeft: "auto" }}>
                  <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "10px", color: "var(--text-3)" }}>{audience.toUpperCase()} ·</span>
                  <div style={{ display: "flex", background: "var(--bg)", border: "1px solid var(--border)", borderRadius: 8, padding: 3, gap: 2 }}>
                    {(["product", "marketing"] as const).map((a) => (
                      <div key={a} onClick={() => toggleAudience(a)} style={{ padding: "5px 10px", borderRadius: 6, cursor: "pointer", fontSize: "12px", fontWeight: 500, textTransform: "capitalize", background: audience === a ? "var(--panel-2)" : "transparent", color: audience === a ? "var(--text)" : "var(--text-3)" }}>
                        {a}
                      </div>
                    ))}
                  </div>
                  <button onClick={() => setTheme(theme === "dark" ? "light" : "dark")} style={{ cursor: "pointer", background: "var(--bg)", border: "1px solid var(--border)", color: "var(--text-2)", borderRadius: 8, padding: "7px 11px", fontFamily: "'JetBrains Mono', monospace", fontSize: "10.5px" }}>
                    {theme === "dark" ? "☀ Light" : "● Dark"}
                  </button>
                  <button onClick={() => setLayout("console")} style={{ cursor: "pointer", background: "var(--bg)", border: "1px solid var(--border)", color: "var(--text-2)", borderRadius: 8, padding: "7px 11px", fontFamily: "'JetBrains Mono', monospace", fontSize: "10.5px" }}>
                    ◂ Console
                  </button>
                </div>
              </div>
              <div style={{ display: "flex", gap: 4, padding: "0 26px", overflowX: "auto" }}>
                {navItems.map((item) => (
                  <div key={item.id} onClick={() => setView(item.id)} style={{ padding: "9px 14px", cursor: "pointer", fontSize: "12.5px", fontWeight: 500, borderBottom: view === item.id ? "2px solid var(--accent)" : "2px solid transparent", color: view === item.id ? "var(--text)" : "var(--text-3)" }}>
                    {item.label}
                  </div>
                ))}
              </div>
            </header>
          )}

          {/* ===== CONTENT COLUMN ===== */}
          <div style={{ flex: 1, minWidth: 0, display: "flex", flexDirection: "column" }}>
            {/* Stats ribbon (console only) */}
            {layout === "console" && (
              <div style={{ display: "flex", alignItems: "center", gap: 26, padding: "16px 30px", borderBottom: "1px solid var(--border)", background: "var(--bg)", flexWrap: "wrap" }}>
                {stats.map((st) => (
                  <div key={st.label} style={{ display: "flex", flexDirection: "column", gap: 1 }}>
                    <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 22, fontWeight: 600, letterSpacing: "-0.02em", color: "var(--text)" }}>{st.value}</span>
                    <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9.5px", letterSpacing: "0.06em", color: "var(--text-3)" }}>{st.label}</span>
                  </div>
                ))}
              </div>
            )}

            <main style={{ flex: 1, padding: 30, maxWidth: 1400, width: "100%" }}>

              {/* ===== OVERVIEW ===== */}
              {view === "overview" && (
                <div>
                  <h1 style={{ fontSize: 25, fontWeight: 700, letterSpacing: "-0.025em", margin: "0 0 4px" }}>Weekly competitive snapshot</h1>
                  <p style={{ margin: "0 0 18px", color: "var(--text-2)" }}>
                    {competitors.length} competitors scraped · profiles, matrix & recommendations regenerated · verified {snapshot}.
                  </p>

                  {/* Lens toggle */}
                  <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 24, flexWrap: "wrap", padding: "13px 16px", background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12 }}>
                    <span style={{ color: "var(--text-2)", fontSize: "13px" }}>
                      {audience === "founder" ? "Showing Founder view — battlecards & quick decisions" : audience === "product" ? "Product lens — what to build, matrix patterns" : "Marketing lens — narrative copy & content gaps"}
                    </span>
                    <div style={{ display: "flex", gap: 8, marginLeft: "auto" }}>
                      {(["product", "marketing"] as const).map((a) => (
                        <div key={a} onClick={() => toggleAudience(a)} style={{ padding: "6px 12px", borderRadius: 7, cursor: "pointer", fontSize: "12px", fontWeight: 500, textTransform: "capitalize", background: audience === a ? "var(--accent)" : "var(--panel-2)", color: audience === a ? "var(--accent-fg)" : "var(--text-2)", border: "1px solid var(--border)" }}>
                          {a} view
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* FOUNDER MODULE */}
                  {audience === "founder" && sel && (
                    <div>
                      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
                        <h2 style={{ fontSize: 16, fontWeight: 600, margin: 0 }}>Battlecard</h2>
                        <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "11px", color: "var(--text-3)" }}>pick a competitor →</span>
                      </div>
                      <div style={{ display: "flex", gap: 7, flexWrap: "wrap", marginBottom: 16 }}>
                        {competitors.map((c, i) => (
                          <div key={c.name} onClick={() => setSelectedComp(i)} style={{ padding: "5px 11px", borderRadius: 7, cursor: "pointer", fontSize: "12px", fontWeight: 500, background: i === selectedComp ? "var(--accent)" : "var(--panel)", color: i === selectedComp ? "var(--accent-fg)" : "var(--text-2)", border: "1px solid var(--border)" }}>
                            {c.display_name || c.name}
                          </div>
                        ))}
                      </div>
                      <div style={{ display: "grid", gridTemplateColumns: "1.3fr 1fr", gap: 14 }}>
                        <div style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, padding: 20 }}>
                          <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 14 }}>
                            <div style={{ fontSize: 18, fontWeight: 700, letterSpacing: "-0.02em" }}>Neatlogs vs {sel.display_name || sel.name}</div>
                            <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "10px", color: "var(--text-3)", border: "1px solid var(--border)", borderRadius: 5, padding: "2px 7px" }}>verified {snapshot}</span>
                          </div>
                          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                            <div>
                              <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "10px", letterSpacing: "0.06em", color: "var(--accent)", marginBottom: 4 }}>CORE DIFFERENCE</div>
                              <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "12.5px", color: "var(--text-3)" }}>{sel.narrative?.core_difference || "[pending]"}</div>
                            </div>
                            <div>
                              <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "10px", letterSpacing: "0.06em", color: "var(--win)", marginBottom: 4 }}>HONEST CONCESSION — what they do better</div>
                              <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "12.5px", color: "var(--text-3)" }}>{sel.narrative?.honest_concession || "[pending]"}</div>
                            </div>
                            <div>
                              <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "10px", letterSpacing: "0.06em", color: "var(--partial)", marginBottom: 4 }}>WHEN THEY'RE THE BETTER CHOICE</div>
                              <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "12.5px", color: "var(--text-3)" }}>{sel.narrative?.when_they_win || "[pending]"}</div>
                            </div>
                          </div>
                          <button onClick={() => { setView("competitors"); }} style={{ marginTop: 18, cursor: "pointer", background: "var(--accent)", color: "var(--accent-fg)", border: "none", borderRadius: 8, padding: "9px 14px", fontWeight: 600, fontSize: "12.5px", fontFamily: "inherit" }}>Open full profile →</button>
                        </div>
                        <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                          <div style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, padding: 18 }}>
                            <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between", marginBottom: 12 }}>
                              <span style={{ fontWeight: 600 }}>Where we win</span>
                              <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 18, fontWeight: 600, color: "var(--win)" }}>{compStats[selectedComp]?.winUs || 0}<span style={{ color: "var(--text-3)", fontSize: 12 }}>/{featureKeys.length}</span></span>
                            </div>
                            <div style={{ display: "flex", flexDirection: "column", gap: 7 }}>
                              {featureKeys.filter(f => { const ft = sel.features?.[f]; return ft?.vs_neatlogs === "we_win" || ft?.vs_neatlogs === "they_lack"; }).slice(0, 4).map(f => (
                                <div key={f} style={{ display: "flex", alignItems: "center", gap: 8, fontSize: "12.5px" }}><span style={{ color: "var(--win)" }}>▲</span>{f.replace(/_/g, " ")}</div>
                              ))}
                            </div>
                          </div>
                          <div style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, padding: 18 }}>
                            <div style={{ display: "flex", alignItems: "baseline", justifyContent: "space-between", marginBottom: 12 }}>
                              <span style={{ fontWeight: 600 }}>Where they win</span>
                              <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 18, fontWeight: 600, color: "var(--loss)" }}>{compStats[selectedComp]?.winThem || 0}<span style={{ color: "var(--text-3)", fontSize: 12 }}>/{featureKeys.length}</span></span>
                            </div>
                            <div style={{ display: "flex", flexDirection: "column", gap: 7 }}>
                              {featureKeys.filter(f => { const ft = sel.features?.[f]; return ft?.vs_neatlogs === "they_win" || ft?.vs_neatlogs === "we_lack"; }).slice(0, 4).map(f => (
                                <div key={f} style={{ display: "flex", alignItems: "center", gap: 8, fontSize: "12.5px" }}><span style={{ color: "var(--loss)" }}>▼</span>{f.replace(/_/g, " ")}</div>
                              ))}
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* PRODUCT MODULE */}
                  {audience === "product" && (
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14 }}>
                      <div style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, padding: 18 }}>
                        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
                          <h2 style={{ fontSize: 15, fontWeight: 600, margin: 0 }}>Build next</h2>
                          <span onClick={() => setView("recs")} style={{ cursor: "pointer", fontFamily: "'JetBrains Mono', monospace", fontSize: "11px", color: "var(--accent)" }}>all recs →</span>
                        </div>
                        <div style={{ display: "flex", flexDirection: "column", gap: 9 }}>
                          {recommendations.filter(r => r.verdict === "BUILD").slice(0, 4).map((r, i) => (
                            <div key={i} style={{ display: "flex", alignItems: "center", gap: 10, padding: 10, border: "1px solid var(--border)", borderRadius: 9 }}>
                              <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9px", fontWeight: 600, letterSpacing: "0.05em", color: "var(--build)", background: "color-mix(in oklab, var(--build) 14%, transparent)", borderRadius: 5, padding: "3px 7px" }}>BUILD</span>
                              <span style={{ fontWeight: 600, fontSize: 13 }}>{r.category?.replace(/_/g, " ")}</span>
                              <span style={{ marginLeft: "auto", fontFamily: "'JetBrains Mono', monospace", fontSize: "11px", color: "var(--text-3)" }}>{r.competitors_count} · {r.effort}</span>
                            </div>
                          ))}
                        </div>
                      </div>
                      <div style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, padding: 18 }}>
                        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
                          <h2 style={{ fontSize: 15, fontWeight: 600, margin: 0 }}>Matrix patterns</h2>
                          <span onClick={() => setView("matrix")} style={{ cursor: "pointer", fontFamily: "'JetBrains Mono', monospace", fontSize: "11px", color: "var(--accent)" }}>open matrix →</span>
                        </div>
                        <div style={{ display: "flex", flexDirection: "column", gap: 9 }}>
                          {(summary?.moats || []).map((m, i) => (
                            <div key={i} style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "12.5px", color: "var(--text-2)", padding: "9px 11px", borderLeft: "2px solid var(--accent)", background: "var(--panel-2)", borderRadius: "0 7px 7px 0" }}>Our moat: {m.replace(/_/g, " ")}</div>
                          ))}
                          {(summary?.urgent_gaps || []).slice(0, 2).map((g, i) => (
                            <div key={i} style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "12.5px", color: "var(--text-2)", padding: "9px 11px", borderLeft: "2px solid var(--loss)", background: "var(--panel-2)", borderRadius: "0 7px 7px 0" }}>Gap: {g.replace(/_/g, " ")}</div>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}

                  {/* MARKETING MODULE */}
                  {audience === "marketing" && (
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14 }}>
                      <div style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, padding: 18 }}>
                        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
                          <h2 style={{ fontSize: 15, fontWeight: 600, margin: 0 }}>Top content gaps</h2>
                          <span onClick={() => setView("gaps")} style={{ cursor: "pointer", fontFamily: "'JetBrains Mono', monospace", fontSize: "11px", color: "var(--accent)" }}>planner →</span>
                        </div>
                        <div style={{ display: "flex", flexDirection: "column", gap: 9 }}>
                          {contentGaps.slice(0, 4).map((g, i) => (
                            <div key={i} style={{ display: "flex", alignItems: "center", gap: 10, padding: 10, border: "1px solid var(--border)", borderRadius: 9 }}>
                              <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "12px", color: "var(--text-3)" }}>{g.topic_title || g.topic || g.title || "—"}</span>
                              {g.type && <span style={{ marginLeft: "auto", fontFamily: "'JetBrains Mono', monospace", fontSize: "10.5px", color: "var(--text-3)" }}>{g.type}</span>}
                            </div>
                          ))}
                        </div>
                      </div>
                      <div style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, padding: 18 }}>
                        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
                          <h2 style={{ fontSize: 15, fontWeight: 600, margin: 0 }}>Narrative · {sel?.display_name || sel?.name || "—"}</h2>
                          <span onClick={() => setView("narrative")} style={{ cursor: "pointer", fontFamily: "'JetBrains Mono', monospace", fontSize: "11px", color: "var(--accent)" }}>all copy →</span>
                        </div>
                        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                          <div>
                            <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9.5px", letterSpacing: "0.06em", color: "var(--accent)" }}>CORE DIFFERENCE</div>
                            <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "12px", color: "var(--text-3)", marginTop: 3 }}>{sel?.narrative?.core_difference || "[pending]"}</div>
                          </div>
                          <div>
                            <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9.5px", letterSpacing: "0.06em", color: "var(--partial)" }}>IS THIS YOU?</div>
                            <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "12px", color: "var(--text-3)", marginTop: 3 }}>{sel?.narrative?.is_this_you || "[pending]"}</div>
                          </div>
                        </div>
                      </div>
                    </div>
                  )}

                  {/* Empty state */}
                  {competitors.length === 0 && (
                    <div style={{ background: "var(--panel)", border: "1px dashed var(--border)", borderRadius: 12, padding: "40px 20px", textAlign: "center" }}>
                      <p style={{ color: "var(--text-3)", fontFamily: "'JetBrains Mono', monospace", fontSize: "12px" }}>No competitor data yet. Run the intel system to populate.</p>
                    </div>
                  )}
                </div>
              )}

              {/* ===== FEATURE MATRIX ===== */}
              {view === "matrix" && (
                <div>
                  <h1 style={{ fontSize: 25, fontWeight: 700, letterSpacing: "-0.025em", margin: "0 0 4px" }}>Feature matrix</h1>
                  <p style={{ margin: "0 0 14px", color: "var(--text-2)" }}>{competitors.length} competitors × {featureKeys.length} categories. Click a cell to expand detail.</p>

                  {competitors.length > 0 && featureKeys.length > 0 ? (
                    <div style={{ border: "1px solid var(--border)", borderRadius: 12, overflow: "hidden", background: "var(--panel)" }}>
                      <div style={{ overflowX: "auto" }}>
                        <div style={{ minWidth: 700 }}>
                          {/* Header row */}
                          <div style={{ display: "flex", borderBottom: "1px solid var(--border)", background: "var(--panel-2)" }}>
                            <div style={{ width: 152, flexShrink: 0, padding: "10px 12px", fontFamily: "'JetBrains Mono', monospace", fontSize: "10px", color: "var(--text-3)", position: "sticky", left: 0, background: "var(--panel-2)", borderRight: "1px solid var(--border)" }}>{competitors.length} competitors ↓</div>
                            {featureKeys.map((f) => (
                              <div key={f} style={{ flex: 1, minWidth: 50, padding: "10px 4px", textAlign: "center" }}>
                                <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "10px", fontWeight: 500, color: "var(--text-2)" }}>{f.replace(/_/g, " ").split(" ").map(w => w[0]?.toUpperCase()).join("").slice(0, 5)}</div>
                              </div>
                            ))}
                          </div>
                          {/* Data rows */}
                          {competitors.map((c, ci) => (
                            <div key={c.name} style={{ display: "flex", borderBottom: "1px solid var(--border)" }}>
                              <div onClick={() => { setSelectedComp(ci); setView("competitors"); }} style={{ width: 152, flexShrink: 0, padding: "8px 12px", position: "sticky", left: 0, background: "var(--panel)", borderRight: "1px solid var(--border)", cursor: "pointer", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
                                <span style={{ fontSize: "12.5px", fontWeight: 500, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{c.display_name || c.name}</span>
                                <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9.5px" }}>
                                  <span style={{ color: "var(--win)" }}>{compStats[ci]?.winUs}</span>
                                  <span style={{ color: "var(--text-3)" }}>·</span>
                                  <span style={{ color: "var(--loss)" }}>{compStats[ci]?.winThem}</span>
                                </span>
                              </div>
                              {featureKeys.map((f) => {
                                const feat = c.features?.[f];
                                const has = feat?.has;
                                const vs = feat?.vs_neatlogs || "";
                                const winner = (vs === "they_win" || vs === "stronger" || vs === "we_lack") ? "them" : (vs === "we_win" || vs === "weaker" || vs === "they_lack") ? "us" : "tie";
                                const glyph = has === true ? "●" : has === "partial" ? "◐" : "·";
                                const bg = winner === "us" ? "color-mix(in oklab, var(--win) 15%, transparent)" : winner === "them" ? "color-mix(in oklab, var(--loss) 16%, transparent)" : "transparent";
                                const fg = winner === "them" ? "var(--loss)" : winner === "us" ? "var(--win)" : "var(--text-3)";
                                return (
                                  <div key={f} onClick={() => setCellSel({ compName: c.display_name || c.name, cat: f.replace(/_/g, " "), detail: feat?.detail || "[no detail]", winner })} style={{ flex: 1, minWidth: 50, height: 38, display: "flex", alignItems: "center", justifyContent: "center", cursor: "pointer", borderRight: "1px solid var(--border)", background: bg }}>
                                    <span style={{ fontSize: 14, color: fg }}>{glyph}</span>
                                  </div>
                                );
                              })}
                            </div>
                          ))}
                        </div>
                      </div>
                      {/* Detail bar */}
                      <div style={{ borderTop: "1px solid var(--border)", background: "var(--panel-2)", padding: "14px 18px", fontFamily: "'JetBrains Mono', monospace", fontSize: "11.5px", color: "var(--text-2)", minHeight: 40, display: "flex", alignItems: "center" }}>
                        {cellSel ? (
                          <span><b>{cellSel.compName}</b> · {cellSel.cat} · <span style={{ color: cellSel.winner === "us" ? "var(--win)" : cellSel.winner === "them" ? "var(--loss)" : "var(--text-3)" }}>{cellSel.winner === "us" ? "we win" : cellSel.winner === "them" ? "they win" : "even"}</span> · {cellSel.detail}</span>
                        ) : (
                          <span style={{ color: "var(--text-3)" }}>Click any cell to expand its one-line detail · click a competitor name to open the full profile.</span>
                        )}
                      </div>
                    </div>
                  ) : (
                    <div style={{ background: "var(--panel)", border: "1px dashed var(--border)", borderRadius: 12, padding: "40px 20px", textAlign: "center" }}>
                      <p style={{ color: "var(--text-3)", fontFamily: "'JetBrains Mono', monospace", fontSize: "12px" }}>No matrix data. Run the intel system first.</p>
                    </div>
                  )}
                </div>
              )}

              {/* ===== RECOMMENDATIONS ===== */}
              {view === "recs" && (
                <div>
                  <h1 style={{ fontSize: 25, fontWeight: 700, letterSpacing: "-0.025em", margin: "0 0 4px" }}>Product recommendations</h1>
                  <p style={{ margin: "0 0 20px", color: "var(--text-2)" }}>Verdicts backed by matrix evidence, user demand & strategic fit.</p>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(2, 1fr)", gap: 14 }}>
                    {recommendations.map((r, i) => {
                      const v = r.verdict?.toUpperCase() || "";
                      const col = v === "BUILD" ? "var(--build)" : v.includes("DOUBLE") ? "var(--double)" : v === "MONITOR" ? "var(--monitor)" : "var(--skip)";
                      return (
                        <div key={i} style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, padding: 18, borderLeft: `3px solid ${col}` }}>
                          <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 10 }}>
                            <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "10px", fontWeight: 600, letterSpacing: "0.05em", color: col, background: `color-mix(in oklab, ${col} 14%, transparent)`, borderRadius: 5, padding: "3px 9px" }}>{v}</span>
                            <span style={{ fontWeight: 700, fontSize: 15, letterSpacing: "-0.01em" }}>{r.category?.replace(/_/g, " ")}</span>
                            {r.effort && <span style={{ marginLeft: "auto", fontFamily: "'JetBrains Mono', monospace", fontSize: "10px", color: "var(--text-3)", border: "1px solid var(--border)", borderRadius: 5, padding: "2px 7px" }}>{r.effort} effort</span>}
                          </div>
                          {r.competitors_count && (
                            <div style={{ display: "flex", gap: 18, marginBottom: 10 }}>
                              <div>
                                <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: 18, fontWeight: 600 }}>{r.competitors_count}</div>
                                <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9px", color: "var(--text-3)", letterSpacing: "0.04em" }}>HAVE IT</div>
                              </div>
                            </div>
                          )}
                          <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "11.5px", color: "var(--text-3)", borderTop: "1px solid var(--border)", paddingTop: 10 }}>{r.reasoning}</div>
                        </div>
                      );
                    })}
                  </div>
                  {recommendations.length === 0 && (
                    <div style={{ background: "var(--panel)", border: "1px dashed var(--border)", borderRadius: 12, padding: "40px 20px", textAlign: "center" }}>
                      <p style={{ color: "var(--text-3)", fontFamily: "'JetBrains Mono', monospace", fontSize: "12px" }}>No recommendations yet.</p>
                    </div>
                  )}
                </div>
              )}

              {/* ===== CONTENT GAPS ===== */}
              {view === "gaps" && (
                <div>
                  <h1 style={{ fontSize: 25, fontWeight: 700, letterSpacing: "-0.025em", margin: "0 0 4px" }}>Content gaps</h1>
                  <p style={{ margin: "0 0 20px", color: "var(--text-2)" }}>Topics to write — with type, our angle & priority.</p>
                  {contentGaps.length > 0 ? (
                    <div style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, overflow: "hidden" }}>
                      <div style={{ display: "flex", padding: "10px 18px", borderBottom: "1px solid var(--border)", background: "var(--panel-2)", fontFamily: "'JetBrains Mono', monospace", fontSize: "10px", color: "var(--text-3)", letterSpacing: "0.04em" }}>
                        <span style={{ flex: 1.4 }}>TOPIC</span>
                        <span style={{ flex: 0.7 }}>TYPE</span>
                        <span style={{ flex: 1.4 }}>OUR ANGLE</span>
                      </div>
                      {contentGaps.map((g, i) => (
                        <div key={i} style={{ display: "flex", alignItems: "center", padding: "12px 18px", borderBottom: "1px solid var(--border)" }}>
                          <span style={{ flex: 1.4, fontFamily: "'JetBrains Mono', monospace", fontSize: "12.5px", color: "var(--text-2)" }}>{g.topic_title || g.topic || g.title || "—"}</span>
                          <span style={{ flex: 0.7, fontFamily: "'JetBrains Mono', monospace", fontSize: "11px", color: "var(--text-3)" }}>{g.type || g.post_type || "—"}</span>
                          <span style={{ flex: 1.4, fontFamily: "'JetBrains Mono', monospace", fontSize: "11.5px", color: "var(--text-3)" }}>{g.neatlogs_angle || g.angle || "—"}</span>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div style={{ background: "var(--panel)", border: "1px dashed var(--border)", borderRadius: 12, padding: "40px 20px", textAlign: "center" }}>
                      <p style={{ color: "var(--text-3)", fontFamily: "'JetBrains Mono', monospace", fontSize: "12px" }}>No content gaps identified yet.</p>
                    </div>
                  )}
                </div>
              )}

              {/* ===== NARRATIVE ===== */}
              {view === "narrative" && (
                <div>
                  <h1 style={{ fontSize: 25, fontWeight: 700, letterSpacing: "-0.025em", margin: "0 0 4px" }}>Narrative material</h1>
                  <p style={{ margin: "0 0 20px", color: "var(--text-2)" }}>Comparison-page copy per competitor — core difference, "is this you?", honest concession, when they win.</p>
                  <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                    {competitors.map((c, i) => (
                      <div key={c.name} style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, padding: 18 }}>
                        <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 14 }}>
                          <div style={{ fontWeight: 700, fontSize: 15 }}>Neatlogs vs {c.display_name || c.name}</div>
                          <span onClick={() => { setSelectedComp(i); setView("competitors"); }} style={{ cursor: "pointer", marginLeft: "auto", fontFamily: "'JetBrains Mono', monospace", fontSize: "10.5px", color: "var(--accent)" }}>open profile →</span>
                        </div>
                        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 14 }}>
                          <div>
                            <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9px", letterSpacing: "0.05em", color: "var(--accent)" }}>CORE DIFF</div>
                            <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "11px", color: "var(--text-3)", marginTop: 4 }}>{c.narrative?.core_difference || "[pending]"}</div>
                          </div>
                          <div>
                            <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9px", letterSpacing: "0.05em", color: "var(--partial)" }}>IS THIS YOU?</div>
                            <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "11px", color: "var(--text-3)", marginTop: 4 }}>{c.narrative?.is_this_you || "[pending]"}</div>
                          </div>
                          <div>
                            <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9px", letterSpacing: "0.05em", color: "var(--win)" }}>CONCESSION</div>
                            <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "11px", color: "var(--text-3)", marginTop: 4 }}>{c.narrative?.honest_concession || "[pending]"}</div>
                          </div>
                          <div>
                            <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9px", letterSpacing: "0.05em", color: "var(--text-2)" }}>WHEN THEY WIN</div>
                            <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "11px", color: "var(--text-3)", marginTop: 4 }}>{c.narrative?.when_they_win || "[pending]"}</div>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* ===== COMPETITORS (PROFILE) ===== */}
              {view === "competitors" && sel && (
                <div>
                  <h1 style={{ fontSize: 25, fontWeight: 700, letterSpacing: "-0.025em", margin: "0 0 16px" }}>Competitor profiles</h1>
                  <div style={{ display: "grid", gridTemplateColumns: "200px 1fr", gap: 18, alignItems: "start" }}>
                    {/* List */}
                    <div style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, padding: 8, position: "sticky", top: 90 }}>
                      {competitors.map((c, i) => (
                        <div key={c.name} onClick={() => setSelectedComp(i)} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "8px 10px", borderRadius: 7, cursor: "pointer", marginBottom: 2, background: i === selectedComp ? "var(--panel-2)" : "transparent", border: i === selectedComp ? "1px solid var(--border)" : "1px solid transparent" }}>
                          <span style={{ fontSize: "12.5px", fontWeight: 500 }}>{c.display_name || c.name}</span>
                          <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9px", color: "var(--text-3)" }}>{compStats[i]?.winUs}·{compStats[i]?.winThem}</span>
                        </div>
                      ))}
                    </div>
                    {/* Profile */}
                    <div>
                      <div style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, padding: 22, marginBottom: 14 }}>
                        <div style={{ display: "flex", alignItems: "flex-start", gap: 14 }}>
                          <div>
                            <div style={{ fontSize: 22, fontWeight: 700, letterSpacing: "-0.02em" }}>{sel.display_name || sel.name}</div>
                            <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "12px", color: "var(--text-3)", marginTop: 3 }}>{sel.one_liner || "[no positioning data]"}</div>
                          </div>
                          <div style={{ marginLeft: "auto", display: "flex", gap: 6, flexWrap: "wrap" }}>
                            {sel.metadata?.threat_level && (
                              <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9px", fontWeight: 600, letterSpacing: "0.04em", textTransform: "uppercase", padding: "3px 8px", borderRadius: 5, background: sel.metadata.threat_level === "high" ? "color-mix(in oklab, var(--loss) 14%, transparent)" : "color-mix(in oklab, var(--partial) 14%, transparent)", color: sel.metadata.threat_level === "high" ? "var(--loss)" : "var(--partial)" }}>{sel.metadata.threat_level}</span>
                            )}
                            {sel.positioning?.worldview && (
                              <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9px", fontWeight: 600, letterSpacing: "0.04em", padding: "3px 8px", borderRadius: 5, background: "color-mix(in oklab, var(--accent) 14%, transparent)", color: "var(--accent)" }}>{sel.positioning.worldview.replace(/_/g, " ")}</span>
                            )}
                          </div>
                        </div>
                        {/* Layer tabs */}
                        <div style={{ display: "flex", gap: 4, marginTop: 18, borderBottom: "1px solid var(--border)" }}>
                          {(["raw", "narrative", "comparison"] as const).map((l) => (
                            <div key={l} onClick={() => setLayer(l)} style={{ padding: "9px 14px", cursor: "pointer", fontSize: "12.5px", fontWeight: 500, borderBottom: layer === l ? "2px solid var(--accent)" : "2px solid transparent", color: layer === l ? "var(--text)" : "var(--text-3)", textTransform: "capitalize" }}>
                              Layer {l === "raw" ? "1" : l === "narrative" ? "2" : "3"} · {l === "raw" ? "Raw Data" : l === "narrative" ? "Narrative" : "Comparison"}
                            </div>
                          ))}
                        </div>
                      </div>

                      {/* Layer content */}
                      {layer === "raw" && (
                        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14 }}>
                          <div style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, padding: 18 }}>
                            <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "10px", letterSpacing: "0.06em", color: "var(--text-3)", marginBottom: 12 }}>FEATURES — what it actually does</div>
                            <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                              {featureKeys.map((f) => {
                                const feat = sel.features?.[f];
                                if (!feat || feat.has === false) return null;
                                return (
                                  <div key={f}>
                                    <div style={{ fontWeight: 600, fontSize: "12.5px", textTransform: "capitalize" }}>{f.replace(/_/g, " ")}</div>
                                    <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "11.5px", color: "var(--text-3)", marginTop: 2 }}>{feat.detail || "[no detail]"}</div>
                                  </div>
                                );
                              })}
                            </div>
                          </div>
                          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
                            <div style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, padding: 18 }}>
                              <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "10px", letterSpacing: "0.06em", color: "var(--text-3)", marginBottom: 12 }}>PRICING</div>
                              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                                {sel.pricing?.free_tier?.limits && <div style={{ display: "flex", justifyContent: "space-between", fontFamily: "'JetBrains Mono', monospace", fontSize: "12px" }}><span style={{ color: "var(--text-2)" }}>Free</span><span style={{ color: "var(--text-3)" }}>{sel.pricing.free_tier.limits}</span></div>}
                                {sel.pricing?.paid_tiers?.map((tier, i) => (
                                  <div key={i} style={{ display: "flex", justifyContent: "space-between", fontFamily: "'JetBrains Mono', monospace", fontSize: "12px" }}><span style={{ color: "var(--text-2)" }}>{tier.name}</span><span style={{ color: "var(--text-3)" }}>{tier.price}</span></div>
                                ))}
                              </div>
                            </div>
                            <div style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, padding: 18 }}>
                              <div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "10px", letterSpacing: "0.06em", color: "var(--text-3)", marginBottom: 12 }}>USER SENTIMENT</div>
                              <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                                {sel.sentiment?.praise?.slice(0, 3).map((p, i) => (
                                  <div key={i} style={{ display: "flex", gap: 8, fontFamily: "'JetBrains Mono', monospace", fontSize: "11.5px" }}><span style={{ color: "var(--win)" }}>▲</span><span style={{ color: "var(--text-3)" }}>{p}</span></div>
                                ))}
                                {sel.sentiment?.complaints?.slice(0, 3).map((p, i) => (
                                  <div key={i} style={{ display: "flex", gap: 8, fontFamily: "'JetBrains Mono', monospace", fontSize: "11.5px" }}><span style={{ color: "var(--loss)" }}>▼</span><span style={{ color: "var(--text-3)" }}>{p}</span></div>
                                ))}
                                {!sel.sentiment?.praise?.length && !sel.sentiment?.complaints?.length && <span style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "11px", color: "var(--text-3)" }}>[no sentiment data]</span>}
                              </div>
                            </div>
                          </div>
                        </div>
                      )}

                      {layer === "narrative" && (
                        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14 }}>
                          <div style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, padding: 18, display: "flex", flexDirection: "column", gap: 14 }}>
                            <div><div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9.5px", letterSpacing: "0.06em", color: "var(--accent)" }}>POSITIONING</div><div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "12px", color: "var(--text-3)", marginTop: 3 }}>{sel.positioning?.hero || "[pending]"}</div></div>
                            <div><div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9.5px", letterSpacing: "0.06em", color: "var(--accent)" }}>WORLDVIEW</div><div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "12px", color: "var(--text-3)", marginTop: 3 }}>{sel.positioning?.worldview?.replace(/_/g, " ") || "[pending]"}</div></div>
                            <div><div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9.5px", letterSpacing: "0.06em", color: "var(--partial)" }}>IS THIS YOU? — frustration scenario</div><div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "12px", color: "var(--text-3)", marginTop: 3 }}>{sel.narrative?.is_this_you || "[pending]"}</div></div>
                          </div>
                          <div style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, padding: 18, display: "flex", flexDirection: "column", gap: 14 }}>
                            <div><div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9.5px", letterSpacing: "0.06em", color: "var(--text-2)" }}>CORE DIFFERENCE vs Neatlogs</div><div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "12px", color: "var(--text-3)", marginTop: 3 }}>{sel.narrative?.core_difference || "[pending]"}</div></div>
                            <div><div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9.5px", letterSpacing: "0.06em", color: "var(--win)" }}>HONEST CONCESSION</div><div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "12px", color: "var(--text-3)", marginTop: 3 }}>{sel.narrative?.honest_concession || "[pending]"}</div></div>
                            <div><div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "9.5px", letterSpacing: "0.06em", color: "var(--partial)" }}>WHEN THEY WIN</div><div style={{ fontFamily: "'JetBrains Mono', monospace", fontSize: "12px", color: "var(--text-3)", marginTop: 3 }}>{sel.narrative?.when_they_win || "[pending]"}</div></div>
                          </div>
                        </div>
                      )}

                      {layer === "comparison" && (
                        <div style={{ background: "var(--panel)", border: "1px solid var(--border)", borderRadius: 12, overflow: "hidden" }}>
                          <div style={{ display: "flex", padding: "10px 16px", borderBottom: "1px solid var(--border)", background: "var(--panel-2)", fontFamily: "'JetBrains Mono', monospace", fontSize: "10px", color: "var(--text-3)", letterSpacing: "0.04em" }}>
                            <span style={{ flex: 1.4 }}>CATEGORY</span>
                            <span style={{ flex: 0.6, textAlign: "center" }}>NEATLOGS</span>
                            <span style={{ flex: 0.6, textAlign: "center" }}>{(sel.display_name || sel.name).toUpperCase()}</span>
                            <span style={{ flex: 1, textAlign: "right" }}>WINNER</span>
                          </div>
                          {featureKeys.map((f) => {
                            const feat = sel.features?.[f];
                            const vs = feat?.vs_neatlogs || "";
                            const winner = (vs === "they_win" || vs === "stronger" || vs === "we_lack") ? "them" : (vs === "we_win" || vs === "weaker" || vs === "they_lack") ? "us" : "tie";
                            const usGlyph = "●";
                            const themGlyph = feat?.has === true ? "●" : feat?.has === "partial" ? "◐" : "·";
                            return (
                              <div key={f} style={{ display: "flex", alignItems: "center", padding: "9px 16px", borderBottom: "1px solid var(--border)", fontSize: "12.5px" }}>
                                <span style={{ flex: 1.4, textTransform: "capitalize" }}>{f.replace(/_/g, " ")}</span>
                                <span style={{ flex: 0.6, textAlign: "center", fontSize: 14, color: "var(--win)" }}>{usGlyph}</span>
                                <span style={{ flex: 0.6, textAlign: "center", fontSize: 14, color: "var(--text-2)" }}>{themGlyph}</span>
                                <span style={{ flex: 1, textAlign: "right", fontFamily: "'JetBrains Mono', monospace", fontSize: "11px", color: winner === "us" ? "var(--win)" : winner === "them" ? "var(--loss)" : "var(--text-3)" }}>
                                  {winner === "us" ? "Neatlogs" : winner === "them" ? (sel.display_name || sel.name) : "even"}
                                </span>
                              </div>
                            );
                          })}
                          <div style={{ padding: "10px 16px", fontFamily: "'JetBrains Mono', monospace", fontSize: "10.5px", color: "var(--text-3)" }}>last verified {snapshot} · regenerated weekly</div>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* ===== WHAT CHANGED (placeholder) ===== */}
              {view === "diff" && (
                <div>
                  <h1 style={{ fontSize: 25, fontWeight: 700, letterSpacing: "-0.025em", margin: "0 0 4px" }}>What changed this week</h1>
                  <p style={{ margin: "0 0 20px", color: "var(--text-2)" }}>Diff against the previous weekly snapshot.</p>
                  <div style={{ background: "var(--panel)", border: "1px dashed var(--border)", borderRadius: 12, padding: "40px 20px", textAlign: "center" }}>
                    <p style={{ color: "var(--text-3)", fontFamily: "'JetBrains Mono', monospace", fontSize: "12px" }}>Weekly diff will populate after the second run. Need two snapshots to compare.</p>
                  </div>
                </div>
              )}

            </main>
          </div>
        </div>
      </div>
    </div>
  );
}
