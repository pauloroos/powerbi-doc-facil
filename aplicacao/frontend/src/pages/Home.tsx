import { useState, useEffect } from "react";
import { useLocation } from "react-router-dom";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  Legend,
  LabelList,
} from "recharts";
import { Page, Card } from "../components/ui";
import { API, apiFetch } from "../api-base";
import { useI18n } from "../i18n";
import styles from "./Home.module.css";

interface HomeMetrics {
  totalProjects: number;
  totalWithAi: number;
  totalWithoutAi: number;
  totalDatasets: number;
  totalTables: number;
  totalColumns: number;
  totalMeasures: number;
  totalRelationships: number;
  providers: Array<{ provider: string; count: number }>;
  byDay: Array<{ date: string; total: number }>;
  recentRuns: Array<{ startedAt: string; datasetsCount: number; providerTypeLabel: string; fileLabel: string }>;
}

const defaultMetrics: HomeMetrics = {
  totalProjects: 0,
  totalWithAi: 0,
  totalWithoutAi: 0,
  totalDatasets: 0,
  totalTables: 0,
  totalColumns: 0,
  totalMeasures: 0,
  totalRelationships: 0,
  providers: [],
  byDay: [],
  recentRuns: [],
};

export const showcaseMetrics: HomeMetrics = {
  totalProjects: 128,
  totalWithAi: 94,
  totalWithoutAi: 34,
  totalDatasets: 241,
  totalTables: 1847,
  totalColumns: 12896,
  totalMeasures: 3924,
  totalRelationships: 618,
  providers: [
    { provider: "Google", count: 56 },
    { provider: "OpenAI", count: 24 },
    { provider: "Claude", count: 9 },
    { provider: "OpenRouter", count: 5 },
    { provider: "Local", count: 0 },
  ],
  byDay: [
    { date: "2026-03-05", total: 6 },
    { date: "2026-03-07", total: 9 },
    { date: "2026-03-09", total: 12 },
    { date: "2026-03-11", total: 14 },
    { date: "2026-03-13", total: 11 },
    { date: "2026-03-15", total: 17 },
    { date: "2026-03-17", total: 13 },
  ],
  recentRuns: [
    { startedAt: "2026-03-17T09:42:00", datasetsCount: 8, providerTypeLabel: "Google Gemini", fileLabel: "executivo-financeiro.pbix +7" },
    { startedAt: "2026-03-17T08:15:00", datasetsCount: 5, providerTypeLabel: "OpenAI GPT-4.1", fileLabel: "pipeline-comercial.pbix +4" },
    { startedAt: "2026-03-16T18:24:00", datasetsCount: 12, providerTypeLabel: "Google Gemini", fileLabel: "supply-chain-global.pbix +11" },
    { startedAt: "2026-03-16T15:03:00", datasetsCount: 7, providerTypeLabel: "Claude 3.7 Sonnet", fileLabel: "people-analytics.pbix +6" },
    { startedAt: "2026-03-15T11:18:00", datasetsCount: 4, providerTypeLabel: "Sem IA", fileLabel: "board-kpis.pbix +3" },
    { startedAt: "2026-03-14T16:51:00", datasetsCount: 10, providerTypeLabel: "OpenRouter", fileLabel: "operacoes-latam.pbix +9" },
  ],
};

function renderPieLabel(props: any) {
  const { x, y, value, percent } = props;
  if (value == null || x == null || y == null) return null;
  const textValue =
    value != null && typeof percent === "number"
      ? `${value} (${(percent * 100).toFixed(0)}%)`
      : String(value ?? "");

  const charWidth = 6;
  const paddingX = 6;
  const textWidth = textValue.length * charWidth;
  const width = textWidth + paddingX * 2;
  const height = 18;
  const rectX = x - width / 2;
  const rectY = y - height / 2;
  const textX = x;
  const textY = rectY + height / 2 + 4;

  return (
    <g>
      <rect
        x={rectX}
        y={rectY}
        width={width}
        height={height}
        rx={4}
        ry={4}
        fill="var(--surface)"
        stroke="var(--border-subtle)"
      />
      <text
        x={textX}
        y={textY}
        textAnchor="middle"
        fill="var(--fg-primary)"
        fontSize={11}
      >
        {textValue}
      </text>
    </g>
  );
}

