import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties } from "react";
import { createPortal } from "react-dom";
import { useLocation } from "react-router-dom";
import {
  Cell,
  Label,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import {
  forceCenter,
  forceCollide,
  forceLink,
  forceManyBody,
  forceSimulation,
  type Simulation,
  type SimulationLinkDatum,
  type SimulationNodeDatum,
} from "d3-force";
import { Page, Card, Loading, StatusMessage, Button } from "../components/ui";
import { API, apiFetch } from "../api-base";
import { useI18n } from "../i18n";
import { formatDurationSeconds } from "../lib/format-duration";
import styles from "./Analysis.module.css";

function formatLocaleInteger(value: number, locale: string): string {
  try {
    return new Intl.NumberFormat(locale, { maximumFractionDigits: 0 }).format(value);
  } catch {
    return String(Math.round(value));
  }
}

/** Rótulo nas fatias (valor + %), mesmo padrão da Home. */
function renderSourceDonutSliceLabel(locale: string) {
  return (props: Record<string, unknown>) => {
    const cx = Number(props.cx);
    const cy = Number(props.cy);
    const midAngle = Number(props.midAngle);
    const outerRadius = Number(props.outerRadius);
    const value = Number(props.value);
    const percent = typeof props.percent === "number" ? props.percent : NaN;
    if (!Number.isFinite(value) || !Number.isFinite(cx) || !Number.isFinite(cy) || !Number.isFinite(midAngle)) return null;
    const pctStr = Number.isFinite(percent) ? ` (${(percent * 100).toFixed(0)}%)` : "";
    const RAD = Math.PI / 180;
    const r = (Number.isFinite(outerRadius) ? outerRadius : 0) + 14;
    const x = cx + r * Math.cos(-RAD * midAngle);
    const y = cy + r * Math.sin(-RAD * midAngle);
    const cos = Math.cos(-RAD * midAngle);
    const anchor = cos >= 0 ? "start" : "end";
    return (
      <text
        x={x}
        y={y}
        textAnchor={anchor}
        dominantBaseline="central"
        fill="var(--fg-primary)"
        fontSize={11}
        fontWeight={650}
      >
        {`${formatLocaleInteger(value, locale)}${pctStr}`}
      </text>
    );
  };
}

const SOURCE_DONUT_COLORS = [
  "var(--accent)",
  "color-mix(in srgb, var(--accent) 65%, var(--fg-muted))",
  "var(--fg-muted)",
  "color-mix(in srgb, var(--accent) 35%, #64748b)",
  "#64748b",
  "color-mix(in srgb, var(--accent) 50%, #0f172a)",
];

interface AnalysisRun {
  runId?: string;
  startedAt: string;
  fileLabel: string;
  resultPath: string;
  runDurationSeconds?: number | null;
  datasets: Array<{
    name: string;
    resultPath?: string;
    durationSeconds?: number | null;
    extractionSeconds?: number | null;
    aiSeconds?: number | null;
    docSeconds?: number | null;
  }>;
}

interface MeasureNode {
  name: string;
  table: string;
  expression: string;
  description: string;
  format: string;
  dependencies: string[];
  used_by: string[];
  classification: "base" | "derived" | "top_level" | "standalone" | string;
  dependency_depth: number;
}

interface MeasureGraph {
  file: string;
  total_measures: number;
  summary: Record<string, number>;
  measures: MeasureNode[];
}

interface DatasetSummary {
  totals: {
    tables: number;
    columns: number;
    measures: number;
    relationships: number;
    sources: number;
    inactiveRelationships: number;
    bidirectionalRelationships: number;
  };
  largestColumnTable: { name: string; columns: number };
  largestRelationshipTable: { name: string; relationships: number };
  dataTypes: Record<string, number>;
  sourcesByType: Record<string, number>;
  sources: Array<{ tableName: string; source: string; origin: string }>;
  tables: Array<{ name: string; origin: string; originDetails?: string; columns: number; relationships: number; measuresUsingTable: number }>;
}

interface GraphNode extends SimulationNodeDatum {
  id: string;
  measure: MeasureNode;
  radius: number;
}

interface GraphLink extends SimulationLinkDatum<GraphNode> {
  source: string | GraphNode;
  target: string | GraphNode;
}

interface ViewTransform {
  x: number;
  y: number;
  scale: number;
}

type ClassificationKey = "base" | "derived" | "top_level" | "standalone";

const classificationKeys: ClassificationKey[] = ["base", "derived", "top_level", "standalone"];

const classificationColor: Record<string, string> = {
  base: "#16a34a",
  derived: "#2563eb",
  top_level: "#ef4444",
  standalone: "#94a3b8",
};

const LARGE_GRAPH_NODE_THRESHOLD = 240;
const LABEL_RENDER_THRESHOLD = 160;

function formatRunDate(value: string, language: string) {
  if (!value) return "";
  try {
    return new Intl.DateTimeFormat(language, { dateStyle: "short", timeStyle: "short" }).format(new Date(value));
  } catch {
    return value;
  }
}

function truncate(text: string, max = 24) {
  return text.length > max ? `${text.slice(0, max - 1)}...` : text;
}

function resolveLinkNode(value: string | GraphNode | number | undefined): GraphNode | null {
  return typeof value === "object" && value !== null ? value : null;
}

function nodeConnectionCount(measure: MeasureNode) {
  return (measure.dependencies?.length || 0) + (measure.used_by?.length || 0);
}

function powerQueryStepSeparatorIndex(text: string) {
  let depth = 0;
  let quote = "";
  for (let index = 0; index < text.length; index += 1) {
    const char = text[index];
    if (quote) {
      if (char === quote) {
        if (quote === '"' && text[index + 1] === '"') {
          index += 1;
        } else {
          quote = "";
        }
      }
      continue;
    }

    if (char === '"' || char === "'") {
      quote = char;
      continue;
    }
    if ("([{".includes(char)) {
      depth += 1;
      continue;
    }
    if (")]}".includes(char)) {
      depth = Math.max(0, depth - 1);
      continue;
    }
    if (char !== "," || depth !== 0) continue;

    const rest = text.slice(index + 1).trimStart();
    if (rest.startsWith('#"') || /^[A-Za-z_][\w\s]*=/.test(rest)) return index;
  }
  return -1;
}

function firstPowerQueryStep(value = "") {
  const text = String(value || "").trim();
  if (!text) return "";
  const lines = text.replace(/\r/g, "\n").split("\n").map((line) => line.trim()).filter(Boolean);
  if (lines.length > 1) {
    const first = lines[0].toLowerCase() === "let" && lines[1] ? lines[1] : lines[0];
    return compactSourceStep(first.replace(/,$/, "").trim());
  }
  const separator = powerQueryStepSeparatorIndex(lines[0] || text);
  const step = separator > 0 ? (lines[0] || text).slice(0, separator).trim() : (lines[0] || text);
  return compactSourceStep(step);
}

function compactSourceStep(value = "") {
  const text = value.replace(/^\s*let\s+/i, "").trim();
  const tableFromRowsIndex = text.toLowerCase().indexOf("table.fromrows");
  if (tableFromRowsIndex >= 0) {
    return `${text.slice(0, tableFromRowsIndex)}Table.FromRows(...)`.trim();
  }

  const functions: Array<[string, number]> = [
    ["Sql.Database", 2],
    ["PostgreSQL.Database", 2],
    ["MySQL.Database", 2],
    ["Oracle.Database", 2],
    ["Excel.Workbook", 1],
    ["Json.Document", 1],
    ["Web.Contents", 1],
    ["OData.Feed", 1],
  ];

  for (const [name, limit] of functions) {
    const index = text.toLowerCase().indexOf(name.toLowerCase());
    if (index < 0) continue;
    const openIndex = text.indexOf("(", index);
    if (openIndex < 0) continue;
    const closeIndex = matchingParenIndex(text, openIndex);
    if (closeIndex < 0) continue;
    const args = splitTopLevelArgs(text.slice(openIndex + 1, closeIndex));
    return `${text.slice(0, index)}${name}(${args.slice(0, limit).join(", ")})`.trim();
  }

  return text;
}

function matchingParenIndex(text: string, openIndex: number) {
  let depth = 0;
  let quote = "";
  for (let index = openIndex; index < text.length; index += 1) {
    const char = text[index];
    if (quote) {
      if (char === quote) {
        if (quote === '"' && text[index + 1] === '"') index += 1;
        else quote = "";
      }
      continue;
    }
    if (char === '"' || char === "'") {
      quote = char;
      continue;
    }
    if (char === "(") depth += 1;
    if (char === ")") {
      depth -= 1;
      if (depth === 0) return index;
    }
  }
  return -1;
}

function splitTopLevelArgs(text: string) {
  const args: string[] = [];
  let start = 0;
  let depth = 0;
  let quote = "";
  for (let index = 0; index < text.length; index += 1) {
    const char = text[index];
    if (quote) {
      if (char === quote) {
        if (quote === '"' && text[index + 1] === '"') index += 1;
        else quote = "";
      }
      continue;
    }
    if (char === '"' || char === "'") {
      quote = char;
      continue;
    }
    if ("([{".includes(char)) depth += 1;
    else if (")]}".includes(char)) depth = Math.max(0, depth - 1);
    else if (char === "," && depth === 0) {
      args.push(text.slice(start, index).trim());
      start = index + 1;
    }
  }
  const tail = text.slice(start).trim();
  if (tail) args.push(tail);
  return args;
}

function classifyOrigin(value = "") {
  const text = value.toLowerCase();
  const trimmed = value.trimStart();
  const startsAsM = /^\s*let\s+/i.test(trimmed);

  if (startsAsM) {
    if (text.includes("sql.database") || text.includes("sqlserver") || text.includes("postgresql.database") || text.includes("mysql.database") || text.includes("oracle.database")) return "SQL";
    if (text.includes("excel.workbook") || text.includes(".xlsx") || text.includes(".xls")) return "Excel";
    if (
      text.includes("table.fromrows")
      || text.includes("binary.decompress")
      || text.includes("serialized.text")
      || /\blet\s+(?:source|fonte)\s*=\s*(#?"[^"]+"|'[^']+'|[a-z_][\w]*)\s*(?:,|\bin\b)/.test(text)
    ) return "Interna";
    if (text.includes("web.contents") || text.includes("odata.feed") || text.includes("json.document") || text.includes("api")) return "API";
    return value && !value.includes("\n") && value.length <= 32 ? value : "Outro";
  }

  if (
    /\bevaluate\b/i.test(trimmed)
    || /\bdefine\b/i.test(trimmed)
    || (/^\s*var\s/im.test(trimmed) && /\breturn\b/im.test(trimmed))
    || /\bsummarizecolumns\s*\(/i.test(value)
    || /\bsummarize\s*\(/i.test(value)
    || /\bselectcolumns\s*\(/i.test(value)
    || /\baddcolumns\s*\(/i.test(value)
    || /\bdatatable\s*\(/i.test(value)
    || /\bcalendar\s*\(/i.test(value)
  ) {
    return "DAX";
  }

  if (text.includes("sql.database") || text.includes("sqlserver") || text.includes("postgresql.database") || text.includes("mysql.database") || text.includes("oracle.database")) return "SQL";
  if (text.includes("excel.workbook") || text.includes(".xlsx") || text.includes(".xls")) return "Excel";
  if (text.includes("web.contents") || text.includes("odata.feed") || text.includes("json.document") || text.includes("api")) return "API";
  return value && !value.includes("\n") && value.length <= 32 ? value : "Outro";
}

function normalizeDatasetSummary(summary: DatasetSummary): DatasetSummary {
  const sourceCounts: Record<string, number> = {};
  const normalizedTables = (summary.tables || []).map((table) => {
    const rawOrigin = table.originDetails || table.origin || "";
    const looksLikeQuery =
      /(\blet\b|sql\.database|excel\.workbook|web\.contents|json\.document|table\.fromrows|evaluate\b|define\b|^\s*var\s|summarizecolumns\s*\(|summarize\s*\(|selectcolumns\s*\(|addcolumns\s*\(|datatable\s*\(|calendar\s*\()/im.test(rawOrigin);
    const originServer = table.origin || "";
    const origin =
      /\bDAX\b/i.test(originServer)
        ? originServer.trim() || classifyOrigin(rawOrigin)
        : looksLikeQuery
          ? classifyOrigin(rawOrigin)
          : originServer.trim() || "Sem origem";
    const originDetails = firstPowerQueryStep(rawOrigin);
    sourceCounts[origin] = (sourceCounts[origin] || 0) + 1;
    return { ...table, origin, originDetails };
  });

  const incomingSourceTypes = summary.sourcesByType || {};
  const sourcesByType = Object.keys(incomingSourceTypes).length ? incomingSourceTypes : sourceCounts;
  const totals = {
    ...summary.totals,
    sources: summary.totals.sources || Object.values(sourcesByType).reduce((total, count) => total + count, 0),
  };

  return { ...summary, totals, sourcesByType, tables: normalizedTables };
}

export function Analysis() {
  const { language } = useI18n();
  const location = useLocation();
  const copy = {
    "pt-BR": {
      title: "Análises",
      subtitle: "Explore o grafo de dependências das medidas DAX gerado a partir da documentação.",
      run: "Geração",
      dataset: "Dataset",
      search: "Buscar medida ou tabela",
      graphTitle: "Grafo de medidas",
      measures: "medidas",
      depth: "Profundidade",
      dependencies: "Depende de",
      usedBy: "Usada por",
      expression: "Expressão DAX",
      table: "Tabela",
      filters: "Classificações",
      usageHint: "Selecione com o clique esquerdo. Abra o nó do grafo com o botão direito.",
      resetView: "Centralizar",
      fullscreen: "Tela cheia",
      exitFullscreen: "Sair da tela cheia",
      close: "Fechar",
      noItems: "Nenhuma análise disponível ainda. Gere uma documentação para ver os grafos.",
      loadError: "Não foi possível carregar as análises",
      noLinks: "Nenhuma",
      indicators: "Indicadores do modelo",
      totalTables: "Tabelas",
      totalColumns: "Colunas",
      totalMeasures: "Medidas",
      totalRelationships: "Relacionamentos",
      totalSources: "Fontes conectadas",
      inactiveRelationships: "Relacionamentos inativos",
      bidirectionalRelationships: "Relacionamentos bidirecionais",
      largestColumnTable: "Mais colunas",
      largestRelationshipTable: "Mais relacionamentos",
      dataTypes: "Colunas por tipo de dado",
      indicatorDataTypes: "Tipos de Dados",
      tableDetails: "Tabelas descritivas",
      origin: "Origem",
      measuresUsingTable: "Medidas Vinculadas",
      searchPlaceholder: "Digite para filtrar...",
      loadingMoreFilter: "Carregando mais…",
      allOptions: "Todas as opções",
      runDurationLabel: "Duração da execução",
      datasetTimingLabel: "Tempo de processamento",
      phaseExtraction: "Extração",
      phaseAi: "IA",
      phaseDoc: "Documento",
      noTimings: "Sem dados de tempo registrados.",
      classifications: {
        base: "Base",
        derived: "Derivada",
        top_level: "Top-level",
        standalone: "Isolada",
      } as Record<string, string>,
    },
    en: {
      title: "Analysis",
      subtitle: "Explore the DAX measure dependency graph generated from the documentation.",
      run: "Run",
      dataset: "Dataset",
      search: "Search measure or table",
      graphTitle: "Measure graph",
      measures: "measures",
      depth: "Depth",
      dependencies: "Depends on",
      usedBy: "Used by",
      expression: "DAX expression",
      table: "Table",
      filters: "Classifications",
      usageHint: "Select with left click. Open the graph node with right click.",
      resetView: "Center",
      fullscreen: "Fullscreen",
      exitFullscreen: "Exit fullscreen",
      close: "Close",
      noItems: "No analysis available yet. Generate documentation to see graphs.",
      loadError: "Could not load analysis",
      noLinks: "None",
      indicators: "Model indicators",
      totalTables: "Tables",
      totalColumns: "Columns",
      totalMeasures: "Measures",
      totalRelationships: "Relationships",
      totalSources: "Connected sources",
      inactiveRelationships: "Inactive relationships",
      bidirectionalRelationships: "Bidirectional relationships",
      largestColumnTable: "Most columns",
      largestRelationshipTable: "Most relationships",
      dataTypes: "Columns by data type",
      indicatorDataTypes: "Data types",
      tableDetails: "Descriptive tables",
      origin: "Origin",
      measuresUsingTable: "Linked measures",
      searchPlaceholder: "Type to filter...",
      loadingMoreFilter: "Loading more…",
      allOptions: "All options",
      runDurationLabel: "Run duration",
      datasetTimingLabel: "Processing time",
      phaseExtraction: "Extraction",
      phaseAi: "AI",
      phaseDoc: "Document",
      noTimings: "No timing data recorded.",
      classifications: {
        base: "Base",
        derived: "Derived",
        top_level: "Top-level",
        standalone: "Standalone",
      } as Record<string, string>,
    },
    es: {
      title: "Análisis",
      subtitle: "Explora el grafo de dependencias de medidas DAX generado desde la documentación.",
      run: "Generación",
      dataset: "Dataset",
      search: "Buscar medida o tabla",
      graphTitle: "Grafo de medidas",
      measures: "medidas",
      depth: "Profundidad",
      dependencies: "Depende de",
      usedBy: "Usada por",
      expression: "Expresión DAX",
      table: "Tabla",
      filters: "Clasificaciones",
      usageHint: "Selecciona con clic izquierdo. Abre el nodo del grafo con clic derecho.",
      resetView: "Centrar",
      fullscreen: "Pantalla completa",
      exitFullscreen: "Salir de pantalla completa",
      close: "Cerrar",
      noItems: "Todavía no hay análisis disponible. Genera una documentación para ver los grafos.",
      loadError: "No se pudo cargar el análisis",
      noLinks: "Ninguna",
      indicators: "Indicadores del modelo",
      totalTables: "Tablas",
      totalColumns: "Columnas",
      totalMeasures: "Medidas",
      totalRelationships: "Relaciones",
      totalSources: "Fuentes conectadas",
      inactiveRelationships: "Relaciones inactivas",
      bidirectionalRelationships: "Relaciones bidireccionales",
      largestColumnTable: "Más columnas",
      largestRelationshipTable: "Más relaciones",
      dataTypes: "Columnas por tipo de dato",
      indicatorDataTypes: "Tipos de datos",
      tableDetails: "Tablas descriptivas",
      origin: "Origen",
      measuresUsingTable: "Medidas vinculadas",
      searchPlaceholder: "Escribe para filtrar...",
      loadingMoreFilter: "Cargando más…",
      allOptions: "Todas las opciones",
      runDurationLabel: "Duración de la ejecución",
      datasetTimingLabel: "Tiempo de procesamiento",
      phaseExtraction: "Extracción",
      phaseAi: "IA",
      phaseDoc: "Documento",
      noTimings: "Sin datos de tiempo registrados.",
      classifications: {
        base: "Base",
        derived: "Derivada",
        top_level: "Top-level",
        standalone: "Aislada",
      } as Record<string, string>,
    },
  }[language];

  const [runs, setRuns] = useState<AnalysisRun[]>([]);
  /** Cursor no SQLite (`next_offset` da API) para próximo GET /analysis/runs. */
  const runsDbCursorRef = useRef({ nextOffset: 0, hasMore: true });
  const [runsPagedMeta, setRunsPagedMeta] = useState<{ hasMore: boolean }>({ hasMore: true });
  const [runsLoadingMore, setRunsLoadingMore] = useState(false);
  const [selectedRunIndex, setSelectedRunIndex] = useState(0);
  const [selectedDataset, setSelectedDataset] = useState("");
  const [graph, setGraph] = useState<MeasureGraph | null>(null);
  const [datasetSummary, setDatasetSummary] = useState<DatasetSummary | null>(null);
  const [activeMeasure, setActiveMeasure] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [enabledClassifications, setEnabledClassifications] = useState<Record<ClassificationKey, boolean>>({
    base: true,
    derived: true,
    top_level: true,
    standalone: true,
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    apiFetch(`${API}/analysis/runs?offset=0&limit=10`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(r.statusText))))
      .then((data) => {
        if (cancelled) return;
        const list = Array.isArray(data.runs) ? data.runs : [];
        runsDbCursorRef.current = {
          nextOffset: typeof data.next_offset === "number" ? data.next_offset : list.length,
          hasMore: Boolean(data.has_more),
        };
        setRunsPagedMeta({ hasMore: runsDbCursorRef.current.hasMore });
        const params = new URLSearchParams(location.search);
        const requestedRunId = params.get("runId");
        const requestedDataset = params.get("dataset");
        const nextIndex = Math.max(0, list.findIndex((run: AnalysisRun) => run.runId && run.runId === requestedRunId));
        setRuns(list);
        setSelectedRunIndex(nextIndex);
        const run = list[nextIndex];
        const hasRequestedDataset = run?.datasets?.some((dataset: { name: string }) => dataset.name === requestedDataset);
        setSelectedDataset(hasRequestedDataset ? requestedDataset || "" : run?.datasets?.[0]?.name || "");
      })
      .catch((e) => !cancelled && setError(e instanceof Error ? e.message : String(e)))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [location.search]);

  const runsLoadingMoreRef = useRef(false);
  const loadMoreRuns = useCallback(() => {
    if (!runsDbCursorRef.current.hasMore || runsLoadingMoreRef.current) return;
    const start = runsDbCursorRef.current.nextOffset;
    runsLoadingMoreRef.current = true;
    setRunsLoadingMore(true);
    apiFetch(`${API}/analysis/runs?offset=${start}&limit=10`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(r.statusText))))
      .then((data) => {
        const incoming = Array.isArray(data.runs) ? data.runs : [];
        runsDbCursorRef.current = {
          nextOffset: typeof data.next_offset === "number" ? data.next_offset : start + incoming.length,
          hasMore: Boolean(data.has_more),
        };
        setRunsPagedMeta({ hasMore: runsDbCursorRef.current.hasMore });
        setRuns((prev) => {
          const ids = new Set(prev.map((x) => x.runId ?? `${x.startedAt}-${x.fileLabel}`));
          const merged = [...prev];
          for (const run of incoming) {
            const id = run.runId ?? `${run.startedAt}-${run.fileLabel}`;
            if (!ids.has(id)) {
              ids.add(id);
              merged.push(run);
            }
          }
          return merged;
        });
      })
      .catch(() => {})
      .finally(() => {
        runsLoadingMoreRef.current = false;
        setRunsLoadingMore(false);
      });
  }, []);

  const selectedRun = runs[selectedRunIndex];

  useEffect(() => {
    if (!selectedRun || !selectedDataset) {
      setGraph(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    const datasetInfo = selectedRun.datasets.find((dataset) => dataset.name === selectedDataset);
    const resultPath = datasetInfo?.resultPath || selectedRun.resultPath;
    const params = new URLSearchParams({ result_path: resultPath, dataset: selectedDataset });
    apiFetch(`${API}/analysis/measure-graph?${params.toString()}`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(r.statusText))))
      .then((data) => {
        if (cancelled) return;
        setGraph(data);
        setActiveMeasure(data.measures?.[0]?.name || "");
        setModalOpen(false);
      })
      .catch((e) => !cancelled && setError(e instanceof Error ? e.message : String(e)))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [selectedRun, selectedDataset]);

  useEffect(() => {
    if (!selectedRun || !selectedDataset) {
      setDatasetSummary(null);
      return;
    }
    const datasetInfo = selectedRun.datasets.find((dataset) => dataset.name === selectedDataset);
    const resultPath = datasetInfo?.resultPath || selectedRun.resultPath;
    const params = new URLSearchParams({ result_path: resultPath, dataset: selectedDataset });
    apiFetch(`${API}/analysis/dataset-summary?${params.toString()}`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(r.statusText))))
      .then((data) => setDatasetSummary(data))
      .catch(() => setDatasetSummary(null));
  }, [selectedRun, selectedDataset]);

  const runOptions = runs.map((run, index) => ({
    value: String(index),
    label: `${formatRunDate(run.startedAt, language)} · ${run.fileLabel}`,
  }));

  const datasetOptions = (selectedRun?.datasets || []).map((dataset) => ({ value: dataset.name, label: dataset.name }));

  const measuresByName = useMemo(() => {
    const map = new Map<string, MeasureNode>();
    for (const measure of graph?.measures || []) map.set(measure.name, measure);
    return map;
  }, [graph]);

  const active = measuresByName.get(activeMeasure) || graph?.measures?.[0] || null;
  const normalizedDatasetSummary = useMemo(
    () => (datasetSummary ? normalizeDatasetSummary(datasetSummary) : null),
    [datasetSummary]
  );

  const lowerSearch = search.trim().toLowerCase();

  const classificationFilteredMeasures = useMemo(() => {
    return (graph?.measures || []).filter((measure) => {
      const key = classificationKeys.includes(measure.classification as ClassificationKey)
        ? (measure.classification as ClassificationKey)
        : "standalone";
      return enabledClassifications[key];
    });
  }, [enabledClassifications, graph]);

  const searchFilteredMeasures = useMemo(() => {
    if (!lowerSearch) return classificationFilteredMeasures;
    return classificationFilteredMeasures.filter((measure) => `${measure.name} ${measure.table}`.toLowerCase().includes(lowerSearch));
  }, [classificationFilteredMeasures, lowerSearch]);

  const visibleNames = useMemo(() => new Set(searchFilteredMeasures.map((measure) => measure.name)), [searchFilteredMeasures]);

  const links = useMemo<GraphLink[]>(() => {
    return searchFilteredMeasures.flatMap((measure) =>
      (measure.dependencies || [])
        .filter((dependency) => visibleNames.has(dependency))
        .map((dependency) => ({ source: dependency, target: measure.name }))
    );
  }, [searchFilteredMeasures, visibleNames]);

  const searchMatches = useMemo(() => {
    return new Set(searchFilteredMeasures.map((measure) => measure.name));
  }, [searchFilteredMeasures]);

  const relatedNames = useMemo(() => {
    if (!active || !visibleNames.has(active.name)) {
      return new Set(searchFilteredMeasures.map((measure) => measure.name));
    }
    return new Set([active.name, ...(active.dependencies || []), ...(active.used_by || [])]);
  }, [active, searchFilteredMeasures, visibleNames]);

  const summary = useMemo(() => {
    const counts: Record<ClassificationKey, number> = { base: 0, derived: 0, top_level: 0, standalone: 0 };
    for (const measure of searchFilteredMeasures) {
      const key = classificationKeys.includes(measure.classification as ClassificationKey)
        ? (measure.classification as ClassificationKey)
        : "standalone";
      counts[key] += 1;
    }
    return counts;
  }, [searchFilteredMeasures]);

  const toggleClassification = (key: ClassificationKey) => {
    setEnabledClassifications((current) => {
      const enabledCount = Object.values(current).filter(Boolean).length;
      if (current[key] && enabledCount === 1) return current;
      return { ...current, [key]: !current[key] };
    });
  };

  if (loading && !graph && runs.length === 0) return <Loading />;

  const graphSurface = (
    <GraphSurface
      activeMeasure={active?.name || ""}
      copy={copy}
      graph={graph}
      isFullscreen={isFullscreen}
      links={links}
      measures={searchFilteredMeasures}
      relatedNames={relatedNames}
      searchMatches={searchMatches}
      summary={summary}
      onExitFullscreen={() => setIsFullscreen(false)}
      onOpenFullscreen={() => setIsFullscreen(true)}
      onOpenMeasure={(measure) => {
        setActiveMeasure(measure.name);
        setModalOpen(true);
      }}
      onSelectMeasure={(measure) => setActiveMeasure(measure.name)}
      search={search}
      onSearchChange={setSearch}
      enabledClassifications={enabledClassifications}
      onToggleClassification={toggleClassification}
    />
  );

  return (
    <Page title={copy.title} subtitle={copy.subtitle}>
      {error && <StatusMessage variant="error"><p>{copy.loadError}: {error}</p></StatusMessage>}
      {!loading && runs.length === 0 && <div className={styles.empty}>{copy.noItems}</div>}
      {runs.length > 0 && (
        <>
          <div className={styles.topFiltersShell}>
            <div className={styles.topFilters}>
              <FilterDropdown
                id="analysis-run"
                label={copy.run}
                options={runOptions}
                value={String(selectedRunIndex)}
                searchPlaceholder={copy.searchPlaceholder}
                emptyLabel={copy.allOptions}
                loadMoreFooterLabel={copy.loadingMoreFilter}
                pageSize={10}
                resetVisibleKey=""
                hasMoreRemote={runsPagedMeta.hasMore}
                loadingMoreRemote={runsLoadingMore}
                onLoadMoreRemote={() => loadMoreRuns()}
                onChange={(value) => {
                  const index = Number(value);
                  setSelectedRunIndex(index);
                  setSelectedDataset(runs[index]?.datasets?.[0]?.name || "");
                }}
              />
              <FilterDropdown
                id="analysis-dataset"
                label={copy.dataset}
                options={datasetOptions}
                value={selectedDataset}
                searchPlaceholder={copy.searchPlaceholder}
                emptyLabel={copy.allOptions}
                loadMoreFooterLabel={copy.loadingMoreFilter}
                pageSize={10}
                resetVisibleKey={selectedRun?.runId ?? String(selectedRunIndex)}
                hasMoreRemote={false}
                onChange={setSelectedDataset}
              />
            </div>
          </div>
          {selectedRun && (
            <RunTimingBar
              run={selectedRun}
              datasetName={selectedDataset}
              copy={copy}
            />
          )}
          {normalizedDatasetSummary && <DatasetSummaryPanel copy={copy} summary={normalizedDatasetSummary} />}
          {graphSurface}
        </>
      )}
      {modalOpen && active && (
        <MeasureDetailModal
          copy={copy}
          measure={active}
          onClose={() => setModalOpen(false)}
          onNavigate={(name) => {
            if (measuresByName.has(name)) setActiveMeasure(name);
          }}
        />
      )}
    </Page>
  );
}

interface SearchableOption {
  value: string;
  label: string;
}

function FilterDropdown({
  id,
  label,
  options,
  value,
  searchPlaceholder,
  emptyLabel,
  loadMoreFooterLabel,
  pageSize = 10,
  resetVisibleKey = "",
  hasMoreRemote = false,
  loadingMoreRemote = false,
  onLoadMoreRemote,
  onChange,
}: {
  id: string;
  label: string;
  options: SearchableOption[];
  value: string;
  searchPlaceholder: string;
  emptyLabel: string;
  loadMoreFooterLabel: string;
  pageSize?: number;
  resetVisibleKey?: string;
  hasMoreRemote?: boolean;
  loadingMoreRemote?: boolean;
  onLoadMoreRemote?: () => void;
  onChange: (value: string) => void;
}) {
  const selectedLabel = options.find((option) => option.value === value)?.label || "";
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  /** Quantas “páginas” de `pageSize` opções filtradas estão visíveis (rolagem até o fim aumenta). */
  const [visibleTier, setVisibleTier] = useState(1);
  const [popoverStyle, setPopoverStyle] = useState<CSSProperties | null>(null);
  const rootRef = useRef<HTMLDivElement | null>(null);
  const triggerRef = useRef<HTMLButtonElement | null>(null);
  const popoverRef = useRef<HTMLDivElement | null>(null);

  const syncPopoverPosition = useCallback(() => {
    const trigger = triggerRef.current;
    if (!trigger) return;
    const rect = trigger.getBoundingClientRect();
    setPopoverStyle({
      top: rect.bottom + 6,
      left: rect.left,
      width: rect.width,
    });
  }, []);

  useLayoutEffect(() => {
    if (!open) {
      setPopoverStyle(null);
      return;
    }
    syncPopoverPosition();
    window.addEventListener("resize", syncPopoverPosition);
    window.addEventListener("scroll", syncPopoverPosition, true);
    const trigger = triggerRef.current;
    const resizeObserver =
      trigger && typeof ResizeObserver !== "undefined"
        ? new ResizeObserver(() => syncPopoverPosition())
        : null;
    if (trigger && resizeObserver) {
      resizeObserver.observe(trigger);
    }
    return () => {
      window.removeEventListener("resize", syncPopoverPosition);
      window.removeEventListener("scroll", syncPopoverPosition, true);
      resizeObserver?.disconnect();
    };
  }, [open, syncPopoverPosition, options.length]);

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (event: PointerEvent) => {
      const target = event.target as Node;
      if (rootRef.current?.contains(target) || popoverRef.current?.contains(target)) {
        return;
      }
      setOpen(false);
      setQuery("");
    };
    document.addEventListener("pointerdown", onPointerDown);
    return () => document.removeEventListener("pointerdown", onPointerDown);
  }, [open]);

  const filteredOptions = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return options;
    return options.filter((option) => option.label.toLowerCase().includes(q));
  }, [options, query]);

  const queryTrim = query.trim();

  useEffect(() => {
    if (open) {
      setVisibleTier(1);
    }
  }, [open, resetVisibleKey, queryTrim]);

  const visibleCap = Math.min(filteredOptions.length, visibleTier * pageSize);
  const displayedOptions = filteredOptions.slice(0, visibleCap);

  const listRef = useRef<HTMLDivElement | null>(null);
  const sentinelRef = useRef<HTMLDivElement | null>(null);
  const loadEndRef = useRef<() => void>(() => {});

  loadEndRef.current = () => {
    if (loadingMoreRemote) return;
    if (queryTrim) return;
    if (visibleTier * pageSize < filteredOptions.length) {
      setVisibleTier((t) => t + 1);
      return;
    }
    if (hasMoreRemote && onLoadMoreRemote) {
      onLoadMoreRemote();
    }
  };

  useLayoutEffect(() => {
    if (!open || loadingMoreRemote || queryTrim || filteredOptions.length === 0) return;
    const el = listRef.current;
    if (!el) return;
    if (el.scrollHeight - el.clientHeight <= 56) {
      loadEndRef.current();
    }
  }, [
    open,
    displayedOptions.length,
    filteredOptions.length,
    hasMoreRemote,
    loadingMoreRemote,
    queryTrim,
    visibleTier,
  ]);

  useEffect(() => {
    if (!open || filteredOptions.length === 0) return;
    const root = listRef.current;
    const sentinel = sentinelRef.current;
    if (!root || !sentinel) return;
    const obs = new IntersectionObserver(
      (entries) => {
        if (!entries[0]?.isIntersecting) return;
        loadEndRef.current();
      },
      { root, rootMargin: "80px 0px 80px 0px", threshold: 0 },
    );
    obs.observe(sentinel);
    return () => obs.disconnect();
  }, [open, filteredOptions.length, displayedOptions.length, hasMoreRemote, loadingMoreRemote]);

  const onListScroll = (event: React.UIEvent<HTMLDivElement>) => {
    const el = event.currentTarget;
    const threshold = 48;
    if (el.scrollHeight - el.scrollTop - el.clientHeight > threshold) return;
    loadEndRef.current();
  };

  return (
    <div ref={rootRef} className={styles.filterDropdown}>
      <span className={styles.label}>{label}</span>
      <button
        ref={triggerRef}
        id={id}
        type="button"
        className={styles.filterTrigger}
        aria-haspopup="listbox"
        aria-expanded={open}
        onClick={() => {
          if (!open) {
            const rect = triggerRef.current?.getBoundingClientRect();
            if (rect) {
              setPopoverStyle({
                top: rect.bottom + 6,
                left: rect.left,
                width: rect.width,
              });
            }
            setOpen(true);
          } else {
            setOpen(false);
            setPopoverStyle(null);
          }
          setQuery("");
        }}
      >
        <span>{selectedLabel || emptyLabel}</span>
        <span aria-hidden>v</span>
      </button>
      {open &&
        createPortal(
          <div ref={popoverRef} className={styles.filterPopover} style={popoverStyle ?? undefined}>
            <input
              className={styles.input}
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder={searchPlaceholder}
              autoFocus
            />
            <div
              ref={listRef}
              className={styles.filterList}
              role="listbox"
              aria-labelledby={id}
              onScroll={onListScroll}
            >
              {displayedOptions.map((option) => (
                <button
                  key={option.value}
                  type="button"
                  role="option"
                  aria-selected={option.value === value}
                  className={[styles.filterOption, option.value === value ? styles.filterOptionSelected : ""].filter(Boolean).join(" ")}
                  onClick={() => {
                    onChange(option.value);
                    setOpen(false);
                    setQuery("");
                  }}
                >
                  {option.label}
                </button>
              ))}
              {filteredOptions.length === 0 && <div className={styles.filterEmpty}>{emptyLabel}</div>}
              {filteredOptions.length > 0 &&
                (!queryTrim && (visibleTier * pageSize < filteredOptions.length || hasMoreRemote) ? (
                  <div ref={sentinelRef} className={styles.filterListSentinel} aria-hidden />
                ) : null)}
            </div>
            {loadingMoreRemote ? (
              <div className={styles.filterListFooter} aria-live="polite">
                {loadMoreFooterLabel}
              </div>
            ) : null}
          </div>,
          document.body,
        )}
    </div>
  );
}

function RunTimingBar({
  run,
  datasetName,
  copy,
}: {
  run: AnalysisRun;
  datasetName: string;
  copy: any;
}) {
  const dataset = run.datasets.find((item) => item.name === datasetName) || null;
  const runDuration = run.runDurationSeconds ?? null;
  const datasetDuration = dataset?.durationSeconds ?? null;
  const hasAnything =
    runDuration !== null
    || datasetDuration !== null
    || (dataset?.extractionSeconds ?? null) !== null
    || (dataset?.aiSeconds ?? null) !== null
    || (dataset?.docSeconds ?? null) !== null;
  if (!hasAnything) return null;
  return (
    <div className={styles.timingBar}>
      <div className={styles.timingBarRun}>
        <span className={styles.timingBarLabel}>{copy.runDurationLabel}</span>
        <span className={styles.timingBarValue}>{formatDurationSeconds(runDuration)}</span>
      </div>
      {dataset && (
        <div className={styles.timingBarDataset}>
          <span className={styles.timingBarLabel}>
            {copy.datasetTimingLabel}
            <span className={styles.timingBarDatasetName}> · {dataset.name}</span>
          </span>
          <span className={styles.timingBarPhases}>
            <span className={styles.timingBarPhase}>
              {copy.phaseExtraction}: <strong>{formatDurationSeconds(dataset.extractionSeconds)}</strong>
            </span>
            <span className={styles.timingBarPhase}>
              {copy.phaseAi}: <strong>{formatDurationSeconds(dataset.aiSeconds)}</strong>
            </span>
            <span className={styles.timingBarPhase}>
              {copy.phaseDoc}: <strong>{formatDurationSeconds(dataset.docSeconds)}</strong>
            </span>
            <span className={styles.timingBarPhaseTotal}>
              = <strong>{formatDurationSeconds(datasetDuration)}</strong>
            </span>
          </span>
        </div>
      )}
    </div>
  );
}


function DatasetSummaryPanel({ copy, summary }: { copy: any; summary: DatasetSummary }) {
  const { language } = useI18n();
  const sortedDataTypes = Object.entries(summary.dataTypes).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const distinctDataTypeCount = sortedDataTypes.filter(([, count]) => count > 0).length;
  const primaryCards = [
    [copy.totalTables, summary.totals.tables],
    [copy.totalColumns, summary.totals.columns],
    [copy.totalMeasures, summary.totals.measures],
    [copy.totalRelationships, summary.totals.relationships],
    [copy.totalSources, summary.totals.sources],
    [copy.indicatorDataTypes, distinctDataTypeCount],
  ];
  const secondaryCards = [
    [copy.inactiveRelationships, summary.totals.inactiveRelationships],
    [copy.bidirectionalRelationships, summary.totals.bidirectionalRelationships],
    [copy.largestColumnTable, `${summary.largestColumnTable.name || "-"} (${summary.largestColumnTable.columns})`],
    [copy.largestRelationshipTable, `${summary.largestRelationshipTable.name || "-"} (${summary.largestRelationshipTable.relationships})`],
  ];
  const maxDataTypeCount = Math.max(1, ...sortedDataTypes.map(([, count]) => count));
  const sortedSourceTypes = Object.entries(summary.sourcesByType || {}).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const sourcePieData = sortedSourceTypes
    .filter(([, count]) => count > 0)
    .map(([name, count], i) => ({
      name,
      value: count,
      color: SOURCE_DONUT_COLORS[i % SOURCE_DONUT_COLORS.length],
    }));
  const sourceTablesTotal = sourcePieData.reduce((sum, item) => sum + item.value, 0);

  return (
    <section className={styles.summarySection} aria-label={copy.indicators}>
      <h2 className={styles.summaryTitle}>{copy.indicators}</h2>
      <div className={styles.primaryIndicatorGrid}>
        {primaryCards.map(([label, value]) => (
          <Card key={label} className={styles.indicatorCard}>
            <span className={styles.indicatorLabel}>{label}</span>
            <strong className={styles.indicatorValue}>{value}</strong>
          </Card>
        ))}
      </div>
      <div className={styles.secondaryIndicatorGrid}>
        {secondaryCards.map(([label, value]) => (
          <Card key={label} className={styles.indicatorCard}>
            <span className={styles.indicatorLabel}>{label}</span>
            <strong className={styles.indicatorValue}>{value}</strong>
          </Card>
        ))}
      </div>

      <div className={styles.summaryColumns}>
        <Card className={styles.summaryBarsCard}>
          <h3 className={styles.sectionTitle}>{copy.dataTypes}</h3>
          <div className={styles.barList}>
            {sortedDataTypes.map(([type, count]) => (
              <div key={type} className={styles.barRow}>
                <span className={styles.barLabel}>{type}</span>
                <div className={styles.barTrack}>
                  <span className={styles.barFill} style={{ width: `${Math.max(4, (count / maxDataTypeCount) * 100)}%` }} />
                </div>
                <strong className={styles.barValue}>{count}</strong>
              </div>
            ))}
          </div>
        </Card>
        <Card className={styles.summarySourcesCard}>
          <h3 className={styles.sectionTitle}>{copy.totalSources}</h3>
          <div className={styles.sourcesChartWrap}>
            {sourcePieData.length === 0 ? (
              <div className={styles.sourcesChartEmpty}>—</div>
            ) : (
              <ResponsiveContainer width="100%" height={220}>
                <PieChart margin={{ top: 8, left: 4, right: 8, bottom: 8 }}>
                  <Pie
                    data={sourcePieData}
                    dataKey="value"
                    nameKey="name"
                    cx="55%"
                    cy="52%"
                    innerRadius={46}
                    outerRadius={74}
                    label={renderSourceDonutSliceLabel(language)}
                    labelLine={{ stroke: "var(--border-strong)", strokeWidth: 1 }}
                    paddingAngle={sourcePieData.length > 1 ? 1 : 0}
                  >
                    {sourcePieData.map((entry) => (
                      <Cell key={entry.name} fill={entry.color} stroke="rgba(255,255,255,0.92)" strokeWidth={1} />
                    ))}
                    <Label
                      content={({ viewBox }) => {
                        const cx = Number((viewBox as { cx?: number })?.cx);
                        const cy = Number((viewBox as { cy?: number })?.cy);
                        if (!Number.isFinite(cx) || !Number.isFinite(cy)) return null;
                        return (
                          <text x={cx} y={cy} textAnchor="middle" dominantBaseline="middle">
                            <tspan x={cx} dy="-0.28em" fontSize={17} fontWeight={700} fill="var(--fg-primary)">
                              {formatLocaleInteger(sourceTablesTotal, language)}
                            </tspan>
                            <tspan x={cx} dy="1.25em" fontSize={11} fontWeight={600} fill="var(--fg-tertiary)">
                              {copy.totalTables}
                            </tspan>
                          </text>
                        );
                      }}
                    />
                  </Pie>
                  <Tooltip
                    formatter={(value: number, name: string, item: { percent?: number; payload?: { percent?: number } }) => {
                      const pct = typeof item?.percent === "number" ? item.percent : item?.payload?.percent;
                      const pctStr = typeof pct === "number" ? ` · ${(pct * 100).toFixed(0)}%` : "";
                      return [`${formatLocaleInteger(Number(value), language)}${pctStr}`, name];
                    }}
                  />
                  <Legend
                    verticalAlign="top"
                    align="left"
                    layout="vertical"
                    wrapperStyle={{ top: 0, left: 0, paddingTop: 2 }}
                    iconSize={10}
                    formatter={(value) => (
                      <span style={{ color: "var(--fg-primary)", fontSize: 12, fontWeight: 600 }}>{value}</span>
                    )}
                  />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
        </Card>
      </div>

      <Card className={styles.tableCard}>
        <h3 className={styles.sectionTitle}>{copy.tableDetails}</h3>
        <div className={styles.tableScroller}>
          <table className={styles.summaryTable} lang={language === "pt-BR" ? "pt-BR" : language}>
            <thead>
              <tr>
                <th>{copy.table}</th>
                <th>{copy.origin}</th>
                <th>{copy.totalColumns}</th>
                <th>{copy.totalRelationships}</th>
                <th>{copy.measuresUsingTable}</th>
              </tr>
            </thead>
            <tbody>
              {summary.tables.map((table) => (
                <tr key={table.name}>
                  <td>{table.name}</td>
                  <td className={styles.originCell} title={table.originDetails || undefined}>
                    <strong>{table.origin || "-"}</strong>
                    {table.originDetails ? <span>{table.originDetails}</span> : null}
                  </td>
                  <td>{table.columns}</td>
                  <td>{table.relationships}</td>
                  <td>{table.measuresUsingTable}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </section>
  );
}

interface GraphSurfaceProps {
  activeMeasure: string;
  copy: ReturnType<typeof useI18n> extends never ? never : {
    graphTitle: string;
    measures: string;
    usageHint: string;
    resetView: string;
    fullscreen: string;
    exitFullscreen: string;
    noItems: string;
    search: string;
    filters: string;
    classifications: Record<string, string>;
  };
  graph: MeasureGraph | null;
  isFullscreen: boolean;
  links: GraphLink[];
  measures: MeasureNode[];
  relatedNames: Set<string>;
  searchMatches: Set<string>;
  summary: Record<ClassificationKey, number>;
  onExitFullscreen: () => void;
  onOpenFullscreen: () => void;
  onOpenMeasure: (measure: MeasureNode) => void;
  onSelectMeasure: (measure: MeasureNode) => void;
  search: string;
  onSearchChange: (value: string) => void;
  enabledClassifications: Record<ClassificationKey, boolean>;
  onToggleClassification: (key: ClassificationKey) => void;
}

function GraphSurface({
  activeMeasure,
  copy,
  graph,
  isFullscreen,
  links,
  measures,
  relatedNames,
  searchMatches,
  summary,
  onExitFullscreen,
  onOpenFullscreen,
  onOpenMeasure,
  onSelectMeasure,
  search,
  onSearchChange,
  enabledClassifications,
  onToggleClassification,
}: GraphSurfaceProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const svgRef = useRef<SVGSVGElement | null>(null);
  const simulationRef = useRef<Simulation<GraphNode, GraphLink> | null>(null);
  const dragRef = useRef<{ id: string; startX: number; startY: number; moved: boolean } | null>(null);
  const panRef = useRef<{ x: number; y: number; startX: number; startY: number } | null>(null);
  const graphFrameRef = useRef<number | null>(null);
  const transformFrameRef = useRef<number | null>(null);
  const pendingTransformRef = useRef<ViewTransform | null>(null);
  const [size, setSize] = useState({ width: 960, height: 620 });
  const [nodes, setNodes] = useState<GraphNode[]>([]);
  const [renderLinks, setRenderLinks] = useState<GraphLink[]>([]);
  const [transform, setTransform] = useState<ViewTransform>({ x: 0, y: 0, scale: 1 });
  const [hoveredNode, setHoveredNode] = useState<{ name: string; x: number; y: number } | null>(null);

  const resetView = useCallback(() => {
    setTransform({ x: 0, y: 0, scale: 1 });
  }, []);

  const scheduleGraphRender = useCallback((nextNodes: GraphNode[], nextLinks: GraphLink[]) => {
    if (graphFrameRef.current !== null) return;
    graphFrameRef.current = window.requestAnimationFrame(() => {
      graphFrameRef.current = null;
      setNodes([...nextNodes]);
      setRenderLinks([...nextLinks]);
    });
  }, []);

  const scheduleTransform = useCallback((nextTransform: ViewTransform) => {
    pendingTransformRef.current = nextTransform;
    if (transformFrameRef.current !== null) return;
    transformFrameRef.current = window.requestAnimationFrame(() => {
      transformFrameRef.current = null;
      const pending = pendingTransformRef.current;
      if (pending) setTransform(pending);
      pendingTransformRef.current = null;
    });
  }, []);

  useEffect(() => {
    return () => {
      if (graphFrameRef.current !== null) window.cancelAnimationFrame(graphFrameRef.current);
      if (transformFrameRef.current !== null) window.cancelAnimationFrame(transformFrameRef.current);
    };
  }, []);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const observer = new ResizeObserver((entries) => {
      const rect = entries[0]?.contentRect;
      if (!rect) return;
      setSize({ width: Math.max(360, rect.width), height: Math.max(isFullscreen ? 520 : 460, rect.height) });
    });
    observer.observe(el);
    return () => observer.disconnect();
  }, [isFullscreen]);

  useEffect(() => {
    resetView();
  }, [graph?.file, resetView]);

  useEffect(() => {
    simulationRef.current?.stop();
    const initialNodes: GraphNode[] = measures.map((measure, index) => {
      const angle = (index / Math.max(1, measures.length)) * Math.PI * 2;
      const radius = 16 + Math.min(12, nodeConnectionCount(measure) * 2);
      return {
        id: measure.name,
        measure,
        radius,
        x: size.width / 2 + Math.cos(angle) * Math.min(180, size.width / 4),
        y: size.height / 2 + Math.sin(angle) * Math.min(180, size.height / 4),
      };
    });
    const simLinks = links.map((link) => ({ ...link }));
    setNodes(initialNodes);
    setRenderLinks(simLinks);
    if (!initialNodes.length) return;

    const simulation = forceSimulation<GraphNode>(initialNodes)
      .force("link", forceLink<GraphNode, GraphLink>(simLinks).id((node) => node.id).distance(120).strength(0.62))
      .force("charge", forceManyBody<GraphNode>().strength(-360))
      .force("collision", forceCollide<GraphNode>().radius((node) => node.radius + 28).strength(0.9))
      .force("center", forceCenter(size.width / 2, size.height / 2))
      .alpha(0.95)
      .alphaDecay(initialNodes.length > 100 ? 0.07 : 0.045);

    if (initialNodes.length >= LARGE_GRAPH_NODE_THRESHOLD) {
      simulation.stop();
      simulation.tick(Math.min(220, 70 + Math.round(Math.sqrt(initialNodes.length) * 8)));
      setNodes([...initialNodes]);
      setRenderLinks([...simLinks]);
      simulationRef.current = simulation;
      return () => {
        simulation.stop();
      };
    }

    simulation.on("tick", () => {
      scheduleGraphRender(initialNodes, simLinks);
      if (simulation.alpha() < 0.08) {
        simulation.stop();
        setNodes([...initialNodes]);
        setRenderLinks([...simLinks]);
      }
    });
    simulationRef.current = simulation;
    return () => {
      simulation.stop();
      if (graphFrameRef.current !== null) {
        window.cancelAnimationFrame(graphFrameRef.current);
        graphFrameRef.current = null;
      }
    };
  }, [links, measures, scheduleGraphRender, size.height, size.width]);

  const toGraphPoint = (event: React.PointerEvent<SVGSVGElement> | React.WheelEvent<SVGSVGElement>) => {
    const rect = svgRef.current?.getBoundingClientRect();
    if (!rect) return { x: 0, y: 0 };
    return {
      x: (event.clientX - rect.left - transform.x) / transform.scale,
      y: (event.clientY - rect.top - transform.y) / transform.scale,
    };
  };

  const moveDraggingNode = (event: React.PointerEvent<SVGSVGElement>) => {
    if (!dragRef.current) return;
    const distance = Math.hypot(event.clientX - dragRef.current.startX, event.clientY - dragRef.current.startY);
    if (distance < 4 && !dragRef.current.moved) return;
    dragRef.current.moved = true;
    const point = toGraphPoint(event);
    const node = simulationRef.current?.nodes().find((item) => item.id === dragRef.current?.id);
    if (!node) return;
    node.fx = point.x;
    node.fy = point.y;
    node.x = point.x;
    node.y = point.y;
    simulationRef.current?.alphaTarget(0.18).restart();
    setNodes([...(simulationRef.current?.nodes() || [])]);
  };

  const onPointerMove = (event: React.PointerEvent<SVGSVGElement>) => {
    if (dragRef.current) {
      moveDraggingNode(event);
      return;
    }
    if (panRef.current) {
      scheduleTransform({
        scale: transform.scale,
        x: panRef.current!.x + event.clientX - panRef.current!.startX,
        y: panRef.current!.y + event.clientY - panRef.current!.startY,
      });
    }
  };

  const onPointerUp = (event: React.PointerEvent<SVGSVGElement>) => {
    if (dragRef.current) {
      const node = simulationRef.current?.nodes().find((item) => item.id === dragRef.current?.id);
      const wasMoved = dragRef.current.moved;
      if (node) {
        node.fx = null;
        node.fy = null;
        if (!wasMoved) onSelectMeasure(node.measure);
      }
      simulationRef.current?.alphaTarget(0);
    }
    dragRef.current = null;
    panRef.current = null;
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
  };

  const onWheel = (event: React.WheelEvent<SVGSVGElement>) => {
    if (!isFullscreen) return;
    event.preventDefault();
    const rect = svgRef.current?.getBoundingClientRect();
    if (!rect) return;
    const nextScale = Math.max(0.35, Math.min(2.6, transform.scale * (event.deltaY > 0 ? 0.9 : 1.1)));
    const mouseX = event.clientX - rect.left;
    const mouseY = event.clientY - rect.top;
    const graphX = (mouseX - transform.x) / transform.scale;
    const graphY = (mouseY - transform.y) / transform.scale;
    scheduleTransform({
      scale: nextScale,
      x: mouseX - graphX * nextScale,
      y: mouseY - graphY * nextScale,
    });
  };

  const openFullscreenLabel = isFullscreen ? copy.exitFullscreen : copy.fullscreen;
  const hasSearch = searchMatches.size !== measures.length;

  return (
    <div className={isFullscreen ? styles.fullscreenOverlay : ""}>
      <Card className={[styles.graphCard, isFullscreen ? styles.graphCardFullscreen : ""].filter(Boolean).join(" ")}>
        <div className={styles.graphHeader}>
          <div>
            <h2 className={styles.graphTitle}>{copy.graphTitle}</h2>
            <p className={styles.graphMeta}>{graph?.file || ""} · {measures.length} {copy.measures}</p>
            <p className={styles.graphHint}>{copy.usageHint}</p>
          </div>
          <div className={styles.graphActions}>
            <Button type="button" variant="secondary" size="small" onClick={resetView}>{copy.resetView}</Button>
            <Button type="button" variant="secondary" size="small" onClick={isFullscreen ? onExitFullscreen : onOpenFullscreen}>
              {openFullscreenLabel}
            </Button>
          </div>
        </div>
        <div className={styles.graphControls}>
          <div className={styles.searchField}>
            <label className={styles.label} htmlFor={isFullscreen ? "measure-search-fullscreen" : "measure-search"}>{copy.search}</label>
            <input id={isFullscreen ? "measure-search-fullscreen" : "measure-search"} className={styles.input} value={search} onChange={(e) => onSearchChange(e.target.value)} />
          </div>
          <fieldset className={styles.filterGroup}>
            <legend>{copy.filters}</legend>
            <div className={styles.filterChips}>
              {classificationKeys.map((key) => (
                <button
                  key={key}
                  type="button"
                  className={[styles.filterChip, enabledClassifications[key] ? styles.filterChipActive : ""].filter(Boolean).join(" ")}
                  onClick={() => onToggleClassification(key)}
                >
                  <span className={styles.dot} style={{ background: classificationColor[key] }} />
                  {copy.classifications[key]}
                </button>
              ))}
            </div>
          </fieldset>
        </div>

        <div ref={containerRef} className={styles.graphWrap}>
          {measures.length === 0 ? (
            <div className={styles.empty}>{copy.noItems}</div>
          ) : (
            <svg
              ref={svgRef}
              className={styles.graphSvg}
              width={size.width}
              height={size.height}
              role="img"
              aria-label={copy.graphTitle}
              onPointerDown={(event) => {
                event.currentTarget.setPointerCapture(event.pointerId);
                panRef.current = { x: transform.x, y: transform.y, startX: event.clientX, startY: event.clientY };
              }}
              onPointerMove={onPointerMove}
              onPointerUp={onPointerUp}
              onPointerCancel={onPointerUp}
              onWheel={isFullscreen ? onWheel : undefined}
            >
              <defs>
                <marker id="measure-graph-arrow" markerWidth="10" markerHeight="10" refX="8" refY="3" orient="auto" markerUnits="strokeWidth">
                  <path d="M0,0 L0,6 L8,3 z" fill="currentColor" />
                </marker>
              </defs>
              <rect className={styles.canvasBg} width={size.width} height={size.height} />
              <g transform={`translate(${transform.x}, ${transform.y}) scale(${transform.scale})`}>
                <g className={styles.edgeLayer}>
                  {renderLinks.map((link, index) => {
                    const source = resolveLinkNode(link.source);
                    const target = resolveLinkNode(link.target);
                    if (!source || !target) return null;
                    const related = activeMeasure && source.id !== activeMeasure && target.id !== activeMeasure && (!relatedNames.has(source.id) || !relatedNames.has(target.id));
                    return (
                      <line
                        key={`${source.id}-${target.id}-${index}`}
                        className={[styles.edge, related ? styles.edgeMuted : ""].filter(Boolean).join(" ")}
                        x1={source.x || 0}
                        y1={source.y || 0}
                        x2={target.x || 0}
                        y2={target.y || 0}
                        markerEnd="url(#measure-graph-arrow)"
                      />
                    );
                  })}
                </g>
                <g className={styles.nodeLayer}>
                  {nodes.map((node) => {
                    const isActive = activeMeasure === node.id;
                    const isRelated = !activeMeasure || relatedNames.has(node.id);
                    const isSearchMatch = searchMatches.has(node.id);
                    const classColor = classificationColor[node.measure.classification] || classificationColor.standalone;
                    const showLabel = measures.length <= LABEL_RENDER_THRESHOLD || isActive || (hasSearch && isSearchMatch) || (activeMeasure && isRelated);
                    return (
                      <g
                        key={node.id}
                        className={[
                          styles.node,
                          isActive ? styles.nodeSelected : "",
                          !isRelated || (hasSearch && !isSearchMatch) ? styles.nodeMuted : "",
                        ].filter(Boolean).join(" ")}
                        transform={`translate(${node.x || 0}, ${node.y || 0})`}
                        onPointerDown={(event) => {
                          if (event.button !== 0) return;
                          event.stopPropagation();
                          event.currentTarget.ownerSVGElement?.setPointerCapture(event.pointerId);
                          dragRef.current = { id: node.id, startX: event.clientX, startY: event.clientY, moved: false };
                        }}
                        onPointerEnter={(event) => setHoveredNode({ name: node.id, x: event.clientX, y: event.clientY })}
                        onPointerMove={(event) => setHoveredNode({ name: node.id, x: event.clientX, y: event.clientY })}
                        onPointerLeave={() => setHoveredNode(null)}
                        onContextMenu={(event) => {
                          event.preventDefault();
                          event.stopPropagation();
                          setHoveredNode(null);
                          onOpenMeasure(node.measure);
                        }}
                      >
                        <title>{node.id}</title>
                        <circle className={styles.nodeHalo} r={node.radius + 7} fill={classColor} />
                        <circle className={styles.nodeCircle} r={node.radius} fill={classColor} />
                        {showLabel && <text className={styles.nodeText} y={node.radius + 17} textAnchor="middle">{truncate(node.id, 22)}</text>}
                      </g>
                    );
                  })}
                </g>
              </g>
            </svg>
          )}
          <div className={styles.summaryBar}>
            <span>{measures.length} {copy.measures}</span>
            {classificationKeys.map((key) => (
              <span key={key}>
                <span className={styles.dot} style={{ background: classificationColor[key] }} />
                {summary[key]} {copy.classifications[key]}
              </span>
            ))}
          </div>
          {hoveredNode && (
            <div className={styles.nodeTooltip} style={{ left: hoveredNode.x + 12, top: hoveredNode.y + 12 }}>
              {hoveredNode.name}
            </div>
          )}
        </div>
      </Card>
    </div>
  );
}

interface MeasureDetailModalProps {
  copy: {
    close: string;
    table: string;
    depth: string;
    dependencies: string;
    usedBy: string;
    expression: string;
    noLinks: string;
    classifications: Record<string, string>;
  };
  measure: MeasureNode;
  onClose: () => void;
  onNavigate: (name: string) => void;
}

function MeasureDetailModal({ copy, measure, onClose, onNavigate }: MeasureDetailModalProps) {
  return (
    <div className={styles.modalOverlay} role="dialog" aria-modal="true" aria-labelledby="measure-detail-title">
      <div className={styles.modalBackdrop} onClick={onClose} aria-hidden="true" />
      <div className={styles.modal}>
        <div className={styles.modalHeader}>
          <div>
            <h2 id="measure-detail-title" className={styles.detailTitle}>{measure.name}</h2>
            <p className={styles.detailMeta}>{copy.table}: {measure.table || "-"}</p>
          </div>
          <button type="button" className={styles.closeButton} onClick={onClose} aria-label={copy.close}>x</button>
        </div>
        <div className={styles.badgeRow}>
          <span className={styles.badge}>{copy.classifications[measure.classification] || measure.classification}</span>
          <span className={styles.badge}>{copy.depth}: {measure.dependency_depth}</span>
        </div>
        <h3 className={styles.sectionTitle}>{copy.dependencies}</h3>
        <div className={styles.linkList}>
          {measure.dependencies.length ? measure.dependencies.map((name) => (
            <button key={name} type="button" className={styles.measureButton} onClick={() => onNavigate(name)}>{name}</button>
          )) : <span className={styles.detailMeta}>{copy.noLinks}</span>}
        </div>
        <h3 className={styles.sectionTitle}>{copy.usedBy}</h3>
        <div className={styles.linkList}>
          {measure.used_by.length ? measure.used_by.map((name) => (
            <button key={name} type="button" className={styles.measureButton} onClick={() => onNavigate(name)}>{name}</button>
          )) : <span className={styles.detailMeta}>{copy.noLinks}</span>}
        </div>
        <h3 className={styles.sectionTitle}>{copy.expression}</h3>
        <pre className={styles.expression}>{measure.expression || "-"}</pre>
      </div>
    </div>
  );
}
