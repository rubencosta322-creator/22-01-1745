import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import InteractiveChart from './InteractiveChart';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

/**
 * Interactive Exercise Screen - Compact Layout
 * Everything visible on one screen without scrolling
 */
const InteractiveExerciseScreen = ({ category, level, user, onBack, onComplete }) => {
  const [exercises, setExercises] = useState([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [selectedPrice, setSelectedPrice] = useState(null);
  const [drawnZone, setDrawnZone] = useState(null);
  const [showResult, setShowResult] = useState(false);
  const [result, setResult] = useState(null);
  const [sessionXP, setSessionXP] = useState(0);
  const [showHint, setShowHint] = useState(false);

  useEffect(() => {
    fetchExercises();
  }, [category, level, user]);

  const fetchExercises = async () => {
    try {
      const response = await axios.get(
        `${API}/interactive/exercises/${category.id}/level/${level.level}?user_id=${user.id}`
      );
      const exerciseList = response.data;
      const firstIncomplete = exerciseList.findIndex(ex => !ex.is_completed);
      setExercises(exerciseList);
      setCurrentIndex(firstIncomplete >= 0 ? firstIncomplete : 0);
    } catch (error) {
      console.error('Failed to load exercises:', error);
      toast.error('Failed to load exercises');
    } finally {
      setLoading(false);
    }
  };

  const currentExercise = exercises[currentIndex];
  const progress = ((currentIndex + 1) / exercises.length) * 100;
  
  const getDrawMode = () => {
    if (category.id === 'chart_fvg') return 'rectangle';
    if (category.id.startsWith('chart_')) return 'line';
    return 'none';
  };
  const drawModeType = getDrawMode();

  const handlePriceClick = (price) => {
    if (showResult || submitting) return;
    setSelectedPrice(price);
    setDrawnZone(null);
    setShowHint(false);
  };

  const handleZoneDrawn = (zone) => {
    if (showResult || submitting) return;
    setDrawnZone(zone);
    setSelectedPrice(null);
    setShowHint(false);
  };

  const handleLineDrawn = (line) => {
    if (showResult || submitting) return;
    setSelectedPrice(line.price);
    setDrawnZone(null);
    setShowHint(false);
  };

  const handleSubmit = async () => {
    if (drawModeType === 'rectangle' && !drawnZone) return;
    if (drawModeType === 'line' && selectedPrice === null) return;
    if (submitting) return;

    setSubmitting(true);
    try {
      const submitData = {
        user_id: user.id,
        exercise_id: currentExercise.id,
        clicked_time: currentExercise.candles[0]?.time
      };

      if (drawModeType === 'rectangle' && drawnZone) {
        submitData.zone_high = drawnZone.high;
        submitData.zone_low = drawnZone.low;
        submitData.clicked_price = (drawnZone.high + drawnZone.low) / 2;
      } else {
        submitData.clicked_price = selectedPrice;
      }

      const response = await axios.post(`${API}/interactive/exercises/submit`, submitData);
      setResult(response.data);
      setSessionXP(prev => prev + response.data.xp_gained);
      setShowResult(true);
    } catch (error) {
      console.error('Submit error:', error);
      toast.error('Failed to submit answer');
    } finally {
      setSubmitting(false);
    }
  };

  const handleNext = () => {
    if (currentIndex < exercises.length - 1) {
      setCurrentIndex(prev => prev + 1);
      setSelectedPrice(null);
      setDrawnZone(null);
      setShowResult(false);
      setResult(null);
      setShowHint(false);
    } else {
      onComplete(sessionXP);
    }
  };

  const handleRetry = () => {
    setSelectedPrice(null);
    setDrawnZone(null);
    setShowResult(false);
    setResult(null);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen bg-[#0A0A0A]">
        <div className="animate-spin rounded-full h-10 w-10 border-t-2 border-b-2 border-[#58CC02]"></div>
      </div>
    );
  }

  if (!currentExercise) {
    return (
      <div className="h-screen bg-[#0A0A0A] flex items-center justify-center">
        <div className="text-center">
          <p className="text-white mb-4">No exercises available</p>
          <button onClick={onBack} className="text-[#58CC02]">Go Back</button>
        </div>
      </div>
    );
  }

  const canSubmit = drawModeType === 'rectangle' ? drawnZone !== null : selectedPrice !== null;

  return (
    <div className="h-screen bg-[#0A0A0A] flex flex-col overflow-hidden" data-testid="interactive-exercise-screen">
      {/* Compact Header */}
      <div className="bg-[#1A1A1A] px-4 py-2 flex items-center gap-3">
        <button onClick={onBack} className="text-white hover:text-gray-300" data-testid="interactive-back-btn">
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
        <div className="flex-1">
          <div className="h-1.5 bg-[#2A2A2A] rounded-full overflow-hidden">
            <div className="h-full bg-[#58CC02] transition-all" style={{ width: `${progress}%` }} />
          </div>
        </div>
        <span className="text-white text-xs font-medium">{currentIndex + 1}/{exercises.length}</span>
        <span className="text-[#FF9600] text-xs font-medium">+{sessionXP} XP</span>
      </div>

      {/* Main Content - Flex grow to fill space */}
      <div className="flex-1 flex flex-col p-3 gap-2 min-h-0">
        {/* Title & Instruction - Compact */}
        <div className="flex items-start justify-between gap-2">
          <div className="flex-1 min-w-0">
            <h2 className="text-base font-bold text-white truncate">{currentExercise.title}</h2>
            <p className="text-gray-400 text-xs">{currentExercise.instruction}</p>
          </div>
          {/* Hint button */}
          {currentExercise.hints?.length > 0 && !showResult && (
            <button
              onClick={() => setShowHint(!showHint)}
              className="text-[#58CC02] text-xs flex items-center gap-1 hover:underline shrink-0"
            >
              💡 {showHint ? 'Hide' : 'Hint'}
            </button>
          )}
        </div>

        {/* Hint Panel - Collapsible */}
        {showHint && (
          <div className="p-2 bg-[#1A1A1A] rounded-lg border border-[#58CC02]/30 text-xs text-gray-300">
            {currentExercise.hints.map((hint, idx) => (
              <div key={idx} className="flex items-start gap-1">
                <span className="text-[#58CC02]">•</span>
                <span>{hint}</span>
              </div>
            ))}
          </div>
        )}

        {/* Chart - Takes remaining space */}
        <div className="flex-1 min-h-0 rounded-lg overflow-hidden border border-[#2A2A2A]">
          <InteractiveChart
            candles={currentExercise.candles}
            onPriceClick={handlePriceClick}
            onZoneDrawn={handleZoneDrawn}
            onLineDrawn={handleLineDrawn}
            correctAnswer={currentExercise.correct_answer}
            showAnswer={showResult}
            targetPart={currentExercise.target_part}
            drawMode={drawModeType}
            height={280}
          />
        </div>

        {/* Result or Selection Display - Compact */}
        {showResult && result ? (
          <div className={`p-3 rounded-lg ${result.is_correct ? 'bg-[#2D5016] border border-[#58CC02]' : 'bg-[#4B1A1A] border border-[#FF4B4B]'}`}>
            <div className="flex items-center gap-2 mb-2">
              {result.is_correct ? (
                <div className="flex items-center gap-2">
                  <div className="w-6 h-6 bg-[#58CC02] rounded-full flex items-center justify-center">
                    <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                  </div>
                  <span className="text-white font-bold">Correct!</span>
                  {result.xp_gained > 0 && <span className="text-[#FF9600] text-sm">+{result.xp_gained} XP</span>}
                </div>
              ) : (
                <div className="flex items-center gap-2">
                  <div className="w-6 h-6 bg-[#FF4B4B] rounded-full flex items-center justify-center">
                    <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </div>
                  <span className="text-white font-bold">Not Quite!</span>
                </div>
              )}
            </div>
            <div className="flex gap-4 text-xs">
              <div>
                <span className="text-gray-400">You: </span>
                <span className="text-white font-medium">
                  {drawnZone ? `$${drawnZone.low.toFixed(2)}-$${drawnZone.high.toFixed(2)}` : `$${result.clicked_price?.toFixed(2)}`}
                </span>
              </div>
              <div>
                <span className="text-gray-400">Correct: </span>
                <span className="text-[#58CC02] font-medium">
                  {currentExercise.correct_answer.price_high 
                    ? `$${currentExercise.correct_answer.price_low?.toFixed(2)}-$${currentExercise.correct_answer.price_high?.toFixed(2)}`
                    : `$${result.correct_price?.toFixed(2)}`}
                </span>
              </div>
            </div>
          </div>
        ) : (
          /* Selection indicator */
          (selectedPrice !== null || drawnZone) && (
            <div className="flex items-center justify-between p-2 bg-[#2A2A2A] rounded-lg">
              <div className="flex items-center gap-2">
                <span className="text-gray-400 text-xs">Your answer:</span>
                <span className="text-white font-bold text-sm">
                  {drawnZone ? `$${drawnZone.low.toFixed(2)} - $${drawnZone.high.toFixed(2)}` : `$${selectedPrice?.toFixed(2)}`}
                </span>
              </div>
              <button
                onClick={() => { setSelectedPrice(null); setDrawnZone(null); }}
                className="text-gray-400 hover:text-white text-xs"
              >
                Redraw
              </button>
            </div>
          )
        )}

        {/* Action Button - Always at bottom */}
        {!showResult ? (
          <button
            onClick={handleSubmit}
            disabled={!canSubmit || submitting}
            className="w-full bg-[#58CC02] hover:bg-[#4CAF00] text-white font-bold py-3 rounded-xl disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            data-testid="submit-interactive-btn"
          >
            {submitting ? 'Checking...' : 'Check Answer'}
          </button>
        ) : (
          <div className="flex gap-2">
            {!result?.is_correct && (
              <button
                onClick={handleRetry}
                className="flex-1 bg-[#2A2A2A] hover:bg-[#3A3A3A] text-white font-bold py-3 rounded-xl"
                data-testid="retry-btn"
              >
                Try Again
              </button>
            )}
            <button
              onClick={handleNext}
              className="flex-1 bg-[#58CC02] hover:bg-[#4CAF00] text-white font-bold py-3 rounded-xl"
              data-testid="next-interactive-btn"
            >
              {currentIndex < exercises.length - 1 ? 'Continue' : 'Complete'}
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

export default InteractiveExerciseScreen;
