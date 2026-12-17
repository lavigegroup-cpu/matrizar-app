import { createClient } from "@/lib/supabase/server";
import type {
  Formato,
  Matriz,
  PerfilUsuaria,
  Recomendacao,
  TipoArte,
} from "@/lib/types";

const EMOJIS = ["🌸", "🌼", "🧵", "🤍", "🌷", "🪡", "🌿", "⭐"];

function emojiPara(id: string): string {
  let h = 0;
  for (let i = 0; i < id.length; i++) h = (h * 31 + id.charCodeAt(i)) >>> 0;
  return EMOJIS[h % EMOJIS.length];
}

type ProjectRow = {
  id: string;
  name: string;
  created_at: string;
  width_mm: number;
  height_mm: number;
  format: string;
  status: string;
  is_favorite: boolean;
  fabric_id: string | null;
  style: string;
  art_type: string | null;
  stitch_count: number;
  colors: unknown;
  estimated_time_seconds: number;
  version_number: number;
  parent_project_id: string | null;
  hoop_label: string | null;
};

function paraMatriz(p: ProjectRow): Matriz {
  const cores = Array.isArray(p.colors) ? p.colors.length : 0;
  return {
    id: p.id,
    nome: p.name,
    criadaEm: p.created_at,
    largura: Number(p.width_mm) / 10,
    altura: Number(p.height_mm) / 10,
    formato: p.format as Formato,
    status: p.status as Matriz["status"],
    favorita: p.is_favorite,
    tecidoId: p.fabric_id,
    estilo: p.style,
    tipoArte: (p.art_type as TipoArte | null) ?? null,
    totalPontos: p.stitch_count,
    qtdCores: cores,
    tempoEstimadoSegundos: p.estimated_time_seconds,
    versao: p.version_number,
    origemId: p.parent_project_id,
    bastidorRotulo: p.hoop_label,
    emojiCapa: emojiPara(p.id),
  };
}

const PROJ_COLS =
  "id,name,created_at,width_mm,height_mm,format,status,is_favorite,fabric_id,style,art_type,stitch_count,colors,estimated_time_seconds,version_number,parent_project_id,hoop_label";

export async function getPerfil(): Promise<PerfilUsuaria | null> {
  const supabase = createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) return null;

  const { data: profile } = await supabase
    .from("profiles")
    .select("id,name,email,onboarding_done,preferred_format,default_machine_id")
    .eq("id", user.id)
    .single();

  let maquinaPadrao: PerfilUsuaria["maquinaPadrao"] = null;
  const { data: machine } = await supabase
    .from("user_machines")
    .select("id,brand_text,model_text,model_id,format,hoops")
    .eq("user_id", user.id)
    .order("is_default", { ascending: false })
    .limit(1)
    .maybeSingle();

  if (machine) {
    maquinaPadrao = {
      id: machine.id,
      marca: machine.brand_text ?? "",
      modelo: machine.model_text ?? "",
      modeloId: machine.model_id,
      formato: machine.format as Formato,
      bastidores: Array.isArray(machine.hoops)
        ? (machine.hoops as { largura: number; altura: number; rotulo: string }[])
        : [],
    };
  }

  return {
    id: user.id,
    nome: profile?.name ?? user.email?.split("@")[0] ?? "",
    email: profile?.email ?? user.email ?? "",
    onboardingConcluido: profile?.onboarding_done ?? false,
    formatoPreferido: (profile?.preferred_format as Formato) ?? "PES",
    maquinaPadrao,
  };
}

export async function listarMatrizes(): Promise<Matriz[]> {
  const supabase = createClient();
  const { data } = await supabase
    .from("projects")
    .select(PROJ_COLS)
    .order("created_at", { ascending: false });
  return (data ?? []).map((p) => paraMatriz(p as ProjectRow));
}

export async function getMatriz(id: string): Promise<Matriz | null> {
  const supabase = createClient();
  const { data } = await supabase
    .from("projects")
    .select(PROJ_COLS)
    .eq("id", id)
    .maybeSingle();
  return data ? paraMatriz(data as ProjectRow) : null;
}

