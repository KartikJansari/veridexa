import React from 'react';
import { TrendingUp } from 'lucide-react';

interface ComplianceTrendChartProps {
  trend?: { date: string; score: number }[];
}

export function ComplianceTrendChart({ trend }: ComplianceTrendChartProps) {
  const points = trend || [];

  if (points.length === 0) {
    return (
      <div className="glass-card rounded-2xl p-6 flex flex-col justify-between">
        <div>
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-[#c6f99d] animate-pulse" />
            Compliance Posture Trend
          </h3>
          <p className="text-xs text-zinc-400 mt-0.5">
            Progressive trajectory across continuous automated document audits.
          </p>
        </div>
        <div className="py-16 text-center text-xs text-zinc-400">
          No audit history available yet. Execute compliance analysis to begin trend logging.
        </div>
      </div>
    );
  }

  // Dynamic trajectory calculation
  let deltaBadge = `${points[points.length - 1].score}% Baseline`;
  let deltaColor = 'text-zinc-300 bg-white/[0.06] border-white/15';

  if (points.length >= 2) {
    const diff = points[points.length - 1].score - points[0].score;
    if (diff > 0) {
      deltaBadge = `+${diff}% Improvement`;
      deltaColor = 'text-[#c6f99d] bg-[#c6f99d]/12 border-[#c6f99d]/30';
    } else if (diff < 0) {
      deltaBadge = `${diff}% Decline`;
      deltaColor = 'text-rose-400 bg-rose-950/40 border-rose-800/40';
    } else {
      deltaBadge = 'Stable Posture';
      deltaColor = 'text-[#c6f99d] bg-[#c6f99d]/10 border-[#c6f99d]/25';
    }
  }

  // SVG dimensions
  const width = 500;
  const height = 180;
  const paddingX = 40;
  const paddingY = 25;

  const maxScore = 100;
  const minScore = 0;

  const getX = (index: number) => {
    if (points.length <= 1) return width / 2;
    return paddingX + (index * (width - 2 * paddingX)) / (points.length - 1);
  };

  const getY = (score: number) => {
    return height - paddingY - ((score - minScore) / (maxScore - minScore)) * (height - 2 * paddingY);
  };

  const pathD = points.reduce((acc, point, i) => {
    const x = getX(i);
    const y = getY(point.score);
    return i === 0 ? `M ${x} ${y}` : `${acc} L ${x} ${y}`;
  }, '');

  const areaD = points.length > 1
    ? `${pathD} L ${getX(points.length - 1)} ${height - paddingY} L ${getX(0)} ${height - paddingY} Z`
    : '';

  return (
    <div className="glass-card rounded-2xl p-6 flex flex-col justify-between">
      <div className="flex items-center justify-between pb-2">
        <div>
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-[#c6f99d] animate-pulse" />
            Compliance Posture Trend
          </h3>
          <p className="text-xs text-zinc-400 mt-0.5">
            Progressive trajectory across continuous automated document audits.
          </p>
        </div>
        <span className={`text-xs font-bold border px-2 py-0.5 rounded ${deltaColor}`}>
          {deltaBadge}
        </span>
      </div>

      <div className="w-full mt-3">
        <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-44 overflow-visible">
          <defs>
            <linearGradient id="trendGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#c6f99d" stopOpacity="0.34" />
              <stop offset="100%" stopColor="#c6f99d" stopOpacity="0.0" />
            </linearGradient>
          </defs>

          {/* Grid lines */}
          {[0, 25, 50, 75, 100].map((level) => {
            const y = getY(level);
            return (
              <g key={level}>
                <line
                  x1={paddingX}
                  y1={y}
                  x2={width - paddingX}
                  y2={y}
                  stroke="#334155"
                  strokeDasharray="3 3"
                  strokeWidth="1"
                />
                <text
                  x={paddingX - 8}
                  y={y + 3}
                  textAnchor="end"
                  fontSize="9"
                  fill="#64748b"
                >
                  {level}%
                </text>
              </g>
            );
          })}

          {/* Gradient area */}
          <path d={areaD} fill="url(#trendGradient)" />

          {/* Base Trend line + continuous animated luminous mint flow overlay */}
          <path d={pathD} fill="none" stroke="#4ade80" strokeWidth="2.5" strokeLinecap="round" opacity="0.55" />
          <path d={pathD} fill="none" stroke="#c6f99d" strokeWidth="2.5" strokeLinecap="round" className="animate-svg-flow" />

          {/* Data points with continuous subtle pulse */}
          {points.map((p, i) => {
            const x = getX(i);
            const y = getY(p.score);
            return (
              <g key={i}>
                <circle cx={x} cy={y} r="7" fill="#c6f99d" opacity="0.22" className="animate-pulse" />
                <circle cx={x} cy={y} r="4" fill="#c6f99d" stroke="#080a08" strokeWidth="1.5" />
                <text
                  x={x}
                  y={height - 6}
                  textAnchor="middle"
                  fontSize="10"
                  fill="#94a3b8"
                >
                  {p.date}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
}
