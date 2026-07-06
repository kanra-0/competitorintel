import fs from "fs";
import path from "path";

const DATA_DIR = path.join(process.cwd(), "..", "output");
const DASHBOARD_DIR = path.join(DATA_DIR, "dashboard");

export interface FeatureEntry {
  has: boolean | string;
  vs_neatlogs: string;
  detail: string;
}

export interface CompetitorData {
  name: string;
  display_name: string;
  one_liner: string;
  positioning: {
    hero: string;
    enemy: string;
    buyer: string;
    worldview: string;
  };
  pricing: {
    free_tier: { price: string; limits: string };
    paid_tiers: { name: string; price: string; limits: string }[];
    enterprise: boolean;
  };
  features: Record<string, FeatureEntry>;
  sentiment: {
    praise: string[];
    complaints: string[];
    requests: string[];
  };
  narrative: {
    is_this_you: string;
    honest_concession: string;
    when_they_win: string;
    core_difference: string;
  };
  metadata: {
    last_updated: string;
    github_stars: number | null;
    funding: string;
    founded: string;
    threat_level: string;
  };
}

export interface DashboardSummary {
  last_updated: string;
  competitors_analyzed: number;
  competitors_list: string[];
  errors: string[];
  recommendations_summary: {
    total: number;
    build: number;
    skip: number;
    double_down: number;
    monitor: number;
  };
  content_gaps_count: number;
  moats: string[];
  urgent_gaps: string[];
}

export interface Recommendation {
  category: string;
  verdict: string;
  competitors_with_it?: string[];
  competitors_count?: string;
  user_demand?: string;
  strategic_fit?: string;
  effort?: string;
  reasoning: string;
}

export interface ContentGap {
  topic_title?: string;
  topic?: string;
  title?: string;
  type?: string;
  post_type?: string;
  neatlogs_angle?: string;
  angle?: string;
  priority?: string;
  competitors_covering?: string[];
}

function readJson<T>(filePath: string): T | null {
  try {
    return JSON.parse(fs.readFileSync(filePath, "utf-8"));
  } catch {
    return null;
  }
}

export function getSummary(): DashboardSummary | null {
  return readJson(path.join(DASHBOARD_DIR, "summary.json"));
}

export function getCompetitors(): CompetitorData[] {
  try {
    const files = fs.readdirSync(DASHBOARD_DIR).filter((f) => f.endsWith(".json") && f !== "summary.json");
    return files.map((f) => readJson<CompetitorData>(path.join(DASHBOARD_DIR, f))!).filter((d) => d && !("parse_error" in d));
  } catch {
    return [];
  }
}

export function getRecommendations(): Recommendation[] {
  return readJson(path.join(DATA_DIR, "recommendations.json")) || [];
}

export function getContentGaps(): ContentGap[] {
  return readJson(path.join(DATA_DIR, "content_gaps.json")) || [];
}

export function getNarrativeMaterial(): Record<string, any> | null {
  return readJson(path.join(DATA_DIR, "narrative_material.json"));
}

export function getAllData() {
  return {
    summary: getSummary(),
    competitors: getCompetitors(),
    recommendations: getRecommendations(),
    contentGaps: getContentGaps(),
    narrative: getNarrativeMaterial(),
  };
}