function renderBarLabel(props: any) {
  const { x, width, y, value } = props;
  if (value == null || x == null || y == null) return null;
  const centerX = width != null ? x + width / 2 : x;
  const text = String(value);
  const charWidth = 6;
  const paddingX = 6;
  const textWidth = text.length * charWidth;
  const widthRect = textWidth + paddingX * 2;
  const height = 18;
  const rectX = centerX - widthRect / 2;
  const rectY = y - height - 2;
  const textX = centerX;
  const textY = rectY + height / 2 + 4;

  return (
    <g>
      <rect
        x={rectX}
        y={rectY}
        width={widthRect}
        height={height}
        rx={4}
        ry={4}
        fill="var(--surface)"
        stroke="var(--border-subtle)"
      />
      <text
        x={textX}
        y={textY}
        textAnchor="middle"
        fill="var(--fg-primary)"
        fontSize={11}
      >
        {text}
      </text>
    </g>
  );
}

function renderLineLabel(props: any) {
  const { x, y, value } = props;
  if (value == null || x == null || y == null) return null;
  const text = String(value);
  const charWidth = 6;
  const paddingX = 6;
  const textWidth = text.length * charWidth;
  const width = textWidth + paddingX * 2;
  const height = 18;
  const rectX = x - width / 2;
  const rectY = y - height - 6;
  const textX = x;
  const textY = rectY + height / 2 + 4;

  return (
    <g>
      <rect
        x={rectX}
        y={rectY}
        width={width}
        height={height}
        rx={4}
        ry={4}
        fill="var(--surface)"
        stroke="var(--border-subtle)"
      />
      <text
        x={textX}
        y={textY}
        textAnchor="middle"
        fill="var(--fg-primary)"
        fontSize={11}
      >
        {text}
      </text>
    </g>
  );
}

/** Agrupamento de milhares conforme o locale (ex.: pt-BR 12.896, en 12,896). */
function formatLocaleInteger(value: number, locale: string): string {
  try {
    return new Intl.NumberFormat(locale, { maximumFractionDigits: 0 }).format(value);
  } catch {
    return String(Math.round(value));
  }
}

interface HomeProps {
  mockData?: HomeMetrics;
}

