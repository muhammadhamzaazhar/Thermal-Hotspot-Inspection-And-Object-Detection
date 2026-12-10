export type Box = { x: number; y: number; w: number; h: number };

export type Size = { width: number; height: number };

export type Severity = "possible" | "probable" | "major";

export type StageSpec = { id: string; label: string };

export type ParamSpec = {
  name: string;
  type: "int" | "float";
  default: number;
  unit: string;
};

export type DetectorSpec = { name: string; summary: string; params: ParamSpec[] };

export type SeverityBand = { id: Severity; label: string; min_delta: number };

export type EquipmentModel = {
  model: string;
  base_model: string;
  classes: string[];
  confidence: number;
  image_size: number;
  test_metrics: Record<string, number> | null;
};

export type UploadRules = { max_mb: number; extensions: string[] };

export type BackendConfig = {
  stages: StageSpec[];
  detectors: DetectorSpec[];
  default_detector: string;
  equipment: EquipmentModel;
  upload: UploadRules;
  severity: SeverityBand[];
  match_min_overlap: number;
};

export type Hotspot = {
  id: number;
  peak: number;
  delta: number;
  pixels: number;
  severity: Severity;
  grid_box: Box;
  photo_box: Box | null;
  equipment_id: number | null;
};

export type Equipment = {
  id: number;
  label: string;
  confidence: number;
  box: Box;
  max_temp: number | null;
  hotspot_ids: number[];
};

export type MetadataGroup = {
  title: string;
  items: { label: string; value: string }[];
};

export type ThermalData = {
  image: string;
  image_size: Size;
  grid: Size;
  celsius: number[][];
  range: { low: number; high: number };
  reference: number;
  stats: { min: number; max: number; mean: number };
  palette: string[];
};

export type SceneData = {
  image: string;
  width: number;
  height: number;
  fov: Box;
};

export type InspectionResult = {
  id: string;
  file: string;
  processed_at: string;
  timings: Record<string, number>;
  detector: { name: string; params: Record<string, number> };
  thermal: ThermalData;
  scene: SceneData | null;
  hotspots: Hotspot[];
  equipment: Equipment[];
  metadata: MetadataGroup[];
};

export type StageStatus = "pending" | "running" | "done" | "skipped" | "failed";

export type StageState = { status: StageStatus; ms?: number; reason?: string };

export type PipelineEvent =
  | {
      type: "stage";
      stage: string;
      status: Exclude<StageStatus, "pending">;
      ms?: number;
      reason?: string;
    }
  | { type: "result"; data: InspectionResult }
  | { type: "error"; stage?: string; message: string };

export type BackendStatus = "connecting" | "online" | "offline";

export type InspectionStatus = "running" | "done" | "failed";

export type SessionItem = {
  id: string;
  file: File;
  previewUrl: string;
  startedAt: number;
  detector: string;
  params: Record<string, number>;
  status: InspectionStatus;
  stages: Record<string, StageState>;
  result: InspectionResult | null;
  error: string | null;
};

export type Focus = { kind: "hotspot" | "equipment"; id: number } | null;
