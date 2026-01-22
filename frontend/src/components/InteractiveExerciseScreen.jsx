import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { toast } from 'sonner';
import InteractiveChart from './InteractiveChart';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

/**
 * Interactive Exercise Screen
 * Hands-on chart-based learning for trading concepts
 */
const InteractiveExerciseScreen = ({ category, level, user, onBack, onComplete }) => {
  const [exercises, setExercises] = useState([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [selectedPrice, setSelectedPrice] = useState(null);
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
      
      // Find first incomplete exercise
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

  const handlePriceClick = (price, time) => {
    if (showResult || submitting) return;
    setSelectedPrice(price);
    setShowHint(false);
  };

  const handleSubmit = async () => {
    if (selectedPrice === null || submitting) return;

    setSubmitting(true);
    try {
      const response = await axios.post(`${API}/interactive/exercises/submit`, {
        user_id: user.id,
        exercise_id: currentExercise.id,
        clicked_price: selectedPrice,
        clicked_time: currentExercise.candles[0]?.time
      });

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
      setShowResult(false);
      setResult(null);
      setShowHint(false);
    } else {
      // Level complete
      onComplete(sessionXP);
    }
  };

  const handleRetry = () => {
    setSelectedPrice(null);
    setShowResult(false);
    setResult(null);
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen bg-[#0A0A0A]">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-[#58CC02] mx-auto mb-4"></div>
          <p className="text-gray-400">Loading interactive exercises...</p>
        </div>
      </div>
    );
  }

  if (!currentExercise) {
    return (
      <div className="min-h-screen bg-[#0A0A0A] flex items-center justify-center">
        <div className="text-center">
          <p className="text-white text-lg mb-4">No exercises available</p>
          <button onClick={onBack} className="text-[#58CC02]">Go Back</button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#0A0A0A]" data-testid="interactive-exercise-screen">
      {/* Header */}
      <div className="bg-[#1A1A1A] p-4 sticky top-0 z-10">
        <div className="flex items-center gap-4 mb-3">
          <button 
            onClick={onBack} 
            className="text-white hover:text-gray-300 transition-colors"
            data-testid="interactive-back-btn"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
          <div className="flex-1">
            <div className="h-2 bg-[#2A2A2A] rounded-full overflow-hidden">
              <div
                className="h-full bg-[#58CC02] transition-all duration-300"
                style={{ width: `${progress}%` }}
              />
            </div>
          </div>
          <span className="text-white text-sm font-medium">
            {currentIndex + 1}/{exercises.length}
          </span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-gray-400 text-sm">{category.name} • Level {level.level}</span>
          <span className="text-[#FF9600] text-sm font-medium">+{sessionXP} XP</span>
        </div>
      </div>

      {/* Exercise Content */}
      <div className="p-4">
        {/* Title & Instruction */}
        <div className="mb-4">
          <h2 className="text-xl font-bold text-white mb-2">{currentExercise.title}</h2>
          <p className="text-gray-300">{currentExercise.instruction}</p>
        </div>

        {/* Interactive Chart */}
        <div className="mb-4 rounded-xl overflow-hidden border-2 border-[#2A2A2A] hover:border-[#58CC02]/50 transition-colors">
          <InteractiveChart
            candles={currentExercise.candles}
            onPriceClick={handlePriceClick}
            correctAnswer={currentExercise.correct_answer}
            showAnswer={showResult}
            targetPart={currentExercise.target_part}
            height={350}
          />
        </div>

        {/* Hints Section */}
        {currentExercise.hints && currentExercise.hints.length > 0 && !showResult && (
          <div className="mb-4">
            <button
              onClick={() => setShowHint(!showHint)}
              className="text-[#58CC02] text-sm flex items-center gap-1 hover:underline"
              data-testid="show-hint-btn"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
              </svg>
              {showHint ? 'Hide Hint' : 'Need a Hint?'}
            </button>
            {showHint && (
              <div className="mt-2 p-3 bg-[#1A1A1A] rounded-lg border border-[#58CC02]/30">
                <ul className="text-sm text-gray-300 space-y-1">
                  {currentExercise.hints.map((hint, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <span className="text-[#58CC02]">💡</span>
                      {hint}
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}

        {/* Selected Price Display */}
        {selectedPrice !== null && !showResult && (
          <div className="mb-4 p-3 bg-[#2A2A2A] rounded-lg flex items-center justify-between">
            <div>
              <p className="text-gray-400 text-sm">Your Answer:</p>
              <p className="text-white text-xl font-bold">${selectedPrice.toFixed(2)}</p>
            </div>
            <button
              onClick={() => setSelectedPrice(null)}
              className="text-gray-400 hover:text-white text-sm"
            >
              Clear
            </button>
          </div>
        )}

        {/* Result Feedback */}
        {showResult && result && (
          <div className={`p-4 rounded-xl mb-4 ${result.is_correct ? 'bg-[#2D5016] border border-[#58CC02]' : 'bg-[#4B1A1A] border border-[#FF4B4B]'}`}>
            <div className="flex items-center gap-3 mb-3">
              {result.is_correct ? (
                <>
                  <div className="w-10 h-10 bg-[#58CC02] rounded-full flex items-center justify-center">
                    <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                  </div>
                  <div>
                    <p className="text-white font-bold text-lg">Correct!</p>
                    {result.accuracy && (
                      <p className="text-[#58CC02] text-sm">{result.accuracy}% accuracy</p>
                    )}
                  </div>
                </>
              ) : (
                <>
                  <div className="w-10 h-10 bg-[#FF4B4B] rounded-full flex items-center justify-center">
                    <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  </div>
                  <div>
                    <p className="text-white font-bold text-lg">Not Quite!</p>
                    <p className="text-gray-300 text-sm">Keep practicing!</p>
                  </div>
                </>
              )}
            </div>
            
            <p className="text-gray-200 mb-3">{result.feedback}</p>
            
            {/* Comparison */}
            <div className="grid grid-cols-2 gap-3 mb-3">
              <div className="bg-black/30 p-2 rounded">
                <p className="text-gray-400 text-xs">Your Answer</p>
                <p className="text-white font-bold">${result.clicked_price?.toFixed(2)}</p>
              </div>
              <div className="bg-black/30 p-2 rounded">
                <p className="text-gray-400 text-xs">Correct Answer</p>
                <p className="text-[#58CC02] font-bold">${result.correct_price?.toFixed(2)}</p>
              </div>
            </div>

            {/* Explanation */}
            <div className="bg-black/30 p-3 rounded">
              <p className="text-gray-400 text-xs mb-1">Explanation:</p>
              <p className="text-gray-200 text-sm">{result.explanation}</p>
            </div>

            {/* XP Gained */}
            {result.xp_gained > 0 && (
              <div className="mt-3 text-center">
                <span className="text-[#FF9600] font-bold text-lg">+{result.xp_gained} XP</span>
              </div>
            )}
          </div>
        )}

        {/* Action Buttons */}
        {!showResult ? (
          <button
            onClick={handleSubmit}
            disabled={selectedPrice === null || submitting}
            className="w-full bg-[#58CC02] hover:bg-[#4CAF00] text-white font-bold py-4 rounded-xl disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            data-testid="submit-interactive-btn"
          >
            {submitting ? (
              <span className="flex items-center justify-center gap-2">
                <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
                Checking...
              </span>
            ) : (
              'Check Answer'
            )}
          </button>
        ) : (
          <div className="flex gap-3">
            {!result?.is_correct && (
              <button
                onClick={handleRetry}
                className="flex-1 bg-[#2A2A2A] hover:bg-[#3A3A3A] text-white font-bold py-4 rounded-xl transition-colors"
                data-testid="retry-btn"
              >
                Try Again
              </button>
            )}
            <button
              onClick={handleNext}
              className="flex-1 bg-[#58CC02] hover:bg-[#4CAF00] text-white font-bold py-4 rounded-xl transition-colors"
              data-testid="next-interactive-btn"
            >
              {currentIndex < exercises.length - 1 ? 'Continue' : 'Complete Level'}
            </button>
          </div>
        )}
      </div>

      {/* Level Info Card */}
      <div className="p-4 pt-0">
        <div className="bg-[#1A1A1A] rounded-xl p-4">
          <h3 className="text-white font-semibold mb-2">Level {level.level} Skills</h3>
          <div className="text-sm text-gray-400">
            {level.level <= 3 && "🎯 Basic candle identification: Open, Close, High, Low"}
            {level.level >= 4 && level.level <= 6 && "📊 Multi-candle analysis & swing points"}
            {level.level >= 7 && level.level <= 8 && "📦 Order Blocks & Fair Value Gaps"}
            {level.level >= 9 && "🔥 Advanced: BOS, CHoCH, and pattern recognition"}
          </div>
        </div>
      </div>
    </div>
  );
};

export default InteractiveExerciseScreen;