export function Home({ mockData }: HomeProps = {}) {
  const location = useLocation();
  const { language } = useI18n();
  const [metrics, setMetrics] = useState<HomeMetrics>(defaultMetrics);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const useShowcaseMetrics = !!mockData || new URLSearchParams(location.search).get("mock") === "site";

  const copy = {
    "pt-BR": {
      title: "Bem-vindo ao Power BI Doc Fácil",
      subtitle: "Gere documentação técnica e diagramas dos seus modelos Power BI em poucos cliques, com opção de descrições geradas por IA e suporte a múltiplos provedores.",
      loadError: "Não foi possível carregar as métricas",
      kpis: [
        ["Execuções", "vezes que trabalhou", metrics.totalProjects],
        ["Documentações", "arquivos .pbix documentados", metrics.totalDatasets],
        ["Tabelas documentadas", "total nos modelos extraídos", metrics.totalTables],
        ["Colunas documentadas", "colunas dos modelos extraídos", metrics.totalColumns],
        ["Medidas documentadas", "medidas DAX dos modelos", metrics.totalMeasures],
        ["Relacionamentos", "entre tabelas documentadas", metrics.totalRelationships],
      ],
      withAiVsWithout: "Com IA vs Sem IA",
      withAi: "Com IA",
      withoutAi: "Sem IA",
      executions: "execuções",
      noPie: "Nenhum dado ainda. Gere documentação para ver o gráfico.",
      providers: "Execuções por tipo de provedor (IA)",
      noProviders: "Nenhum tipo de provedor usado ainda. Use IA em uma geração para ver o gráfico.",
      projects: "Projetos",
      byDay: "Execuções por dia (últimos 31 dias)",
      noByDay: "Nenhum dado por dia ainda.",
      recent: "Últimas gerações",
      file: "Arquivo",
      dateTime: "Data e hora",
      documents: "Documentos",
      provider: "Provedor",
      dateLabel: "Data: ",
      noAiProvider: "Sem IA",
    },
    en: {
      title: "Welcome to Power BI Doc Facil",
      subtitle: "Generate technical documentation and diagrams for your Power BI models in just a few clicks, with AI-generated descriptions and support for multiple providers.",
      loadError: "Could not load metrics",
      kpis: [
        ["Runs", "times you generated documentation", metrics.totalProjects],
        ["Documents", ".pbix files documented", metrics.totalDatasets],
        ["Documented tables", "total across extracted models", metrics.totalTables],
        ["Documented columns", "columns from extracted models", metrics.totalColumns],
        ["Documented measures", "DAX measures from models", metrics.totalMeasures],
        ["Relationships", "between documented tables", metrics.totalRelationships],
      ],
      withAiVsWithout: "With AI vs Without AI",
      withAi: "With AI",
      withoutAi: "Without AI",
      executions: "runs",
      noPie: "No data yet. Generate documentation to see the chart.",
      providers: "Runs by provider type (AI)",
      noProviders: "No provider type used yet. Use AI in a run to see the chart.",
      projects: "Projects",
      byDay: "Runs per day (last 31 days)",
      noByDay: "No daily data yet.",
      recent: "Recent generations",
      file: "File",
      dateTime: "Date and time",
      documents: "Documents",
      provider: "Provider",
      dateLabel: "Date: ",
      noAiProvider: "No AI",
    },
    es: {
      title: "Bienvenido a Power BI Doc Facil",
      subtitle: "Genera documentación técnica y diagramas de tus modelos de Power BI en pocos clics, con descripciones generadas por IA y soporte para múltiples proveedores.",
      loadError: "No fue posible cargar las métricas",
      kpis: [
        ["Ejecuciones", "veces que generaste documentación", metrics.totalProjects],
        ["Documentaciones", "archivos .pbix documentados", metrics.totalDatasets],
        ["Tablas documentadas", "total en los modelos extraídos", metrics.totalTables],
        ["Columnas documentadas", "columnas de los modelos extraídos", metrics.totalColumns],
        ["Medidas documentadas", "medidas DAX de los modelos", metrics.totalMeasures],
        ["Relaciones", "entre tablas documentadas", metrics.totalRelationships],
      ],
      withAiVsWithout: "Con IA vs Sin IA",
      withAi: "Con IA",
      withoutAi: "Sin IA",
      executions: "ejecuciones",
      noPie: "Todavía no hay datos. Genera documentación para ver el gráfico.",
      providers: "Ejecuciones por tipo de proveedor (IA)",
      noProviders: "Todavía no se usó ningún tipo de proveedor. Usa IA en una ejecución para ver el gráfico.",
      projects: "Proyectos",
      byDay: "Ejecuciones por día (últimos 31 días)",
      noByDay: "Todavía no hay datos por día.",
      recent: "Últimas generaciones",
      file: "Archivo",
      dateTime: "Fecha y hora",
      documents: "Documentos",
      provider: "Proveedor",
      dateLabel: "Fecha: ",
      noAiProvider: "Sin IA",
    },
  }[language];

  useEffect(() => {
    if (useShowcaseMetrics) {
      setMetrics(mockData || showcaseMetrics);
      setLoading(false);
      setError(null);
      return;
    }

    if (location.pathname !== "/") return;
    let cancelled = false;
    setLoading(true);
    setError(null);
    apiFetch(`${API}/metrics`)
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(r.statusText))))
      .then((data) => {
        if (cancelled) return;
        setMetrics({
          totalProjects: data.totalProjects ?? 0,
          totalWithAi: data.totalWithAi ?? 0,
          totalWithoutAi: data.totalWithoutAi ?? 0,
          totalDatasets: data.totalDatasets ?? 0,
          totalTables: data.totalTables ?? 0,
          totalColumns: data.totalColumns ?? 0,
          totalMeasures: data.totalMeasures ?? 0,
          totalRelationships: data.totalRelationships ?? 0,
          providers: Array.isArray(data.providers) ? data.providers : [],
          byDay: Array.isArray(data.byDay) ? data.byDay : [],
          recentRuns: Array.isArray(data.recentRuns)
            ? data.recentRuns.map((run: any) => ({
                startedAt: run.startedAt ?? run.date ?? "",
                datasetsCount: run.datasetsCount ?? 0,
                providerTypeLabel: run.providerTypeLabel ?? copy.noAiProvider,
                fileLabel: run.fileLabel ?? "—",
              }))
            : [],
        });
      })
      .catch((e) => !cancelled && setError(e instanceof Error ? e.message : String(e)))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [location.pathname, copy.noAiProvider, mockData, useShowcaseMetrics]);

  const formatStartedAt = (iso: string) => {
    if (!iso) return "—";
    try {
      return new Intl.DateTimeFormat(language, { dateStyle: "short", timeStyle: "short" }).format(new Date(iso));
    } catch {
      return iso;
    }
  };

  return (
    <Page title={copy.title} subtitle={copy.subtitle}>
      <div className={styles.layout}>
        <section className={styles.dashboardSection}>
          <div className={styles.metricsColumn}>
            {error && <p className={styles.metricsError}>{copy.loadError}: {error}</p>}
            <div className={styles.kpiGrid}>
              {copy.kpis.map(([label, hint, value]) => (
                <Card key={label} className={styles.kpiCard}>
                  <p className={styles.kpiLabel}>{label}</p>
                  <p className={styles.kpiValue}>
                    {loading ? "—" : formatLocaleInteger(value as number, language)}
                  </p>
                  <p className={styles.kpiHint}>{hint}</p>
                </Card>
              ))}
            </div>

            <div className={styles.chartsRow}>
              <Card className={styles.chartCard}>
                <h2 className={styles.sectionTitle}>{copy.withAiVsWithout}</h2>
                <div className={styles.chartWrap}>
                  {metrics.totalProjects === 0 && !loading ? (
                    <div className={styles.chartEmpty}>{copy.noPie}</div>
                  ) : (
                    <ResponsiveContainer width="100%" height={220}>
                      <PieChart>
                        <Pie
                          data={[
                            { name: copy.withAi, value: metrics.totalWithAi, color: "var(--accent)" },
                            { name: copy.withoutAi, value: metrics.totalWithoutAi, color: "var(--fg-muted)" },
                          ].filter((item) => item.value > 0)}
                          dataKey="value"
                          nameKey="name"
                          innerRadius={50}
                          outerRadius={80}
                          label={renderPieLabel}
                        >
                          {[
                            { name: copy.withAi, value: metrics.totalWithAi, color: "var(--accent)" },
                            { name: copy.withoutAi, value: metrics.totalWithoutAi, color: "var(--fg-muted)" },
                          ].filter((item) => item.value > 0).map((entry) => <Cell key={entry.name} fill={entry.color} />)}
                        </Pie>
                        <Tooltip formatter={(value: number) => [value, copy.executions]} />
                        <Legend />
                      </PieChart>
                    </ResponsiveContainer>
                  )}
                </div>
              </Card>

              <Card className={styles.chartCard}>
                <h2 className={styles.sectionTitle}>{copy.providers}</h2>
                <div className={styles.chartWrap}>
                  {metrics.providers.length === 0 && !loading ? (
                    <div className={styles.chartEmpty}>{copy.noProviders}</div>
                  ) : (
                    <ResponsiveContainer width="100%" height={220}>
                      <BarChart
                        data={metrics.providers.map((item) => ({ name: item.provider, projetos: item.count }))}
                        margin={{ top: 24, right: 16, left: 0, bottom: 8 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" vertical={false} />
                        <XAxis
                          dataKey="name"
                          tick={{ fontSize: 11, fill: "var(--fg-tertiary)" }}
                          tickLine={false}
                          axisLine={{ stroke: "var(--border-subtle)" }}
                        />
                        <YAxis
                          tick={{ fontSize: 11, fill: "var(--fg-tertiary)" }}
                          tickLine={false}
                          axisLine={false}
                          width={28}
                          domain={[0, (dataMax: number) => dataMax + 1]}
                        />
                        <Tooltip formatter={(value: number) => [value, copy.projects]} />
                        <Bar
                          dataKey="projetos"
                          fill="var(--accent)"
                          radius={[4, 4, 0, 0]}
                          name={copy.projects}
                        >
                          <LabelList dataKey="projetos" content={renderBarLabel} />
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  )}
                </div>
              </Card>

              <Card className={styles.chartCard}>
                <h2 className={styles.sectionTitle}>{copy.byDay}</h2>
                <div className={styles.chartWrap}>
                  {metrics.byDay.length === 0 && !loading ? (
                    <div className={styles.chartEmpty}>{copy.noByDay}</div>
                  ) : (
                    <ResponsiveContainer width="100%" height={220}>
                      <LineChart
                        data={metrics.byDay.map((item) => ({
                          data: `${item.date.slice(8, 10)}/${item.date.slice(5, 7)}`,
                          projetos: item.total,
                        }))}
                        margin={{ top: 24, right: 16, left: 0, bottom: 8 }}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" vertical={false} />
                        <XAxis
                          dataKey="data"
                          tick={{ fontSize: 11, fill: "var(--fg-tertiary)" }}
                          tickLine={false}
                          axisLine={{ stroke: "var(--border-subtle)" }}
                        />
                        <YAxis
                          tick={{ fontSize: 11, fill: "var(--fg-tertiary)" }}
                          tickLine={false}
                          axisLine={false}
                          width={28}
                          domain={[0, (dataMax: number) => dataMax + 1]}
                        />
                        <Tooltip formatter={(value: number) => [value, copy.executions]} labelFormatter={(label) => `${copy.dateLabel}${label}`} />
                        <Line
                          type="monotone"
                          dataKey="projetos"
                          stroke="var(--accent)"
                          strokeWidth={2}
                          dot={{ fill: "var(--accent)", r: 4 }}
                          activeDot={{ r: 5 }}
                        >
                          <LabelList dataKey="projetos" content={renderLineLabel} />
                        </Line>
                      </LineChart>
                    </ResponsiveContainer>
                  )}
                </div>
              </Card>
            </div>

            {metrics.recentRuns.length > 0 && (
              <Card className={styles.recentCard}>
                <h2 className={styles.sectionTitle}>{copy.recent}</h2>
                <table className={styles.table}>
                  <thead>
                    <tr>
                      <th>{copy.dateTime}</th>
                      <th>{copy.file}</th>
                      <th className={styles.colNumber}>{copy.documents}</th>
                      <th>{copy.provider}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {metrics.recentRuns.map((run, index) => (
                      <tr key={`${run.startedAt}-${index}`}>
                        <td>{formatStartedAt(run.startedAt)}</td>
                        <td>{run.fileLabel}</td>
                        <td className={styles.colNumber}>{run.datasetsCount}</td>
                        <td>{run.providerTypeLabel}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </Card>
            )}
          </div>
        </section>
      </div>
    </Page>
  );
}
