"use client";

import { useEffect, useRef } from "react";
import { createChart, IChartApi, ISeriesApi, CandlestickData, LineSeries, CandlestickSeries } from "lightweight-charts";

interface Triangle {
  h1_bar: number; h1_price: number;
  h2_bar: number; h2_price: number;
  l1_bar: number; l1_price: number;
  l2_bar: number; l2_price: number;
  pattern: string;
  apex_bar: number; apex_price: number;
}

interface BarData {
  time: number;
  open: number;
  high: number;
  low: number;
  close: number;
}

interface Props {
  bars: BarData[];
  triangles?: Triangle[];
  selectedTriangle?: number | null;
  height?: number;
}

export default function CandlestickChart({ bars, triangles = [], selectedTriangle = null, height = 500 }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);

  useEffect(() => {
    if (!containerRef.current || bars.length === 0) return;

    // Clean up previous chart
    if (chartRef.current) {
      chartRef.current.remove();
      chartRef.current = null;
    }

    const chart = createChart(containerRef.current, {
      width: containerRef.current.clientWidth,
      height,
      layout: { background: { color: "#0a0e17" }, textColor: "#d1d4dc" },
      grid: {
        vertLines: { color: "#1e222d" },
        horzLines: { color: "#1e222d" },
      },
      crosshair: { mode: 0 },
      timeScale: { timeVisible: true, secondsVisible: false },
    });
    chartRef.current = chart;

    const candleSeries = chart.addSeries(CandlestickSeries, {
      upColor: "#26a69a",
      downColor: "#ef5350",
      borderVisible: false,
      wickUpColor: "#26a69a",
      wickDownColor: "#ef5350",
    });

    const barData: CandlestickData[] = bars.map((b) => ({
      time: b.time as any,
      open: b.open,
      high: b.high,
      low: b.low,
      close: b.close,
    }));
    candleSeries.setData(barData);

    // Draw triangle overlays
    if (triangles.length > 0) {
      const triIdx = selectedTriangle !== null ? selectedTriangle : triangles.length - 1;
      const tri = triangles[triIdx];
      if (tri) {
        // Upper trendline (H1 -> H2 -> apex)
        const upperLine = chart.addSeries(LineSeries, {
          color: "#ef5350",
          lineWidth: 2,
          pointMarkersVisible: true,
        });
        const upperData = [
          { time: bars[tri.h1_bar]?.time as any, value: tri.h1_price },
          { time: bars[tri.h2_bar]?.time as any, value: tri.h2_price },
        ];
        if (upperData[0] && upperData[1]) upperLine.setData(upperData);

        // Lower trendline (L1 -> L2 -> apex)
        const lowerLine = chart.addSeries(LineSeries, {
          color: "#26a69a",
          lineWidth: 2,
          pointMarkersVisible: true,
        });
        const lowerData = [
          { time: bars[tri.l1_bar]?.time as any, value: tri.l1_price },
          { time: bars[tri.l2_bar]?.time as any, value: tri.l2_price },
        ];
        if (lowerData[0] && lowerData[1]) lowerLine.setData(lowerData);
      }
    }

    chart.timeScale().fitContent();

    const handleResize = () => {
      if (containerRef.current) {
        chart.applyOptions({ width: containerRef.current.clientWidth });
      }
    };
    window.addEventListener("resize", handleResize);

    return () => {
      window.removeEventListener("resize", handleResize);
      chart.remove();
      chartRef.current = null;
    };
  }, [bars, triangles, selectedTriangle, height]);

  return <div ref={containerRef} style={{ width: "100%", height }} />;
}
