import React, { useEffect, useRef, useState, useCallback } from 'react';
import { createChart } from 'lightweight-charts';

/**
 * Interactive TradingView Chart Component (v4 API)
 * Allows users to click on chart to identify price levels
 */
const InteractiveChart = ({ 
  candles, 
  onPriceClick, 
  correctAnswer,
  showAnswer,
  targetPart,
  height = 400 
}) => {
  const chartContainerRef = useRef(null);
  const chartRef = useRef(null);
  const seriesRef = useRef(null);
  const priceLinesRef = useRef([]);
  const [clickedPrice, setClickedPrice] = useState(null);

  // Initialize chart
  useEffect(() => {
    if (!chartContainerRef.current || !candles || candles.length === 0) return;

    // Clear previous chart
    if (chartRef.current) {
      chartRef.current.remove();
    }

    // Create new chart with dark theme
    const chart = createChart(chartContainerRef.current, {
      width: chartContainerRef.current.clientWidth,
      height: height,
      layout: {
        background: { type: 'solid', color: '#1A1A1A' },
        textColor: '#d1d5db',
      },
      grid: {
        vertLines: { color: '#2A2A2A' },
        horzLines: { color: '#2A2A2A' },
      },
      localization: {
        locale: 'en-US',
      },
      crosshair: {
        mode: 1,
        vertLine: {
          color: '#58CC02',
          width: 1,
          style: 2,
          labelVisible: false,
        },
        horzLine: {
          color: '#58CC02',
          width: 1,
          style: 2,
          labelBackgroundColor: '#58CC02',
        },
      },
      rightPriceScale: {
        borderColor: '#2A2A2A',
        scaleMargins: {
          top: 0.15,
          bottom: 0.15,
        },
      },
      timeScale: {
        borderColor: '#2A2A2A',
        visible: false,
      },
      handleScale: false,
      handleScroll: false,
    });

    // Add candlestick series using v4 API
    const candlestickSeries = chart.addCandlestickSeries({
      upColor: '#58CC02',
      downColor: '#FF4B4B',
      borderDownColor: '#FF4B4B',
      borderUpColor: '#58CC02',
      wickDownColor: '#FF4B4B',
      wickUpColor: '#58CC02',
    });

    // Set data
    candlestickSeries.setData(candles);

    // Fit content
    chart.timeScale().fitContent();

    // Store references
    chartRef.current = chart;
    seriesRef.current = candlestickSeries;
    priceLinesRef.current = [];

    // Handle resize
    const handleResize = () => {
      if (chartContainerRef.current && chartRef.current) {
        chartRef.current.applyOptions({
          width: chartContainerRef.current.clientWidth,
        });
      }
    };

    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      if (chartRef.current) {
        chartRef.current.remove();
        chartRef.current = null;
      }
    };
  }, [candles, height]);

  // Handle click on chart
  const handleChartClick = useCallback((event) => {
    if (!chartRef.current || !seriesRef.current || showAnswer) return;

    const rect = chartContainerRef.current.getBoundingClientRect();
    const y = event.clientY - rect.top;

    // Get price at click position
    const price = seriesRef.current.coordinateToPrice(y);

    if (price !== null) {
      setClickedPrice(price);
      
      // Remove old click line
      priceLinesRef.current.forEach(line => {
        try {
          seriesRef.current.removePriceLine(line);
        } catch (e) {}
      });
      priceLinesRef.current = [];

      // Add user's click as a price line
      const clickLine = seriesRef.current.createPriceLine({
        price: price,
        color: '#FBBF24',
        lineWidth: 2,
        lineStyle: 0,
        axisLabelVisible: true,
        title: 'Your Answer',
      });
      priceLinesRef.current.push(clickLine);
      
      // Callback to parent
      if (onPriceClick) {
        onPriceClick(price);
      }
    }
  }, [onPriceClick, showAnswer]);

  // Show correct answer when revealed
  useEffect(() => {
    if (!seriesRef.current || !showAnswer || !correctAnswer || !candles || candles.length === 0) return;

    const candle = candles[0];
    
    // Clear any existing price lines first
    priceLinesRef.current.forEach(line => {
      try {
        seriesRef.current.removePriceLine(line);
      } catch (e) {}
    });
    priceLinesRef.current = [];

    // Add OHLC reference lines
    const lines = [
      { price: candle.open, color: '#3B82F6', title: 'Open' },
      { price: candle.high, color: '#22C55E', title: 'High' },
      { price: candle.low, color: '#EF4444', title: 'Low' },
      { price: candle.close, color: '#A855F7', title: 'Close' },
    ];

    lines.forEach(lineConfig => {
      const line = seriesRef.current.createPriceLine({
        price: lineConfig.price,
        color: lineConfig.color,
        lineWidth: 1,
        lineStyle: 2,
        axisLabelVisible: true,
        title: lineConfig.title,
      });
      priceLinesRef.current.push(line);
    });

    // Add correct answer line (highlighted)
    if (correctAnswer.price) {
      const correctLine = seriesRef.current.createPriceLine({
        price: correctAnswer.price,
        color: '#58CC02',
        lineWidth: 3,
        lineStyle: 0,
        axisLabelVisible: true,
        title: 'CORRECT',
      });
      priceLinesRef.current.push(correctLine);
    }

    // Add user's answer line
    if (clickedPrice !== null) {
      const userLine = seriesRef.current.createPriceLine({
        price: clickedPrice,
        color: '#FBBF24',
        lineWidth: 2,
        lineStyle: 0,
        axisLabelVisible: true,
        title: 'Your Answer',
      });
      priceLinesRef.current.push(userLine);
    }

  }, [showAnswer, correctAnswer, clickedPrice, candles]);

  return (
    <div className="relative">
      <div
        ref={chartContainerRef}
        className="w-full rounded-xl overflow-hidden cursor-crosshair"
        onClick={handleChartClick}
        data-testid="interactive-chart"
      />
      
      {/* Click instruction overlay */}
      {!showAnswer && !clickedPrice && (
        <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
          <div className="bg-black/70 px-6 py-3 rounded-xl border border-[#58CC02]/30">
            <p className="text-white text-sm flex items-center gap-2">
              <span className="text-xl">👆</span>
              <span>Click on the chart to mark your answer</span>
            </p>
          </div>
        </div>
      )}

      {/* Selected price indicator */}
      {clickedPrice !== null && !showAnswer && (
        <div className="absolute top-2 right-2 bg-[#FBBF24] px-4 py-2 rounded-lg shadow-lg">
          <p className="text-black font-bold">Selected: ${clickedPrice.toFixed(2)}</p>
        </div>
      )}

      {/* Legend when showing answer */}
      {showAnswer && candles && candles.length === 1 && (
        <div className="absolute bottom-2 left-2 bg-black/90 px-4 py-3 rounded-lg border border-gray-700">
          <p className="text-xs text-gray-400 mb-2 font-semibold">PRICE LEVELS</p>
          <div className="grid grid-cols-2 gap-x-6 gap-y-1 text-xs">
            <span className="flex items-center gap-2">
              <span className="w-4 h-0.5 bg-blue-500"></span>
              <span className="text-blue-400">Open: ${candles[0].open.toFixed(2)}</span>
            </span>
            <span className="flex items-center gap-2">
              <span className="w-4 h-0.5 bg-green-500"></span>
              <span className="text-green-400">High: ${candles[0].high.toFixed(2)}</span>
            </span>
            <span className="flex items-center gap-2">
              <span className="w-4 h-0.5 bg-red-500"></span>
              <span className="text-red-400">Low: ${candles[0].low.toFixed(2)}</span>
            </span>
            <span className="flex items-center gap-2">
              <span className="w-4 h-0.5 bg-purple-500"></span>
              <span className="text-purple-400">Close: ${candles[0].close.toFixed(2)}</span>
            </span>
          </div>
        </div>
      )}
    </div>
  );
};

export default InteractiveChart;