export interface ArtePreview {
  processingStatus: string;
  complexity: string | null;
  selectedColors: number;
  backgroundRemoved: boolean;
  simplification: string | null;
  originalUrl: string | null;
  processedUrl: string | null;
}

export async function getArtePreview(projectId: string): Promise<ArtePreview | null> {
  const supabase = createClient();
  const { data } = await supabase
    .from("projects")
    .select(
      "processing_status, complexity, selected_palette, background_removed, simplification_level, original_image_path, processed_image_path",
    )
    .eq("id", projectId)
    .maybeSingle();
  if (!data) return null;

  async function url(bucket: string, path: string | null): Promise<string | null> {
    if (!path) return null;
    const { data: s } = await supabase.storage
      .from(bucket)
      .createSignedUrl(path, 3600);
    return s?.signedUrl ?? null;
  }

  const paleta = Array.isArray(data.selected_palette) ? data.selected_palette : [];
  const [originalUrl, processedUrl] = await Promise.all([
    url("artes", data.original_image_path),
    url("previews", data.processed_image_path),
  ]);

  return {
    processingStatus: data.processing_status,
    complexity: data.complexity,
    selectedColors: paleta.length,
    backgroundRemoved: data.background_removed,
    simplification: data.simplification_level,
    originalUrl,
    processedUrl,
  };
}

export interface PatternObjetoDebug {
  id: number;
  classification: string | null;
  strategy: string | null;
  status: string;
  area_mm2?: number;
  angle_deg?: number | null;
  row_count?: number;
  jump_count?: number;
  pair_count?: number;
  split_count?: number;
  width_min_mm?: number | null;
  width_avg_mm?: number | null;
  width_max_mm?: number | null;
  spacing_mm?: number | null;
  length_mm: number;
  stitch_count: number;
  min_mm: number | null;
  avg_mm: number | null;
  max_mm: number | null;
  sequence_index?: number | null;
  sequence_direction?: string;
  entry_point_mm?: number[] | null;
  exit_point_mm?: number[] | null;
  fabric_preset?: string | null;
  pull_compensation_mm?: number | null;
  underlay_strategy?: string[];
  underlay_stitch_count?: number;
  top_stitch_count?: number;
  total_stitch_count?: number;
  warnings: string[];
}

export interface PatternResumo {
  status: string;
  engineVersion: string | null;
  objectCount: number;
  lineCandidates: number;
  narrowRegions: number;
  filledRegions: number;
  tooSmall: number;
  runningObjectCount: number;
  runningStitchCount: number;
  runningPathLengthMm: number;
  avgStitchLengthMm: number;
  fillObjectCount: number;
  fillStitchCount: number;
  fillRowCount: number;
  fillJumpCount: number;
  fillAreaMm2: number;
  fillAnglesUsed: number[];
  internalTravelMm: number;
  satinObjectCount: number;
  satinStitchCount: number;
  satinPairCount: number;
  satinSplitCount: number;
  avgSatinWidthMm: number;
  maxSatinWidthMm: number;
  pendingObjectCount: number;
  sharpCornerCount: number;
  adaptivePointsAdded: number;
  closedPathCount: number;
  warningCount: number;
  validationOk: boolean;
  readyForExport: boolean;
  readyForMachineExport: boolean;
  fabricType: string | null;
  fabricPresetVersion: number | null;
  fabricPresetPhysicalStatus: string | null;
  underlayStitchCount: number;
  underlayPathLengthMm: number;
  topStitchCount: number;
  totalStitchCount: number;
  compensatedObjectCount: number;
  sequenceOk: boolean;
  objectOrder: number[];
  sequenceJumpCount: number;
  sequenceTrimCount: number;
  sequenceColorChangeCount: number;
  sequenceTravelDistanceMm: number;
  sequenceNaiveCost: number;
  sequenceOptimizedCost: number;
  sequenceOptimizationGainPct: number;
  estimatedMachineTimeSeconds: number;
  simulationOk: boolean;
  simulationStitchCount: number;
  simulationJumpCount: number;
  simulationTrimCount: number;
  simulationTotalSeconds: number;
  simulationDensityHotspots: number;
  simulationMaxPenetrations: number;
  simulationMicrostitchTop: number;
  simulationLongStitchTop: number;
  simulationLongestJumpMm: number;
  simulationWarnings: string[];
  hoopFits: boolean | null;
  techPreviewUrl: string | null;
  techPreviewGlobalUrl: string | null;
  finalPreviewUrl: string | null;
  finalPreviewDebugUrl: string | null;
  simulationTimelineUrl: string | null;
  paletteHex: string[];
  objetos: PatternObjetoDebug[];
}

