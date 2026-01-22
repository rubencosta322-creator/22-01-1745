import React, { useEffect, useRef, useState, useCallback } from 'react';
import { createChart, CandlestickSeries } from 'lightweight-charts';

/**
 * Interactive TradingView Chart Component
 * Allows users to click on chart to identify price levels, patterns, and zones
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
  const [clickedPrice, setClickedPrice] = useState(null);
  const [markers, setMarkers] = useState([]);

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
          top: 0.1,
          bottom: 0.1,
        },
      },
      timeScale: {
        borderColor: '#2A2A2A',
        timeVisible: false,
        secondsVisible: false,
        tickMarkFormatter: (time) => '',
      },
      localization: {
        locale: 'en-US',
        dateFormat: "yyyy-MM-dd",
      },
      handleScale: false,
      },
      handleScroll: false,
    });

    // Add candlestick series using v5 API
    const candlestickSeries = chart.addSeries(CandlestickSeries, {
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
    const x = event.clientX - rect.left;
    const y = event.clientY - rect.top;

    // Get price at click position
    const price = seriesRef.current.coordinateToPrice(y);
    const time = chartRef.current.timeScale().coordinateToTime(x);

    if (price !== null) {
      setClickedPrice(price);
      
      // Add marker at clicked position
      const newMarker = {
        time: time || candles[0]?.time,
        position: 'inBar',
        color: '#FBBF24',
        shape: 'circle',
        text: `$${price.toFixed(2)}`,
      };
      
      setMarkers([newMarker]);
      
      // Callback to parent
      if (onPriceClick) {
        onPriceClick(price, time);
      }
    }
  }, [candles, onPriceClick, showAnswer]);

  // Show correct answer marker
  useEffect(() => {
    if (!seriesRef.current || !showAnswer || !correctAnswer) return;

    const answerMarkers = [];
    
    // User's click marker (if exists)
    if (clickedPrice !== null) {
      answerMarkers.push({
        time: candles[0]?.time,
        position: 'inBar',
        color: '#FBBF24',
        shape: 'circle',
        text: `Your: $${clickedPrice.toFixed(2)}`,
      });
    }

    seriesRef.current.setMarkers(answerMarkers);

  }, [showAnswer, correctAnswer, clickedPrice, candles]);

  // Add price lines for OHLC visualization
  useEffect(() => {
    if (!seriesRef.current || !candles || candles.length === 0) return;

    // Clear existing price lines
    // Show reference lines when answer is shown
    if (showAnswer && candles.length === 1) {
      const candle = candles[0];
      
      // Add price lines for all OHLC values
      const lines = [
        { price: candle.open, color: '#3B82F6', title: 'Open', style: 2 },
        { price: candle.high, color: '#22C55E', title: 'High', style: 2 },
        { price: candle.low, color: '#EF4444', title: 'Low', style: 2 },
        { price: candle.close, color: '#A855F7', title: 'Close', style: 2 },
      ];

      lines.forEach(line => {
        seriesRef.current.createPriceLine({
          price: line.price,
          color: line.color,
          lineWidth: 2,
          lineStyle: line.style,
          axisLabelVisible: true,
          title: line.title,
        });
      });
    }
  }, [showAnswer, candles]);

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
          <div className="bg-black/60 px-4 py-2 rounded-lg">
            <p className="text-white text-sm">👆 Click on the chart to mark your answer</p>
          </div>
        </div>
      )}

      {/* Clicked price indicator */}
      {clickedPrice !== null && !showAnswer && (
        <div className="absolute top-2 right-2 bg-[#FBBF24] px-3 py-1 rounded-lg">
          <p className="text-black font-bold text-sm">Selected: ${clickedPrice.toFixed(2)}</p>
        </div>
      )}

      {/* Legend */}
      {showAnswer && candles.length === 1 && (
        <div className="absolute bottom-2 left-2 bg-black/80 px-3 py-2 rounded-lg">
          <div className="flex flex-wrap gap-3 text-xs">
            <span className="flex items-center gap-1">
              <span className="w-3 h-0.5 bg-blue-500"></span>
              <span className="text-blue-400">Open: ${candles[0].open.toFixed(2)}</span>
            </span>
            <span className="flex items-center gap-1">
              <span className="w-3 h-0.5 bg-green-500"></span>
              <span className="text-green-400">High: ${candles[0].high.toFixed(2)}</span>
            </span>
            <span className="flex items-center gap-1">
              <span className="w-3 h-0.5 bg-red-500"></span>
              <span className="text-red-400">Low: ${candles[0].low.toFixed(2)}</span>
            </span>
            <span className="flex items-center gap-1">
              <span className="w-3 h-0.5 bg-purple-500"></span>
              <span className="text-purple-400">Close: ${candles[0].close.toFixed(2)}</span>
            </span>
          </div>
        </div>
      )}
    </div>
  );
};

export default InteractiveChart;
