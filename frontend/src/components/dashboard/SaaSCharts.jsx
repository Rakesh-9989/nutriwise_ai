import React from "react";

export function RingGauge({
  value = 0,
  max = 100,
  size = 148,
  strokeWidth = 13,
  color = "#16a34a",
  trackColor = "#e2f5e9",
  centerTitle = "",
  centerSubtitle = "",
}) {
  const safeMax = Math.max(1, Number(max) || 1);
  const safeVal = Math.max(0, Number(value) || 0);
  const pct = Math.min(100, Math.round((safeVal / safeMax) * 100));
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference - (pct / 100) * circumference;

  return (
    <div className="saas-ring-wrap" style={{ width: size, height: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={trackColor}
          strokeWidth={strokeWidth}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth={strokeWidth}
          strokeDasharray={circumference}
          strokeDashoffset={dashOffset}
          strokeLinecap="round"
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
          style={{ transition: "stroke-dashoffset 0.55s ease" }}
        />
      </svg>
      <div className="saas-ring-center">
        <strong>{centerTitle || `${pct}%`}</strong>
        {centerSubtitle && <span>{centerSubtitle}</span>}
      </div>
    </div>
  );
}

export function BarTrendChart({
  data = [],
  valueKey = "value",
  goalValue = null,
  unit = "",
  barColor = "#16a34a",
  height = 190,
}) {
  const maxItemVal = Math.max(
    1,
    goalValue || 0,
    ...data.map((d) => Number(d[valueKey]) || 0)
  );
  const width = 560;
  const padX = 28;
  const padTop = 18;
  const padBottom = 32;
  const plotW = width - padX * 2;
  const plotH = height - padTop - padBottom;
  const slotW = data.length > 0 ? plotW / data.length : plotW;
  const barW = Math.min(34, Math.max(12, slotW * 0.54));

  const goalY =
    goalValue && goalValue > 0
      ? padTop + plotH - Math.min(1, goalValue / maxItemVal) * plotH
      : null;

  return (
    <div className="saas-svg-wrap">
      <svg viewBox={`0 0 ${width} ${height}`} className="saas-svg-chart" role="img" aria-label="Bar chart">
        {[0.25, 0.5, 0.75, 1].map((frac) => {
          const y = padTop + plotH * (1 - frac);
          return (
            <line
              key={frac}
              x1={padX}
              x2={width - padX}
              y1={y}
              y2={y}
              stroke="#e2e8f0"
              strokeDasharray="4 4"
            />
          );
        })}

        {goalY !== null && (
          <g>
            <line
              x1={padX}
              x2={width - padX}
              y1={goalY}
              y2={goalY}
              stroke="#0f766e"
              strokeWidth="1.5"
              strokeDasharray="6 4"
            />
            <text x={width - padX} y={Math.max(12, goalY - 5)} textAnchor="end" fontSize="10" fill="#0f766e" fontWeight="700">
              Goal: {goalValue} {unit}
            </text>
          </g>
        )}

        {data.map((d, idx) => {
          const val = Math.max(0, Number(d[valueKey]) || 0);
          const barH = Math.max(3, (val / maxItemVal) * plotH);
          const x = padX + idx * slotW + (slotW - barW) / 2;
          const y = padTop + plotH - barH;
          return (
            <g key={d.date || d.label || idx}>
              <rect
                x={x}
                y={y}
                width={barW}
                height={barH}
                rx="6"
                fill={barColor}
                opacity={val > 0 ? 0.92 : 0.25}
              />
              {val > 0 && data.length <= 10 && (
                <text
                  x={x + barW / 2}
                  y={Math.max(11, y - 5)}
                  textAnchor="middle"
                  fontSize="10"
                  fontWeight="700"
                  fill="#1e293b"
                >
                  {Math.round(val)}
                </text>
              )}
              <text
                x={x + barW / 2}
                y={height - 10}
                textAnchor="middle"
                fontSize="10.5"
                fill="#64748b"
              >
                {d.label}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}

export function DualLineAreaChart({
  data = [],
  primaryKey = "calories_in",
  secondaryKey = "calories_burned",
  primaryLabel = "Calories In",
  secondaryLabel = "Calories Burned",
  height = 220,
}) {
  const width = 620;
  const padX = 34;
  const padTop = 24;
  const padBottom = 34;
  const plotW = width - padX * 2;
  const plotH = height - padTop - padBottom;

  const allVals = data.flatMap((d) => [
    Number(d[primaryKey]) || 0,
    secondaryKey ? Number(d[secondaryKey]) || 0 : 0,
  ]);
  const maxVal = Math.max(100, ...allVals);

  const getPoints = (key) =>
    data.map((d, idx) => {
      const x =
        data.length > 1
          ? padX + (idx / (data.length - 1)) * plotW
          : padX + plotW / 2;
      const val = Math.max(0, Number(d[key]) || 0);
      const y = padTop + plotH - (val / maxVal) * plotH;
      return { x, y, val, label: d.label };
    });

  const p1 = getPoints(primaryKey);
  const p2 = secondaryKey ? getPoints(secondaryKey) : [];

  const linePath = (pts) =>
    pts.map((p, idx) => `${idx === 0 ? "M" : "L"}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");

  const areaPath = (pts) =>
    pts.length > 0
      ? `${linePath(pts)} L${pts[pts.length - 1].x.toFixed(1)},${padTop + plotH} L${pts[0].x.toFixed(1)},${padTop + plotH} Z`
      : "";

  const labelStep = data.length > 10 ? Math.ceil(data.length / 7) : 1;

  return (
    <div className="saas-svg-wrap">
      <div className="saas-chart-legend">
        <span>
          <i className="legend-dot legend-green" /> {primaryLabel}
        </span>
        {secondaryKey && (
          <span>
            <i className="legend-dot legend-teal" /> {secondaryLabel}
          </span>
        )}
      </div>
      <svg viewBox={`0 0 ${width} ${height}`} className="saas-svg-chart" role="img" aria-label="Trend line chart">
        <defs>
          <linearGradient id="nwGreenArea" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#16a34a" stopOpacity="0.26" />
            <stop offset="100%" stopColor="#16a34a" stopOpacity="0.02" />
          </linearGradient>
        </defs>
        {[0.25, 0.5, 0.75, 1].map((frac) => {
          const y = padTop + plotH * (1 - frac);
          return (
            <g key={frac}>
              <line x1={padX} x2={width - padX} y1={y} y2={y} stroke="#e2e8f0" strokeDasharray="4 4" />
              <text x={4} y={y + 4} fontSize="9.5" fill="#94a3b8">
                {Math.round(maxVal * frac)}
              </text>
            </g>
          );
        })}

        {p1.length > 0 && (
          <>
            <path d={areaPath(p1)} fill="url(#nwGreenArea)" />
            <path d={linePath(p1)} fill="none" stroke="#16a34a" strokeWidth="2.8" strokeLinecap="round" />
            {p1.map((pt, idx) => (
              <circle key={`p1-${idx}`} cx={pt.x} cy={pt.y} r="4" fill="#ffffff" stroke="#16a34a" strokeWidth="2.4" />
            ))}
          </>
        )}

        {p2.length > 0 && (
          <>
            <path d={linePath(p2)} fill="none" stroke="#0d9488" strokeWidth="2.4" strokeDasharray="5 4" />
            {p2.map((pt, idx) => (
              <circle key={`p2-${idx}`} cx={pt.x} cy={pt.y} r="3.5" fill="#0d9488" />
            ))}
          </>
        )}

        {p1.map((pt, idx) =>
          idx % labelStep === 0 || idx === p1.length - 1 ? (
            <text
              key={`lbl-${idx}`}
              x={pt.x}
              y={height - 10}
              textAnchor="middle"
              fontSize="10"
              fill="#64748b"
            >
              {pt.label}
            </text>
          ) : null
        )}
      </svg>
    </div>
  );
}

export function WeightTrendChart({ entries = [], targetWeight = null, height = 200 }) {
  const width = 560;
  const padX = 36;
  const padTop = 20;
  const padBottom = 32;
  const plotW = width - padX * 2;
  const plotH = height - padTop - padBottom;

  const vals = entries.map((e) => Number(e.weight_kg)).filter((v) => !Number.isNaN(v));
  if (targetWeight) vals.push(Number(targetWeight));
  const minW = vals.length ? Math.floor(Math.min(...vals) - 2) : 55;
  const maxW = vals.length ? Math.ceil(Math.max(...vals) + 2) : 80;
  const span = Math.max(4, maxW - minW);

  const yFor = (w) => padTop + plotH - ((w - minW) / span) * plotH;

  const pts = entries.map((e, idx) => {
    const x =
      entries.length > 1
        ? padX + (idx / (entries.length - 1)) * plotW
        : padX + plotW / 2;
    return {
      x,
      y: yFor(Number(e.weight_kg)),
      w: Number(e.weight_kg),
      label: (e.recorded_date || "").slice(5) || `#${idx + 1}`,
    };
  });

  const path = pts.map((p, idx) => `${idx === 0 ? "M" : "L"}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");

  return (
    <div className="saas-svg-wrap">
      <svg viewBox={`0 0 ${width} ${height}`} className="saas-svg-chart" role="img" aria-label="Weight trend chart">
        {[0, 0.5, 1].map((frac) => {
          const val = Math.round(minW + span * frac);
          const y = padTop + plotH * (1 - frac);
          return (
            <g key={frac}>
              <line x1={padX} x2={width - padX} y1={y} y2={y} stroke="#e2e8f0" strokeDasharray="4 4" />
              <text x={4} y={y + 4} fontSize="10" fill="#94a3b8">
                {val}kg
              </text>
            </g>
          );
        })}

        {targetWeight && (
          <g>
            <line
              x1={padX}
              x2={width - padX}
              y1={yFor(targetWeight)}
              y2={yFor(targetWeight)}
              stroke="#0f766e"
              strokeWidth="1.6"
              strokeDasharray="6 4"
            />
            <text x={width - padX} y={Math.max(12, yFor(targetWeight) - 5)} textAnchor="end" fontSize="10" fill="#0f766e" fontWeight="700">
              Target: {targetWeight} kg
            </text>
          </g>
        )}

        {pts.length > 0 && (
          <>
            <path d={path} fill="none" stroke="#16a34a" strokeWidth="3" strokeLinecap="round" />
            {pts.map((pt, idx) => (
              <g key={idx}>
                <circle cx={pt.x} cy={pt.y} r="4.5" fill="#ffffff" stroke="#16a34a" strokeWidth="2.5" />
                <text x={pt.x} y={pt.y - 9} textAnchor="middle" fontSize="10" fontWeight="700" fill="#166534">
                  {pt.w}
                </text>
                <text x={pt.x} y={height - 10} textAnchor="middle" fontSize="10" fill="#64748b">
                  {pt.label}
                </text>
              </g>
            ))}
          </>
        )}
      </svg>
    </div>
  );
}