export async function getPatternResumo(
  projectId: string,
): Promise<PatternResumo | null> {
  const supabase = createClient();
  const { data } = await supabase
    .from("projects")
    .select(
      "pattern_status, embroidery_engine_version, pattern_metadata, user_id, colors",
    )
    .eq("id", projectId)
    .maybeSingle();
  if (!data) return null;

  const m = (data.pattern_metadata ?? {}) as Record<string, unknown>;
  const num = (k: string) => Number(m[k] ?? 0);

  let techPreviewUrl: string | null = null;
  let techPreviewGlobalUrl: string | null = null;
  let finalPreviewUrl: string | null = null;
  let finalPreviewDebugUrl: string | null = null;
  let simulationTimelineUrl: string | null = null;
  if (data.pattern_status === "pronto" && data.user_id) {
    const base = `${data.user_id}/${projectId}`;
    const [s, sg, fp, fpd, tl] = await Promise.all([
      supabase.storage.from("patterns").createSignedUrl(`${base}/tech-preview.png`, 3600),
      supabase.storage
        .from("patterns")
        .createSignedUrl(`${base}/tech-preview-global.png`, 3600),
      supabase.storage
        .from("patterns")
        .createSignedUrl(`${base}/final-preview-v1.png`, 3600),
      supabase.storage
        .from("patterns")
        .createSignedUrl(`${base}/final-preview-debug-v1.png`, 3600),
      supabase.storage
        .from("patterns")
        .createSignedUrl(`${base}/simulation-timeline-v1.json`, 3600),
    ]);
    techPreviewUrl = s.data?.signedUrl ?? null;
    techPreviewGlobalUrl = sg.data?.signedUrl ?? null;
    finalPreviewUrl = fp.data?.signedUrl ?? null;
    finalPreviewDebugUrl = fpd.data?.signedUrl ?? null;
    simulationTimelineUrl = tl.data?.signedUrl ?? null;
  }
  const simMetrics = (m.simulation_metrics ?? {}) as Record<string, unknown>;
  const simAnalysis = (simMetrics.analysis ?? {}) as Record<string, unknown>;
  const simDensity = (simAnalysis.density ?? {}) as Record<string, unknown>;
  const simMicro = (simAnalysis.microstitch ?? {}) as Record<string, unknown>;
  const simLong = (simAnalysis.long_stitch ?? {}) as Record<string, unknown>;
  const simJumps = (simAnalysis.jumps ?? {}) as Record<string, unknown>;

  const hoop = m.hoop as { fits?: boolean } | null | undefined;
  const objetos = Array.isArray(m.objects_debug)
    ? (m.objects_debug as PatternObjetoDebug[])
    : [];

  return {
    status: data.pattern_status,
    engineVersion: data.embroidery_engine_version,
    objectCount: num("object_count"),
    lineCandidates: num("line_candidate_count"),
    narrowRegions: num("narrow_region_count"),
    filledRegions: num("filled_region_count"),
    tooSmall: num("too_small_count"),
    runningObjectCount: num("running_object_count"),
    runningStitchCount: num("running_stitch_count"),
    runningPathLengthMm: num("running_path_length_mm"),
    avgStitchLengthMm: num("avg_stitch_length_mm"),
    fillObjectCount: num("fill_object_count"),
    fillStitchCount: num("fill_stitch_count"),
    fillRowCount: num("fill_row_count"),
    fillJumpCount: num("fill_jump_count"),
    fillAreaMm2: num("fill_area_mm2"),
    fillAnglesUsed: Array.isArray(m.fill_angles_used)
      ? (m.fill_angles_used as number[])
      : [],
    internalTravelMm: num("internal_travel_mm"),
    satinObjectCount: num("satin_object_count"),
    satinStitchCount: num("satin_stitch_count"),
    satinPairCount: num("satin_pair_count"),
    satinSplitCount: num("satin_split_count"),
    avgSatinWidthMm: num("avg_satin_width_mm"),
    maxSatinWidthMm: num("max_satin_width_mm"),
    pendingObjectCount: num("pending_object_count"),
    sharpCornerCount: num("sharp_corner_count"),
    adaptivePointsAdded: num("adaptive_points_added"),
    closedPathCount: num("closed_path_count"),
    warningCount: num("warning_count"),
    validationOk: Boolean(m.validation_ok),
    readyForExport: Boolean(m.ready_for_export),
    readyForMachineExport: Boolean(m.ready_for_machine_export),
    fabricType: (m.fabric_type as string) ?? (m.fabric as string) ?? null,
    fabricPresetVersion:
      m.fabric_preset_version != null ? Number(m.fabric_preset_version) : null,
    fabricPresetPhysicalStatus:
      (m.fabric_preset_physical_status as string) ?? null,
    underlayStitchCount: num("underlay_stitch_count"),
    underlayPathLengthMm: num("underlay_path_length_mm"),
    topStitchCount: num("top_stitch_count"),
    totalStitchCount: num("total_stitch_count"),
    compensatedObjectCount: num("compensated_object_count"),
    sequenceOk: Boolean(m.sequence_ok),
    objectOrder: Array.isArray(m.object_order) ? (m.object_order as number[]) : [],
    sequenceJumpCount: num("sequence_jump_count"),
    sequenceTrimCount: num("sequence_trim_count"),
    sequenceColorChangeCount: num("sequence_color_change_count"),
    sequenceTravelDistanceMm: num("sequence_travel_distance_mm"),
    sequenceNaiveCost: num("sequence_naive_cost"),
    sequenceOptimizedCost: num("sequence_optimized_cost"),
    sequenceOptimizationGainPct: num("sequence_optimization_gain_pct"),
    estimatedMachineTimeSeconds: num("estimated_machine_time_seconds"),
    simulationOk: Boolean(m.simulation_ok),
    simulationStitchCount: Number(simMetrics.stitch_count ?? 0),
    simulationJumpCount: Number(simMetrics.jump_count ?? 0),
    simulationTrimCount: Number(simMetrics.trim_count ?? 0),
    simulationTotalSeconds: Number(simMetrics.total_seconds ?? 0),
    simulationDensityHotspots: Number(simDensity.hotspot_count ?? 0),
    simulationMaxPenetrations: Number(simDensity.max_penetrations_per_cell ?? 0),
    simulationMicrostitchTop: Number(simMicro.top ?? 0),
    simulationLongStitchTop: Number(simLong.top ?? 0),
    simulationLongestJumpMm: Number(simJumps.longest_mm ?? 0),
    simulationWarnings: Array.isArray(m.simulation_warnings)
      ? (m.simulation_warnings as string[])
      : [],
    hoopFits: hoop && typeof hoop.fits === "boolean" ? hoop.fits : null,
    techPreviewUrl,
    techPreviewGlobalUrl,
    finalPreviewUrl,
    finalPreviewDebugUrl,
    simulationTimelineUrl,
    paletteHex: Array.isArray(data.colors)
      ? (data.colors as unknown[]).map((c) => String(c))
      : [],
    objetos,
  };
}

export async function getRecomendacoes(
  fabricId: string | null,
  estilo: string,
): Promise<Recomendacao[]> {
  const supabase = createClient();
  const { data } = await supabase
    .from("knowledge_recommendations")
    .select("id,match,title,body,severity,active")
    .eq("active", true);

  return (data ?? [])
    .filter((r) => {
      const m = (r.match ?? {}) as { fabric_id?: string; style?: string };
      if (m.fabric_id && m.fabric_id !== fabricId) return false;
      if (m.style && m.style !== estilo) return false;
      return true;
    })
    .map((r) => ({
      id: r.id,
      titulo: r.title,
      corpo: r.body,
      severidade: r.severity === "atencao" ? "atencao" : "info",
    }));
}
