import React, { useState, useEffect, createContext, useContext } from 'react';
import "@/App.css";
import { BrowserRouter, Routes, Route, Navigate, useNavigate } from "react-router-dom";
import axios from "axios";
import { Toaster, toast } from 'sonner';
import InteractiveExerciseScreen from './components/InteractiveExerciseScreen';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Auth Context
const AuthContext = createContext(null);

const useAuth = () => useContext(AuthContext);

// ==================== HELPER FUNCTION FOR ERROR HANDLING ====================

const getErrorMessage = (error, fallbackMessage = 'An error occurred') => {
  if (!error?.response?.data) return fallbackMessage;
  
  const detail = error.response.data.detail;
  
  // If detail is a string, return it
  if (typeof detail === 'string') return detail;
  
  // If detail is an array (Pydantic validation errors), extract messages
  if (Array.isArray(detail)) {
    const messages = detail.map(err => {
      if (typeof err === 'string') return err;
      if (err.msg) return err.msg;
      return fallbackMessage;
    });
    return messages.join('. ');
  }
  
  // If detail is an object with a message
  if (detail?.msg) return detail.msg;
  if (detail?.message) return detail.message;
  
  return fallbackMessage;
};

// ==================== AUTH SCREENS ====================

const AuthScreen = ({ onLogin }) => {
  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [username, setUsername] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      if (isLogin) {
        const response = await axios.post(`${API}/auth/login`, { email, password });
        localStorage.setItem('tradelingo_user', JSON.stringify(response.data));
        onLogin(response.data);
        toast.success('Welcome back!');
      } else {
        const response = await axios.post(`${API}/auth/register`, { email, password, username });
        localStorage.setItem('tradelingo_user', JSON.stringify(response.data));
        onLogin(response.data);
        toast.success('Account created successfully!');
      }
    } catch (error) {
      toast.error(getErrorMessage(error, 'An error occurred'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0A0A0A] flex items-center justify-center p-4" data-testid="auth-screen">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-20 h-20 rounded-2xl bg-[#58CC02] mb-4">
            <svg className="w-12 h-12 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
            </svg>
          </div>
          <h1 className="text-3xl font-bold text-white">TradeLingo</h1>
          <p className="text-gray-400 mt-2">Master Smart Money Concepts</p>
        </div>

        {/* Auth Form */}
        <div className="bg-[#1A1A1A] rounded-2xl p-6">
          <div className="flex mb-6">
            <button
              onClick={() => setIsLogin(true)}
              className={`flex-1 py-2 text-center font-semibold rounded-lg transition-colors ${
                isLogin ? 'bg-[#58CC02] text-white' : 'text-gray-400 hover:text-white'
              }`}
              data-testid="login-tab"
            >
              Login
            </button>
            <button
              onClick={() => setIsLogin(false)}
              className={`flex-1 py-2 text-center font-semibold rounded-lg transition-colors ${
                !isLogin ? 'bg-[#58CC02] text-white' : 'text-gray-400 hover:text-white'
              }`}
              data-testid="register-tab"
            >
              Sign Up
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {!isLogin && (
              <div>
                <label className="block text-sm text-gray-400 mb-2">Username</label>
                <input
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  className="w-full bg-[#0A0A0A] border border-gray-700 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-[#58CC02]"
                  placeholder="Your username"
                  required={!isLogin}
                  data-testid="username-input"
                />
              </div>
            )}
            <div>
              <label className="block text-sm text-gray-400 mb-2">Email</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full bg-[#0A0A0A] border border-gray-700 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-[#58CC02]"
                placeholder="your@email.com"
                required
                data-testid="email-input"
              />
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-2">Password</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full bg-[#0A0A0A] border border-gray-700 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-[#58CC02]"
                placeholder="••••••••"
                required
                data-testid="password-input"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full bg-[#58CC02] hover:bg-[#4CAF00] text-white font-bold py-3 rounded-lg transition-colors disabled:opacity-50"
              data-testid="auth-submit-btn"
            >
              {loading ? 'Loading...' : isLogin ? 'Login' : 'Create Account'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};

// ==================== HOME / LEARNING PATH (NEW CURRICULUM) ====================

const HomeScreen = ({ user, onCategorySelect, onLegacyLessonSelect }) => {
  const [tiers, setTiers] = useState([]);
  const [progress, setProgress] = useState({});
  const [ads, setAds] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeView, setActiveView] = useState('curriculum'); // 'curriculum' or 'legacy'
  const [legacyLessons, setLegacyLessons] = useState([]);

  useEffect(() => {
    fetchData();
  }, [user]);

  const fetchData = async () => {
    try {
      const [tiersRes, progressRes, adsRes, legacyRes] = await Promise.all([
        axios.get(`${API}/curriculum/tiers`),
        axios.get(`${API}/curriculum/progress/${user.id}`),
        axios.get(`${API}/ads/propfirms`),
        axios.get(`${API}/lessons?user_id=${user.id}`)
      ]);
      setTiers(tiersRes.data);
      setProgress(progressRes.data);
      setAds(adsRes.data);
      setLegacyLessons(legacyRes.data);
    } catch (error) {
      toast.error('Failed to load curriculum');
    } finally {
      setLoading(false);
    }
  };

  const getCategoryProgress = (categoryId) => {
    const catProgress = progress[categoryId];
    if (!catProgress) return { completed: 0, total: 100, percentage: 0 };
    return {
      completed: catProgress.total_completed || 0,
      total: 100,
      percentage: catProgress.completion_percentage || 0
    };
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen bg-[#0A0A0A]">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-[#58CC02]"></div>
      </div>
    );
  }

  return (
    <div className="pb-24 bg-[#0A0A0A] min-h-screen" data-testid="home-screen">
      {/* Header */}
      <div className="bg-[#1A1A1A] p-4 flex items-center justify-between sticky top-0 z-10">
        <div>
          <h1 className="text-xl font-bold text-white">TradeLingo</h1>
          <p className="text-sm text-gray-400">{user.rank}</p>
        </div>
        <div className="flex items-center gap-3">
          <div className="bg-[#FF9600] px-3 py-1 rounded-full flex items-center gap-1">
            <svg className="w-4 h-4 text-white" fill="currentColor" viewBox="0 0 20 20">
              <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
            </svg>
            <span className="text-white font-bold text-sm" data-testid="xp-badge">{user.xp} XP</span>
          </div>
        </div>
      </div>

      {/* Course Categories */}
      <div className="px-4 py-4">
        {tiers.map((tier) => (
          <div key={tier.id} className="mb-6">
            {/* Tier Header */}
            <div className="flex items-center gap-2 mb-3">
              <span className={`text-xs font-bold px-2 py-1 rounded ${
                tier.id === 'beginner' ? 'bg-green-600 text-white' :
                tier.id === 'intermediate' ? 'bg-yellow-600 text-white' :
                'bg-red-600 text-white'
              }`}>
                {tier.name.toUpperCase()}
              </span>
            </div>

            {/* Category Cards */}
            <div className="space-y-3">
              {tier.categories.map((category) => {
                const catProgress = getCategoryProgress(category.id);
                const isStarted = catProgress.completed > 0;
                
                return (
                  <button
                    key={category.id}
                    onClick={() => onCategorySelect(category)}
                    className="w-full bg-[#1A1A1A] rounded-xl p-4 text-left hover:bg-[#252525] transition-all transform hover:scale-[1.02] border border-transparent hover:border-[#58CC02]/30"
                    data-testid={`category-${category.id}`}
                  >
                    <div className="flex items-start gap-4">
                      {/* Icon */}
                      <div 
                        className="w-14 h-14 rounded-xl flex items-center justify-center text-2xl"
                        style={{ backgroundColor: category.color + '20' }}
                      >
                        {category.icon}
                      </div>
                      
                      {/* Content */}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center justify-between">
                          <h3 className="text-white font-semibold">{category.name}</h3>
                          {isStarted && (
                            <span className="text-xs text-[#58CC02] font-medium">
                              {Math.round(catProgress.percentage)}%
                            </span>
                          )}
                        </div>
                        <p className="text-gray-400 text-sm mt-0.5 line-clamp-1">{category.description}</p>
                        
                        {/* Progress Bar */}
                        <div className="mt-2 h-1.5 bg-[#2A2A2A] rounded-full overflow-hidden">
                          <div 
                            className="h-full rounded-full transition-all duration-500"
                            style={{ 
                              width: `${catProgress.percentage}%`,
                              backgroundColor: category.color
                            }}
                          />
                        </div>
                        
                        {/* Stats */}
                        <div className="flex items-center gap-4 mt-2 text-xs text-gray-500">
                          <span>10 Levels</span>
                          <span>•</span>
                          <span>100 Exercises</span>
                          {isStarted && (
                            <>
                              <span>•</span>
                              <span className="text-[#58CC02]">{catProgress.completed} done</span>
                            </>
                          )}
                        </div>
                      </div>
                      
                      {/* Arrow */}
                      <svg className="w-5 h-5 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                      </svg>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        ))}
      </div>

      {/* Prop Firm Ads (Free users only) */}
      {user.subscription === 'free' && ads.length > 0 && (
        <div className="px-4 pb-6">
          <h3 className="text-white font-semibold mb-4">💰 Get Funded</h3>
          <div className="space-y-3">
            {ads.map(ad => (
              <a
                key={ad.id}
                href={ad.url}
                target="_blank"
                rel="noopener noreferrer"
                className="block bg-gradient-to-r from-[#1A1A1A] to-[#2A2A2A] p-4 rounded-xl border border-gray-700 hover:border-[#58CC02] transition-colors"
                data-testid={`ad-${ad.id}`}
              >
                <div className="flex items-center justify-between">
                  <div>
                    <h4 className="text-white font-medium">{ad.name}</h4>
                    <p className="text-sm text-gray-400">{ad.description}</p>
                    <p className="text-xs text-[#58CC02] mt-1">{ad.discount}</p>
                  </div>
                  <svg className="w-6 h-6 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                  </svg>
                </div>
              </a>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

// ==================== CATEGORY LEVELS SCREEN ====================

const CategoryLevelsScreen = ({ category, user, onBack, onLevelSelect }) => {
  const [levels, setLevels] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchLevels();
  }, [category, user]);

  const fetchLevels = async () => {
    try {
      const response = await axios.get(
        `${API}/curriculum/categories/${category.id}/levels?user_id=${user.id}`
      );
      setLevels(response.data);
    } catch (error) {
      toast.error('Failed to load levels');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-screen bg-[#0A0A0A]">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-[#58CC02]"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#0A0A0A]" data-testid="category-levels-screen">
      {/* Header */}
      <div className="bg-[#1A1A1A] p-4 sticky top-0 z-10">
        <div className="flex items-center gap-4">
          <button onClick={onBack} className="text-white" data-testid="levels-back-btn">
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
            </svg>
          </button>
          <div className="flex items-center gap-3">
            <span className="text-2xl">{category.icon}</span>
            <div>
              <h1 className="text-lg font-bold text-white">{category.name}</h1>
              <p className="text-xs text-gray-400">10 Levels • 100 Exercises</p>
            </div>
          </div>
        </div>
      </div>

      {/* Levels Grid */}
      <div className="p-4 pb-24">
        <div className="grid grid-cols-2 gap-3">
          {levels.map((level) => {
            const progressPercent = (level.completed_exercises / level.total_exercises) * 100;
            
            return (
              <button
                key={level.level}
                onClick={() => level.is_unlocked && onLevelSelect(level)}
                disabled={!level.is_unlocked}
                className={`relative p-4 rounded-xl text-left transition-all ${
                  level.is_unlocked
                    ? level.is_completed
                      ? 'bg-[#2D5016] border-2 border-[#58CC02]'
                      : 'bg-[#1A1A1A] hover:bg-[#252525] border-2 border-transparent hover:border-[#58CC02]/50'
                    : 'bg-[#1A1A1A] opacity-50 cursor-not-allowed'
                }`}
                data-testid={`level-${level.level}`}
              >
                {/* Completed Badge */}
                {level.is_completed && (
                  <div className="absolute -top-2 -right-2 w-6 h-6 bg-[#58CC02] rounded-full flex items-center justify-center">
                    <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                  </div>
                )}
                
                {/* Lock Icon */}
                {!level.is_unlocked && (
                  <div className="absolute top-2 right-2">
                    <svg className="w-5 h-5 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
                    </svg>
                  </div>
                )}

                <div className="text-3xl font-bold text-white mb-1">
                  {level.level}
                </div>
                <div className="text-xs text-gray-400 mb-2">
                  Level {level.level}
                </div>
                
                {/* Progress */}
                <div className="h-1 bg-[#2A2A2A] rounded-full overflow-hidden mb-1">
                  <div 
                    className="h-full bg-[#58CC02] transition-all"
                    style={{ width: `${progressPercent}%` }}
                  />
                </div>
                <div className="text-xs text-gray-500">
                  {level.completed_exercises}/{level.total_exercises}
                </div>
                
                <div className="mt-2 text-xs text-[#FF9600]">
                  +{level.xp_per_exercise} XP each
                </div>
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
};

// ==================== EXERCISE SCREEN ====================

const ExerciseScreen = ({ category, level, user, onBack, onComplete }) => {
  const [exercises, setExercises] = useState([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedAnswer, setSelectedAnswer] = useState(null);
  const [showResult, setShowResult] = useState(false);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [sessionXP, setSessionXP] = useState(0);

  useEffect(() => {
    fetchExercises();
  }, [category, level, user]);

  const fetchExercises = async () => {
    try {
      const response = await axios.get(
        `${API}/curriculum/categories/${category.id}/levels/${level.level}/exercises?user_id=${user.id}`
      );
      const exerciseList = response.data;
      const firstIncomplete = exerciseList.findIndex(ex => !ex.is_completed);
      setExercises(exerciseList);
      setCurrentIndex(firstIncomplete >= 0 ? firstIncomplete : 0);
    } catch (error) {
      toast.error('Failed to load exercises');
    } finally {
      setLoading(false);
    }
  };

  const currentExercise = exercises[currentIndex];
  const progress = ((currentIndex + 1) / exercises.length) * 100;

  const handleAnswerSelect = (index) => {
    if (showResult || submitting) return;
    setSelectedAnswer(index);
  };

  const handleSubmit = async () => {
    if (selectedAnswer === null || submitting) return;
    
    setSubmitting(true);
    const isCorrect = selectedAnswer === currentExercise.correct_answer;
    
    try {
      const response = await axios.post(`${API}/curriculum/exercises/complete`, {
        user_id: user.id,
        exercise_id: currentExercise.id,
        is_correct: isCorrect
      });
      
      setSessionXP(prev => prev + response.data.xp_gained);
      setShowResult(true);
    } catch (error) {
      toast.error('Failed to submit answer');
    } finally {
      setSubmitting(false);
    }
  };

  const handleNext = () => {
    if (currentIndex < exercises.length - 1) {
      setCurrentIndex(prev => prev + 1);
      setSelectedAnswer(null);
      setShowResult(false);
    } else {
      onComplete(sessionXP);
    }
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

  const isCorrect = selectedAnswer === currentExercise.correct_answer;

  return (
    <div className="h-screen bg-[#0A0A0A] flex flex-col overflow-hidden" data-testid="exercise-screen">
      {/* Compact Header */}
      <div className="bg-[#1A1A1A] px-4 py-2 flex items-center gap-3 shrink-0">
        <button onClick={onBack} className="text-white hover:text-gray-300" data-testid="exercise-back-btn">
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

      {/* Main Content - Vertical Stack Layout */}
      <div className="flex-1 flex flex-col p-3 gap-2 min-h-0 overflow-auto">
        {/* Image on TOP - Full width */}
        {currentExercise.image_url && (
          <div className="w-full rounded-lg overflow-hidden bg-[#1A1A1A] shrink-0">
            <img 
              src={currentExercise.image_url} 
              alt={currentExercise.title}
              className="w-full h-auto max-h-[180px] object-contain mx-auto"
            />
          </div>
        )}
        
        {/* Question */}
        <div className="bg-[#1A1A1A] rounded-lg p-3 shrink-0">
          <p className="text-white text-sm font-medium text-center">{currentExercise.question}</p>
        </div>
        
        {/* Options - Handle both text and image options */}
        {currentExercise.answer_type === 'image_choice' ? (
          /* IMAGE OPTIONS - 2x2 Grid of images */
          <div className="grid grid-cols-2 gap-2">
            {currentExercise.options?.map((imageUrl, index) => (
              <button
                key={index}
                onClick={() => handleAnswerSelect(index)}
                disabled={showResult}
                className={`relative rounded-lg overflow-hidden transition-all border-2 ${
                  showResult
                    ? index === currentExercise.correct_answer
                      ? 'border-[#58CC02] ring-2 ring-[#58CC02]'
                      : selectedAnswer === index
                      ? 'border-[#FF4B4B] ring-2 ring-[#FF4B4B]'
                      : 'border-[#2A2A2A]'
                    : selectedAnswer === index
                    ? 'border-[#58CC02] ring-2 ring-[#58CC02]'
                    : 'border-[#2A2A2A] hover:border-[#4A4A4A]'
                }`}
                data-testid={`image-option-${index}`}
              >
                <img 
                  src={imageUrl} 
                  alt={`Option ${String.fromCharCode(65 + index)}`}
                  className="w-full h-24 object-cover"
                />
                <span className={`absolute top-1 left-1 w-5 h-5 rounded-full flex items-center justify-center text-[10px] font-bold ${
                  showResult && index === currentExercise.correct_answer
                    ? 'bg-[#58CC02] text-white'
                    : showResult && selectedAnswer === index
                    ? 'bg-[#FF4B4B] text-white'
                    : selectedAnswer === index
                    ? 'bg-[#58CC02] text-white'
                    : 'bg-black/60 text-white'
                }`}>
                  {String.fromCharCode(65 + index)}
                </span>
                {showResult && index === currentExercise.correct_answer && (
                  <span className="absolute top-1 right-1 text-lg">✓</span>
                )}
                {showResult && selectedAnswer === index && index !== currentExercise.correct_answer && (
                  <span className="absolute top-1 right-1 text-lg">✗</span>
                )}
              </button>
            ))}
          </div>
        ) : (
          /* TEXT OPTIONS - Original 2x2 Grid */
          <div className="grid grid-cols-2 gap-2">
            {currentExercise.options?.map((option, index) => (
              <button
                key={index}
                onClick={() => handleAnswerSelect(index)}
                disabled={showResult}
                className={`p-2 rounded-lg text-left transition-all text-xs flex items-start gap-1.5 min-h-[50px] ${
                  showResult
                    ? index === currentExercise.correct_answer
                      ? 'bg-[#58CC02] text-white'
                      : selectedAnswer === index
                      ? 'bg-[#FF4B4B] text-white'
                      : 'bg-[#2A2A2A] text-gray-400'
                    : selectedAnswer === index
                    ? 'bg-[#58CC02] text-white'
                    : 'bg-[#2A2A2A] text-white hover:bg-[#3A3A3A]'
                }`}
                data-testid={`option-${index}`}
              >
                <span className="w-5 h-5 rounded-full bg-black/20 flex items-center justify-center text-[10px] font-bold shrink-0">
                  {String.fromCharCode(65 + index)}
                </span>
                <span className="line-clamp-3 leading-tight">{option}</span>
              </button>
            ))}
          </div>
        )}

        {/* Feedback - Compact */}
        {showResult && (
          <div className={`p-2 rounded-lg shrink-0 ${isCorrect ? 'bg-[#2D5016]' : 'bg-[#4B1A1A]'}`}>
            <div className="flex items-center gap-2">
              {isCorrect ? (
                <>
                  <span className="text-lg">🎯</span>
                  <span className="text-white font-bold text-xs">Correct!</span>
                </>
              ) : (
                <>
                  <span className="text-lg">😅</span>
                  <span className="text-white font-bold text-xs">Not quite!</span>
                </>
              )}
              <span className="text-gray-300 text-xs flex-1 truncate">
                {isCorrect ? currentExercise.feedback_correct : currentExercise.feedback_wrong}
              </span>
            </div>
          </div>
        )}

        {/* Action Button */}
        <div className="shrink-0">
          {!showResult ? (
            <button
              onClick={handleSubmit}
              disabled={selectedAnswer === null || submitting}
              className="w-full bg-[#58CC02] text-white font-bold py-3 rounded-xl disabled:opacity-50"
              data-testid="submit-answer-btn"
            >
              {submitting ? 'Checking...' : 'Check Answer'}
            </button>
          ) : (
            <button
              onClick={handleNext}
              className="w-full bg-[#58CC02] text-white font-bold py-3 rounded-xl"
              data-testid="next-exercise-btn"
            >
              {currentIndex < exercises.length - 1 ? 'Continue' : 'Complete Level'}
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

// ==================== LEVEL COMPLETE MODAL ====================

const LevelCompleteModal = ({ xpGained, onContinue }) => {
  return (
    <div className="fixed inset-0 bg-black/90 flex items-center justify-center z-50 p-4">
      <div className="bg-[#1A1A1A] rounded-2xl p-6 text-center max-w-sm w-full">
        <div className="text-6xl mb-4">🏆</div>
        <h2 className="text-2xl font-bold text-white mb-2">Level Complete!</h2>
        <p className="text-gray-400 mb-4">You've mastered this level</p>
        <div className="text-3xl font-bold text-[#FF9600] mb-6">+{xpGained} XP</div>
        <button
          onClick={onContinue}
          className="w-full bg-[#58CC02] text-white font-bold py-4 rounded-xl"
          data-testid="level-complete-continue"
        >
          Continue Learning
        </button>
      </div>
    </div>
  );
};

// ==================== LESSON DETAIL SCREEN (LEGACY) ====================

const LessonScreen = ({ lesson, user, onBack, onComplete }) => {
  const [showQuiz, setShowQuiz] = useState(false);
  const [selectedAnswer, setSelectedAnswer] = useState(null);
  const [showResult, setShowResult] = useState(false);
  const [isCorrect, setIsCorrect] = useState(false);
  const [showSuccess, setShowSuccess] = useState(false);
  const [xpGained, setXpGained] = useState(0);

  const handleAnswerSelect = (index) => {
    if (showResult) return;
    setSelectedAnswer(index);
    setIsCorrect(index === lesson.quiz.correct);
    setShowResult(true);
  };

  const handleComplete = async () => {
    try {
      const response = await axios.post(`${API}/lessons/${lesson.id}/complete`, {
        user_id: user.id
      });
      setXpGained(response.data.xp_gained);
      setShowSuccess(true);
    } catch (error) {
      toast.error('Failed to complete lesson');
    }
  };

  const handleContinue = () => {
    if (showSuccess) {
      onComplete();
    } else if (showResult && isCorrect) {
      handleComplete();
    } else if (showResult && !isCorrect) {
      setSelectedAnswer(null);
      setShowResult(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0A0A0A]" data-testid="lesson-screen">
      {/* Header */}
      <div className="bg-[#1A1A1A] p-4 flex items-center gap-4 sticky top-0 z-10">
        <button onClick={onBack} className="text-white" data-testid="lesson-back-btn">
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
        </button>
        <div className="flex-1">
          <div className="h-2 bg-gray-700 rounded-full overflow-hidden">
            <div
              className="h-full bg-[#58CC02] transition-all"
              style={{ width: showQuiz ? '100%' : '50%' }}
            />
          </div>
        </div>
        <span className="text-white font-medium">+{lesson.xp_reward} XP</span>
      </div>

      {/* Success Modal */}
      {showSuccess && (
        <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50 p-4">
          <div className="bg-[#1A1A1A] rounded-2xl p-6 text-center max-w-sm w-full">
            <div className="w-20 h-20 bg-[#58CC02] rounded-full flex items-center justify-center mx-auto mb-4">
              <svg className="w-12 h-12 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
            </div>
            <h2 className="text-2xl font-bold text-white mb-2">Lesson Complete!</h2>
            <div className="text-3xl font-bold text-[#FF9600] mb-4">+{xpGained} XP</div>
            <button
              onClick={handleContinue}
              className="w-full bg-[#58CC02] text-white font-bold py-3 rounded-lg"
              data-testid="continue-btn"
            >
              Continue
            </button>
          </div>
        </div>
      )}

      {/* Content */}
      <div className="p-4">
        {!showQuiz ? (
          /* Lesson Content */
          <div>
            <h1 className="text-2xl font-bold text-white mb-2">{lesson.title}</h1>
            <p className="text-gray-400 mb-6">{lesson.description}</p>
            <div className="bg-[#1A1A1A] rounded-xl p-4 mb-6">
              <div className="text-gray-300 whitespace-pre-line leading-relaxed">
                {lesson.content}
              </div>
            </div>
            <button
              onClick={() => setShowQuiz(true)}
              className="w-full bg-[#58CC02] text-white font-bold py-4 rounded-xl"
              data-testid="start-quiz-btn"
            >
              Take Quiz
            </button>
          </div>
        ) : (
          /* Quiz */
          <div>
            <h2 className="text-xl font-bold text-white mb-6">Quiz Time!</h2>
            <div className="bg-[#1A1A1A] rounded-xl p-4 mb-6">
              <p className="text-white text-lg mb-4">{lesson.quiz.question}</p>
              <div className="space-y-3">
                {lesson.quiz.options.map((option, index) => (
                  <button
                    key={index}
                    onClick={() => handleAnswerSelect(index)}
                    disabled={showResult}
                    className={`w-full p-4 rounded-xl text-left transition-all ${
                      selectedAnswer === index
                        ? showResult
                          ? isCorrect
                            ? 'bg-[#58CC02] text-white'
                            : 'bg-[#FF4B4B] text-white'
                          : 'bg-[#58CC02] text-white'
                        : showResult && index === lesson.quiz.correct
                        ? 'bg-[#58CC02] text-white'
                        : 'bg-[#2A2A2A] text-white hover:bg-[#3A3A3A]'
                    }`}
                    data-testid={`quiz-option-${index}`}
                  >
                    <div className="flex items-center gap-3">
                      <span className="w-8 h-8 rounded-full bg-black/20 flex items-center justify-center font-bold">
                        {String.fromCharCode(65 + index)}
                      </span>
                      <span>{option}</span>
                    </div>
                  </button>
                ))}
              </div>
            </div>

            {showResult && (
              <div className={`p-4 rounded-xl mb-4 ${isCorrect ? 'bg-[#2D5016]' : 'bg-[#4B1A1A]'}`}>
                <div className="flex items-center gap-2 mb-2">
                  {isCorrect ? (
                    <svg className="w-6 h-6 text-[#58CC02]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                    </svg>
                  ) : (
                    <svg className="w-6 h-6 text-[#FF4B4B]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                    </svg>
                  )}
                  <span className="text-white font-bold">{isCorrect ? 'Correct!' : 'Incorrect'}</span>
                </div>
                <p className="text-gray-300 text-sm">{lesson.quiz.explanation}</p>
              </div>
            )}

            {showResult && (
              <button
                onClick={handleContinue}
                className={`w-full font-bold py-4 rounded-xl ${
                  isCorrect ? 'bg-[#58CC02] text-white' : 'bg-gray-700 text-white'
                }`}
                data-testid="quiz-continue-btn"
              >
                {isCorrect ? 'Complete Lesson' : 'Try Again'}
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

// ==================== JOURNAL SCREEN ====================

const JournalScreen = ({ user }) => {
  const [entries, setEntries] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [showReflection, setShowReflection] = useState(false);
  const [newEntry, setNewEntry] = useState({
    win: true,
    confluences: [],
    description: '',
    photo: null,
    reflection_change: '',
    reflection_mistakes: '',
    reflection_proud: ''
  });
  const [newConfluence, setNewConfluence] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchEntries();
  }, [user]);

  const fetchEntries = async () => {
    try {
      const response = await axios.get(`${API}/journal/${user.id}`);
      setEntries(response.data);
    } catch (error) {
      toast.error('Failed to load journal');
    } finally {
      setLoading(false);
    }
  };

  const handlePhotoUpload = (e) => {
    const file = e.target.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onloadend = () => {
        setNewEntry({ ...newEntry, photo: reader.result });
      };
      reader.readAsDataURL(file);
    }
  };

  const addConfluence = () => {
    if (newConfluence.trim()) {
      setNewEntry({
        ...newEntry,
        confluences: [...newEntry.confluences, newConfluence.trim()]
      });
      setNewConfluence('');
    }
  };

  const removeConfluence = (index) => {
    setNewEntry({
      ...newEntry,
      confluences: newEntry.confluences.filter((_, i) => i !== index)
    });
  };

  const handleSaveTrade = () => {
    if (!newEntry.description.trim()) {
      toast.error('Please add a trade description');
      return;
    }
    setShowForm(false);
    setShowReflection(true);
  };

  const handleSaveEntry = async () => {
    try {
      await axios.post(`${API}/journal`, {
        user_id: user.id,
        ...newEntry
      });
      toast.success('Trade logged successfully!');
      setShowReflection(false);
      setNewEntry({
        win: true,
        confluences: [],
        description: '',
        photo: null,
        reflection_change: '',
        reflection_mistakes: '',
        reflection_proud: ''
      });
      fetchEntries();
    } catch (error) {
      toast.error('Failed to save entry');
    }
  };

  const handleDelete = async (entryId) => {
    try {
      await axios.delete(`${API}/journal/${entryId}`);
      toast.success('Entry deleted');
      fetchEntries();
    } catch (error) {
      toast.error('Failed to delete entry');
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-[#58CC02]"></div>
      </div>
    );
  }

  return (
    <div className="pb-24" data-testid="journal-screen">
      {/* Header */}
      <div className="bg-[#1A1A1A] p-4 sticky top-0 z-10">
        <h1 className="text-xl font-bold text-white">Trading Journal</h1>
        <p className="text-sm text-gray-400">Track your trades and reflections</p>
      </div>

      {/* Add Entry Button */}
      <div className="p-4">
        <button
          onClick={() => setShowForm(true)}
          className="w-full bg-[#58CC02] text-white font-bold py-4 rounded-xl flex items-center justify-center gap-2"
          data-testid="add-trade-btn"
        >
          <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
          Log New Trade
        </button>
      </div>

      {/* Trade Form Modal */}
      {showForm && (
        <div className="fixed inset-0 bg-black/90 z-50 overflow-y-auto">
          <div className="min-h-screen p-4">
            <div className="bg-[#1A1A1A] rounded-2xl p-4">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-xl font-bold text-white">New Trade Entry</h2>
                <button onClick={() => setShowForm(false)} className="text-gray-400">
                  <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>

              {/* Win/Loss Selection */}
              <div className="mb-6">
                <label className="block text-sm text-gray-400 mb-2">Result</label>
                <div className="flex gap-3">
                  <button
                    onClick={() => setNewEntry({ ...newEntry, win: true })}
                    className={`flex-1 py-3 rounded-xl font-bold transition-colors ${
                      newEntry.win ? 'bg-[#58CC02] text-white' : 'bg-[#2A2A2A] text-gray-400'
                    }`}
                    data-testid="win-btn"
                  >
                    ✅ WIN
                  </button>
                  <button
                    onClick={() => setNewEntry({ ...newEntry, win: false })}
                    className={`flex-1 py-3 rounded-xl font-bold transition-colors ${
                      !newEntry.win ? 'bg-[#FF4B4B] text-white' : 'bg-[#2A2A2A] text-gray-400'
                    }`}
                    data-testid="loss-btn"
                  >
                    ❌ LOSS
                  </button>
                </div>
              </div>

              {/* Confluences */}
              <div className="mb-6">
                <label className="block text-sm text-gray-400 mb-2">Confluences</label>
                <div className="flex gap-2 mb-2">
                  <input
                    type="text"
                    value={newConfluence}
                    onChange={(e) => setNewConfluence(e.target.value)}
                    placeholder="Add confluence..."
                    className="flex-1 bg-[#0A0A0A] border border-gray-700 rounded-lg px-4 py-2 text-white"
                    data-testid="confluence-input"
                  />
                  <button
                    onClick={addConfluence}
                    className="bg-[#58CC02] px-4 py-2 rounded-lg text-white font-bold"
                    data-testid="add-confluence-btn"
                  >
                    Add
                  </button>
                </div>
                <div className="flex flex-wrap gap-2">
                  {newEntry.confluences.map((conf, index) => (
                    <span key={index} className="bg-[#2A2A2A] px-3 py-1 rounded-full text-white text-sm flex items-center gap-2">
                      {conf}
                      <button onClick={() => removeConfluence(index)} className="text-gray-400 hover:text-white">
                        ×
                      </button>
                    </span>
                  ))}
                </div>
              </div>

              {/* Description */}
              <div className="mb-6">
                <label className="block text-sm text-gray-400 mb-2">Trade Description</label>
                <textarea
                  value={newEntry.description}
                  onChange={(e) => setNewEntry({ ...newEntry, description: e.target.value })}
                  placeholder="Describe your trade setup, entry, and exit..."
                  className="w-full bg-[#0A0A0A] border border-gray-700 rounded-lg px-4 py-3 text-white h-32 resize-none"
                  data-testid="description-input"
                />
              </div>

              {/* Photo Upload */}
              <div className="mb-6">
                <label className="block text-sm text-gray-400 mb-2">Trade Screenshot</label>
                <input
                  type="file"
                  accept="image/*"
                  onChange={handlePhotoUpload}
                  className="hidden"
                  id="photo-upload"
                />
                <label
                  htmlFor="photo-upload"
                  className="block w-full bg-[#0A0A0A] border border-dashed border-gray-700 rounded-lg p-4 text-center cursor-pointer hover:border-[#58CC02] transition-colors"
                >
                  {newEntry.photo ? (
                    <img src={newEntry.photo} alt="Trade" className="max-h-40 mx-auto rounded-lg" />
                  ) : (
                    <div className="text-gray-400">
                      <svg className="w-8 h-8 mx-auto mb-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
                      </svg>
                      <span>Upload Screenshot</span>
                    </div>
                  )}
                </label>
              </div>

              <button
                onClick={handleSaveTrade}
                className="w-full bg-[#58CC02] text-white font-bold py-4 rounded-xl"
                data-testid="save-trade-btn"
              >
                Continue to Reflection
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Reflection Modal */}
      {showReflection && (
        <div className="fixed inset-0 bg-black/90 z-50 overflow-y-auto">
          <div className="min-h-screen p-4">
            <div className="bg-[#1A1A1A] rounded-2xl p-4">
              <h2 className="text-xl font-bold text-white mb-6">Daily Reflection</h2>

              <div className="space-y-4">
                <div>
                  <label className="block text-sm text-gray-400 mb-2">What would you change today?</label>
                  <textarea
                    value={newEntry.reflection_change}
                    onChange={(e) => setNewEntry({ ...newEntry, reflection_change: e.target.value })}
                    className="w-full bg-[#0A0A0A] border border-gray-700 rounded-lg px-4 py-3 text-white h-24 resize-none"
                    data-testid="reflection-change-input"
                  />
                </div>

                <div>
                  <label className="block text-sm text-gray-400 mb-2">What mistakes did you make?</label>
                  <textarea
                    value={newEntry.reflection_mistakes}
                    onChange={(e) => setNewEntry({ ...newEntry, reflection_mistakes: e.target.value })}
                    className="w-full bg-[#0A0A0A] border border-gray-700 rounded-lg px-4 py-3 text-white h-24 resize-none"
                    data-testid="reflection-mistakes-input"
                  />
                </div>

                <div>
                  <label className="block text-sm text-gray-400 mb-2">What are you proud of?</label>
                  <textarea
                    value={newEntry.reflection_proud}
                    onChange={(e) => setNewEntry({ ...newEntry, reflection_proud: e.target.value })}
                    className="w-full bg-[#0A0A0A] border border-gray-700 rounded-lg px-4 py-3 text-white h-24 resize-none"
                    data-testid="reflection-proud-input"
                  />
                </div>
              </div>

              <button
                onClick={handleSaveEntry}
                className="w-full bg-[#58CC02] text-white font-bold py-4 rounded-xl mt-6"
                data-testid="save-reflection-btn"
              >
                Save Journal Entry
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Journal Entries */}
      <div className="px-4 space-y-4">
        {entries.length === 0 ? (
          <div className="text-center py-12">
            <div className="w-16 h-16 bg-[#1A1A1A] rounded-full flex items-center justify-center mx-auto mb-4">
              <svg className="w-8 h-8 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
              </svg>
            </div>
            <p className="text-gray-400">No trades logged yet</p>
            <p className="text-gray-500 text-sm">Start journaling to track your progress</p>
          </div>
        ) : (
          entries.map(entry => (
            <div key={entry.id} className="bg-[#1A1A1A] rounded-xl p-4" data-testid={`journal-entry-${entry.id}`}>
              {/* Header */}
              <div className="flex items-center justify-between mb-3">
                <span className={`px-3 py-1 rounded-full text-sm font-bold ${
                  entry.win ? 'bg-[#58CC02] text-white' : 'bg-[#FF4B4B] text-white'
                }`}>
                  {entry.win ? '✅ WIN' : '❌ LOSS'}
                </span>
                <span className="text-gray-400 text-sm">
                  {new Date(entry.created_at).toLocaleDateString()}
                </span>
              </div>

              {/* Photo */}
              {entry.photo && (
                <img src={entry.photo} alt="Trade" className="w-full h-40 object-cover rounded-lg mb-3" />
              )}

              {/* Description */}
              <p className="text-gray-300 mb-3">{entry.description}</p>

              {/* Confluences */}
              {entry.confluences && entry.confluences.length > 0 && (
                <div className="mb-3">
                  <p className="text-sm text-gray-400 mb-1">Confluences:</p>
                  <div className="flex flex-wrap gap-2">
                    {entry.confluences.map((conf, index) => (
                      <span key={index} className="bg-[#2A2A2A] px-2 py-1 rounded text-sm text-white flex items-center gap-1">
                        <svg className="w-3 h-3 text-[#58CC02]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                        </svg>
                        {conf}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Reflections */}
              {(entry.reflection_change || entry.reflection_mistakes || entry.reflection_proud) && (
                <div className="border-t border-gray-700 pt-3 mt-3 space-y-2">
                  {entry.reflection_change && (
                    <div>
                      <p className="text-xs text-gray-500">What I'd change:</p>
                      <p className="text-sm text-gray-300">{entry.reflection_change}</p>
                    </div>
                  )}
                  {entry.reflection_mistakes && (
                    <div>
                      <p className="text-xs text-gray-500">Mistakes:</p>
                      <p className="text-sm text-gray-300">{entry.reflection_mistakes}</p>
                    </div>
                  )}
                  {entry.reflection_proud && (
                    <div>
                      <p className="text-xs text-gray-500">Proud of:</p>
                      <p className="text-sm text-gray-300">{entry.reflection_proud}</p>
                    </div>
                  )}
                </div>
              )}

              {/* Delete Button */}
              <button
                onClick={() => handleDelete(entry.id)}
                className="mt-3 text-[#FF4B4B] text-sm hover:underline"
                data-testid={`delete-entry-${entry.id}`}
              >
                Delete Entry
              </button>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

// ==================== SECURITY TAB ====================

const SecurityTab = ({ user }) => {
  const [activeSection, setActiveSection] = useState('password');
  const [loading, setLoading] = useState(false);
  const [twoFAStatus, setTwoFAStatus] = useState({ is_enabled: false, has_backup_codes: false });
  const [sessions, setSessions] = useState([]);
  const [activityLog, setActivityLog] = useState([]);
  const [backupCodes, setBackupCodes] = useState([]);
  const [showBackupCodes, setShowBackupCodes] = useState(false);
  
  // Password change form
  const [passwordForm, setPasswordForm] = useState({
    current_password: '',
    new_password: '',
    confirm_password: ''
  });
  
  // 2FA form
  const [otpCode, setOtpCode] = useState('');
  const [pendingOtp, setPendingOtp] = useState(null);
  const [disablePassword, setDisablePassword] = useState('');

  useEffect(() => {
    fetchSecurityData();
  }, [user]);

  const fetchSecurityData = async () => {
    try {
      const [twoFARes, sessionsRes, activityRes] = await Promise.all([
        axios.get(`${API}/security/2fa/status/${user.id}`),
        axios.get(`${API}/security/sessions/${user.id}`),
        axios.get(`${API}/security/activity/${user.id}?limit=20`)
      ]);
      setTwoFAStatus(twoFARes.data);
      setSessions(sessionsRes.data);
      setActivityLog(activityRes.data);
    } catch (error) {
      console.error('Failed to fetch security data');
    }
  };

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    if (passwordForm.new_password !== passwordForm.confirm_password) {
      toast.error('New passwords do not match');
      return;
    }
    if (passwordForm.new_password.length < 8) {
      toast.error('Password must be at least 8 characters');
      return;
    }
    
    setLoading(true);
    try {
      await axios.post(`${API}/security/change-password`, {
        user_id: user.id,
        current_password: passwordForm.current_password,
        new_password: passwordForm.new_password,
        confirm_password: passwordForm.confirm_password
      });
      toast.success('Password changed successfully');
      setPasswordForm({ current_password: '', new_password: '', confirm_password: '' });
      fetchSecurityData();
    } catch (error) {
      toast.error(getErrorMessage(error, 'Failed to change password'));
    } finally {
      setLoading(false);
    }
  };

  const handleEnable2FA = async () => {
    setLoading(true);
    try {
      const response = await axios.post(`${API}/security/2fa/enable`, {
        user_id: user.id,
        email: user.email
      });
      setPendingOtp(response.data.otp_demo); // Demo only - remove in production
      toast.success('OTP sent to your email');
    } catch (error) {
      toast.error(getErrorMessage(error, 'Failed to initiate 2FA'));
    } finally {
      setLoading(false);
    }
  };

  const handleVerify2FA = async () => {
    setLoading(true);
    try {
      const response = await axios.post(`${API}/security/2fa/verify`, {
        user_id: user.id,
        otp_code: otpCode
      });
      setBackupCodes(response.data.backup_codes);
      setShowBackupCodes(true);
      setOtpCode('');
      setPendingOtp(null);
      fetchSecurityData();
      toast.success('2FA enabled successfully!');
    } catch (error) {
      toast.error(getErrorMessage(error, 'Invalid OTP'));
    } finally {
      setLoading(false);
    }
  };

  const handleDisable2FA = async () => {
    if (!disablePassword) {
      toast.error('Please enter your password');
      return;
    }
    setLoading(true);
    try {
      await axios.post(`${API}/security/2fa/disable`, {
        user_id: user.id,
        password: disablePassword
      });
      setDisablePassword('');
      fetchSecurityData();
      toast.success('2FA disabled');
    } catch (error) {
      toast.error(getErrorMessage(error, 'Failed to disable 2FA'));
    } finally {
      setLoading(false);
    }
  };

  const handleRegenerateBackupCodes = async () => {
    setLoading(true);
    try {
      const response = await axios.post(`${API}/security/2fa/regenerate-codes/${user.id}`);
      setBackupCodes(response.data.backup_codes);
      setShowBackupCodes(true);
      toast.success('Backup codes regenerated');
    } catch (error) {
      toast.error('Failed to regenerate codes');
    } finally {
      setLoading(false);
    }
  };

  const handleLogoutSession = async (sessionId) => {
    try {
      await axios.delete(`${API}/security/sessions/${sessionId}`);
      toast.success('Session terminated');
      fetchSecurityData();
    } catch (error) {
      toast.error('Failed to terminate session');
    }
  };

  const handleLogoutAll = async () => {
    setLoading(true);
    try {
      await axios.post(`${API}/security/sessions/logout-all/${user.id}`);
      toast.success('Logged out from all devices');
      fetchSecurityData();
    } catch (error) {
      toast.error('Failed to logout from all devices');
    } finally {
      setLoading(false);
    }
  };

  const formatDate = (dateString) => {
    const date = new Date(dateString);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  const getEventIcon = (eventType) => {
    switch (eventType) {
      case 'password_change':
        return '🔐';
      case 'login':
        return '🔑';
      case '2fa_enabled':
        return '✅';
      case '2fa_disabled':
        return '❌';
      case 'logout_all':
      case 'session_logout':
        return '🚪';
      default:
        return '📋';
    }
  };

  return (
    <div className="p-4 space-y-6" data-testid="security-tab">
      {/* Section Navigation */}
      <div className="flex gap-2 overflow-x-auto pb-2">
        {[
          { id: 'password', label: 'Password' },
          { id: '2fa', label: '2FA' },
          { id: 'sessions', label: 'Sessions' },
          { id: 'activity', label: 'Activity' }
        ].map(section => (
          <button
            key={section.id}
            onClick={() => setActiveSection(section.id)}
            className={`px-4 py-2 rounded-lg font-medium whitespace-nowrap transition-colors ${
              activeSection === section.id
                ? 'bg-[#58CC02] text-white'
                : 'bg-[#2A2A2A] text-gray-400 hover:text-white'
            }`}
            data-testid={`security-section-${section.id}`}
          >
            {section.label}
          </button>
        ))}
      </div>

      {/* Password Change Section */}
      {activeSection === 'password' && (
        <div className="bg-[#1A1A1A] rounded-xl p-4" data-testid="password-section">
          <h3 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
            <svg className="w-5 h-5 text-[#58CC02]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" />
            </svg>
            Change Password
          </h3>
          <form onSubmit={handlePasswordChange} className="space-y-4">
            <div>
              <label className="block text-sm text-gray-400 mb-2">Current Password</label>
              <input
                type="password"
                value={passwordForm.current_password}
                onChange={(e) => setPasswordForm({ ...passwordForm, current_password: e.target.value })}
                className="w-full bg-[#0A0A0A] border border-gray-700 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-[#58CC02]"
                required
                data-testid="current-password-input"
              />
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-2">New Password</label>
              <input
                type="password"
                value={passwordForm.new_password}
                onChange={(e) => setPasswordForm({ ...passwordForm, new_password: e.target.value })}
                className="w-full bg-[#0A0A0A] border border-gray-700 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-[#58CC02]"
                required
                minLength={8}
                data-testid="new-password-input"
              />
              <p className="text-xs text-gray-500 mt-1">Minimum 8 characters</p>
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-2">Confirm New Password</label>
              <input
                type="password"
                value={passwordForm.confirm_password}
                onChange={(e) => setPasswordForm({ ...passwordForm, confirm_password: e.target.value })}
                className="w-full bg-[#0A0A0A] border border-gray-700 rounded-lg px-4 py-3 text-white focus:outline-none focus:border-[#58CC02]"
                required
                data-testid="confirm-password-input"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full bg-[#58CC02] hover:bg-[#4CAF00] text-white font-bold py-3 rounded-lg transition-colors disabled:opacity-50"
              data-testid="change-password-btn"
            >
              {loading ? 'Changing...' : 'Change Password'}
            </button>
          </form>
        </div>
      )}

      {/* 2FA Section */}
      {activeSection === '2fa' && (
        <div className="bg-[#1A1A1A] rounded-xl p-4" data-testid="2fa-section">
          <h3 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
            <svg className="w-5 h-5 text-[#58CC02]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
            </svg>
            Two-Factor Authentication
          </h3>
          
          <div className="flex items-center justify-between mb-4 p-3 bg-[#0A0A0A] rounded-lg">
            <div>
              <p className="text-white font-medium">2FA Status</p>
              <p className="text-sm text-gray-400">Email-based one-time password</p>
            </div>
            <span className={`px-3 py-1 rounded-full text-sm font-bold ${
              twoFAStatus.is_enabled ? 'bg-[#58CC02] text-white' : 'bg-gray-700 text-gray-400'
            }`}>
              {twoFAStatus.is_enabled ? 'Enabled' : 'Disabled'}
            </span>
          </div>

          {!twoFAStatus.is_enabled ? (
            <div className="space-y-4">
              {!pendingOtp ? (
                <button
                  onClick={handleEnable2FA}
                  disabled={loading}
                  className="w-full bg-[#58CC02] hover:bg-[#4CAF00] text-white font-bold py-3 rounded-lg transition-colors disabled:opacity-50"
                  data-testid="enable-2fa-btn"
                >
                  {loading ? 'Sending OTP...' : 'Enable 2FA'}
                </button>
              ) : (
                <div className="space-y-4">
                  <div className="p-3 bg-[#2D5016] rounded-lg">
                    <p className="text-white text-sm">OTP sent to your email. Demo code: <span className="font-mono font-bold">{pendingOtp}</span></p>
                  </div>
                  <div>
                    <label className="block text-sm text-gray-400 mb-2">Enter OTP Code</label>
                    <input
                      type="text"
                      value={otpCode}
                      onChange={(e) => setOtpCode(e.target.value)}
                      placeholder="000000"
                      maxLength={6}
                      className="w-full bg-[#0A0A0A] border border-gray-700 rounded-lg px-4 py-3 text-white text-center text-xl tracking-widest font-mono focus:outline-none focus:border-[#58CC02]"
                      data-testid="otp-input"
                    />
                  </div>
                  <button
                    onClick={handleVerify2FA}
                    disabled={loading || otpCode.length !== 6}
                    className="w-full bg-[#58CC02] hover:bg-[#4CAF00] text-white font-bold py-3 rounded-lg transition-colors disabled:opacity-50"
                    data-testid="verify-otp-btn"
                  >
                    {loading ? 'Verifying...' : 'Verify & Enable'}
                  </button>
                </div>
              )}
            </div>
          ) : (
            <div className="space-y-4">
              <button
                onClick={handleRegenerateBackupCodes}
                disabled={loading}
                className="w-full bg-[#2A2A2A] hover:bg-[#3A3A3A] text-white font-bold py-3 rounded-lg transition-colors disabled:opacity-50"
                data-testid="regenerate-codes-btn"
              >
                Regenerate Backup Codes
              </button>
              
              <div className="border-t border-gray-700 pt-4">
                <label className="block text-sm text-gray-400 mb-2">Disable 2FA (requires password)</label>
                <div className="flex gap-2">
                  <input
                    type="password"
                    value={disablePassword}
                    onChange={(e) => setDisablePassword(e.target.value)}
                    placeholder="Enter password"
                    className="flex-1 bg-[#0A0A0A] border border-gray-700 rounded-lg px-4 py-2 text-white focus:outline-none focus:border-[#FF4B4B]"
                    data-testid="disable-2fa-password"
                  />
                  <button
                    onClick={handleDisable2FA}
                    disabled={loading}
                    className="bg-[#FF4B4B] hover:bg-[#E04343] text-white font-bold px-4 py-2 rounded-lg transition-colors disabled:opacity-50"
                    data-testid="disable-2fa-btn"
                  >
                    Disable
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Backup Codes Modal */}
          {showBackupCodes && (
            <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50 p-4">
              <div className="bg-[#1A1A1A] rounded-2xl p-6 max-w-sm w-full">
                <h3 className="text-xl font-bold text-white mb-4">🔐 Backup Codes</h3>
                <p className="text-gray-400 text-sm mb-4">
                  Save these codes in a safe place. Each code can only be used once to recover your account.
                </p>
                <div className="grid grid-cols-2 gap-2 mb-4">
                  {backupCodes.map((code, index) => (
                    <div key={index} className="bg-[#0A0A0A] p-2 rounded text-center font-mono text-white">
                      {code}
                    </div>
                  ))}
                </div>
                <button
                  onClick={() => setShowBackupCodes(false)}
                  className="w-full bg-[#58CC02] text-white font-bold py-3 rounded-lg"
                  data-testid="close-backup-codes-btn"
                >
                  I've Saved My Codes
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Sessions Section */}
      {activeSection === 'sessions' && (
        <div className="bg-[#1A1A1A] rounded-xl p-4" data-testid="sessions-section">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-bold text-white flex items-center gap-2">
              <svg className="w-5 h-5 text-[#58CC02]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
              </svg>
              Active Sessions
            </h3>
            {sessions.length > 0 && (
              <button
                onClick={handleLogoutAll}
                disabled={loading}
                className="text-[#FF4B4B] text-sm font-medium hover:underline disabled:opacity-50"
                data-testid="logout-all-btn"
              >
                Logout All
              </button>
            )}
          </div>

          {sessions.length === 0 ? (
            <p className="text-gray-400 text-center py-4">No active sessions</p>
          ) : (
            <div className="space-y-3">
              {sessions.map(session => (
                <div key={session.id} className="flex items-center justify-between p-3 bg-[#0A0A0A] rounded-lg">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-[#2A2A2A] rounded-lg flex items-center justify-center">
                      <svg className="w-5 h-5 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                      </svg>
                    </div>
                    <div>
                      <p className="text-white font-medium flex items-center gap-2">
                        {session.device_info}
                        {session.is_current && (
                          <span className="text-xs bg-[#58CC02] text-white px-2 py-0.5 rounded">Current</span>
                        )}
                      </p>
                      <p className="text-sm text-gray-400">{formatDate(session.last_active)}</p>
                    </div>
                  </div>
                  {!session.is_current && (
                    <button
                      onClick={() => handleLogoutSession(session.id)}
                      className="text-[#FF4B4B] text-sm font-medium hover:underline"
                      data-testid={`logout-session-${session.id}`}
                    >
                      Logout
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Activity Log Section */}
      {activeSection === 'activity' && (
        <div className="bg-[#1A1A1A] rounded-xl p-4" data-testid="activity-section">
          <h3 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
            <svg className="w-5 h-5 text-[#58CC02]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
            Security Activity
          </h3>

          {activityLog.length === 0 ? (
            <p className="text-gray-400 text-center py-4">No security activity yet</p>
          ) : (
            <div className="space-y-3">
              {activityLog.map(log => (
                <div key={log.id} className="flex items-start gap-3 p-3 bg-[#0A0A0A] rounded-lg">
                  <span className="text-xl">{getEventIcon(log.event_type)}</span>
                  <div className="flex-1">
                    <p className="text-white font-medium">{log.description}</p>
                    <p className="text-sm text-gray-400">{formatDate(log.created_at)}</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

// ==================== PROFILE SCREEN ====================

const ProfileScreen = ({ user, onLogout, onUserUpdate }) => {
  const [loading, setLoading] = useState(false);
  const [activeProfileTab, setActiveProfileTab] = useState('account');

  const handleUpgrade = async (plan) => {
    setLoading(true);
    try {
      await axios.post(`${API}/subscription/upgrade`, {
        user_id: user.id,
        plan
      });
      // Refresh user data
      const response = await axios.get(`${API}/users/${user.id}`);
      localStorage.setItem('tradelingo_user', JSON.stringify(response.data));
      onUserUpdate(response.data);
      toast.success(`Upgraded to ${plan}!`);
    } catch (error) {
      toast.error('Failed to upgrade');
    } finally {
      setLoading(false);
    }
  };

  const stats = [
    { label: 'Total XP', value: user.xp, color: '#FF9600' },
    { label: 'Level', value: user.level, color: '#58CC02' },
    { label: 'Lessons', value: user.completed_lessons?.length || 0, color: '#3B82F6' },
  ];

  const plans = [
    {
      id: 'free',
      name: 'Free',
      price: '$0',
      features: ['20 SMC Lessons', 'Basic Journal', 'Prop Firm Ads'],
      current: user.subscription === 'free'
    },
    {
      id: 'standard',
      name: 'Standard',
      price: '$9.99/mo',
      features: ['No Ads', 'Advanced Journal', 'Priority Support'],
      current: user.subscription === 'standard'
    },
    {
      id: 'pro',
      name: 'Pro',
      price: '$19.99/mo',
      features: ['Everything in Standard', 'AI Trading Tutor', 'Trade Simulator'],
      current: user.subscription === 'pro'
    }
  ];

  return (
    <div className="pb-24" data-testid="profile-screen">
      {/* Header */}
      <div className="bg-[#1A1A1A] p-6 text-center">
        <div className="w-20 h-20 bg-[#58CC02] rounded-full flex items-center justify-center mx-auto mb-3">
          <span className="text-3xl font-bold text-white">
            {user.username?.charAt(0).toUpperCase()}
          </span>
        </div>
        <h1 className="text-xl font-bold text-white">{user.username}</h1>
        <p className="text-gray-400">{user.email}</p>
        <div className="mt-2 inline-block bg-[#FF9600] px-3 py-1 rounded-full">
          <span className="text-white font-semibold text-sm">{user.rank}</span>
        </div>
      </div>

      {/* Profile Tabs */}
      <div className="flex border-b border-gray-800">
        <button
          onClick={() => setActiveProfileTab('account')}
          className={`flex-1 py-3 text-center font-medium transition-colors ${
            activeProfileTab === 'account'
              ? 'text-[#58CC02] border-b-2 border-[#58CC02]'
              : 'text-gray-400 hover:text-white'
          }`}
          data-testid="profile-tab-account"
        >
          Account
        </button>
        <button
          onClick={() => setActiveProfileTab('security')}
          className={`flex-1 py-3 text-center font-medium transition-colors ${
            activeProfileTab === 'security'
              ? 'text-[#58CC02] border-b-2 border-[#58CC02]'
              : 'text-gray-400 hover:text-white'
          }`}
          data-testid="profile-tab-security"
        >
          Security
        </button>
      </div>

      {/* Account Tab Content */}
      {activeProfileTab === 'account' && (
        <>
          {/* Stats */}
          <div className="p-4">
            <div className="grid grid-cols-3 gap-3">
              {stats.map(stat => (
                <div key={stat.label} className="bg-[#1A1A1A] p-4 rounded-xl text-center">
                  <div className="text-2xl font-bold" style={{ color: stat.color }}>
                    {stat.value}
                  </div>
                  <div className="text-sm text-gray-400">{stat.label}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Subscription Plans */}
          <div className="p-4">
            <h2 className="text-lg font-bold text-white mb-4">Subscription Plans</h2>
            <div className="space-y-3">
              {plans.map(plan => (
                <div
                  key={plan.id}
                  className={`bg-[#1A1A1A] p-4 rounded-xl border-2 ${
                    plan.current ? 'border-[#58CC02]' : 'border-transparent'
                  }`}
                >
                  <div className="flex items-center justify-between mb-2">
                    <div>
                      <h3 className="text-white font-bold">{plan.name}</h3>
                      <p className="text-[#58CC02] font-semibold">{plan.price}</p>
                    </div>
                    {plan.current ? (
                      <span className="bg-[#58CC02] text-white px-3 py-1 rounded-full text-sm font-bold">
                        Current
                      </span>
                    ) : plan.id !== 'free' ? (
                      <button
                        onClick={() => handleUpgrade(plan.id)}
                        disabled={loading}
                        className="bg-[#58CC02] text-white px-4 py-2 rounded-lg font-bold hover:bg-[#4CAF00] disabled:opacity-50"
                        data-testid={`upgrade-${plan.id}-btn`}
                      >
                        Upgrade
                      </button>
                    ) : null}
                  </div>
                  <ul className="space-y-1">
                    {plan.features.map((feature, index) => (
                      <li key={index} className="text-gray-400 text-sm flex items-center gap-2">
                        <svg className="w-4 h-4 text-[#58CC02]" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                        </svg>
                        {feature}
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </div>

          {/* Logout */}
          <div className="p-4">
            <button
              onClick={onLogout}
              className="w-full bg-[#FF4B4B] text-white font-bold py-3 rounded-xl"
              data-testid="logout-btn"
            >
              Logout
            </button>
          </div>
        </>
      )}

      {/* Security Tab Content */}
      {activeProfileTab === 'security' && (
        <SecurityTab user={user} />
      )}
    </div>
  );
};

// ==================== BOTTOM NAVIGATION ====================

const BottomNav = ({ activeTab, setActiveTab }) => {
  const tabs = [
    { id: 'home', label: 'Learn', icon: (
      <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
      </svg>
    )},
    { id: 'journal', label: 'Journal', icon: (
      <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
      </svg>
    )},
    { id: 'profile', label: 'Profile', icon: (
      <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
      </svg>
    )}
  ];

  return (
    <div className="fixed bottom-0 left-0 right-0 bg-[#1A1A1A] border-t border-gray-800 px-4 py-2 z-40">
      <div className="flex justify-around">
        {tabs.map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`flex flex-col items-center py-2 px-4 rounded-lg transition-colors ${
              activeTab === tab.id ? 'text-[#58CC02]' : 'text-gray-500 hover:text-gray-300'
            }`}
            data-testid={`nav-${tab.id}`}
          >
            {tab.icon}
            <span className="text-xs mt-1 font-medium">{tab.label}</span>
          </button>
        ))}
      </div>
    </div>
  );
};

// ==================== MAIN APP ====================

const MainApp = ({ user: initialUser, onLogout }) => {
  const [user, setUser] = useState(initialUser);
  const [activeTab, setActiveTab] = useState('home');
  const [selectedCategory, setSelectedCategory] = useState(null);
  const [selectedLevel, setSelectedLevel] = useState(null);
  const [showLevelComplete, setShowLevelComplete] = useState(false);
  const [levelXP, setLevelXP] = useState(0);

  const refreshUser = async () => {
    try {
      const response = await axios.get(`${API}/users/${user.id}`);
      localStorage.setItem('tradelingo_user', JSON.stringify(response.data));
      setUser(response.data);
    } catch (error) {
      console.error('Failed to refresh user');
    }
  };

  const handleCategorySelect = (category) => {
    setSelectedCategory(category);
    setSelectedLevel(null);
  };

  const handleLevelSelect = (level) => {
    setSelectedLevel(level);
  };

  const handleExerciseComplete = (xpGained) => {
    setLevelXP(xpGained);
    setShowLevelComplete(true);
    refreshUser();
  };

  const handleLevelCompleteClose = () => {
    setShowLevelComplete(false);
    setSelectedLevel(null);
    setLevelXP(0);
  };

  const handleBackToHome = () => {
    setSelectedCategory(null);
    setSelectedLevel(null);
  };

  const handleBackToCategory = () => {
    setSelectedLevel(null);
  };

  // Level Complete Modal
  if (showLevelComplete) {
    return (
      <LevelCompleteModal 
        xpGained={levelXP} 
        onContinue={handleLevelCompleteClose}
      />
    );
  }

  // Exercise Screen - Use Interactive for all chart_ categories
  if (selectedCategory && selectedLevel) {
    if (selectedCategory.id.startsWith('chart_')) {
      return (
        <InteractiveExerciseScreen
          category={selectedCategory}
          level={selectedLevel}
          user={user}
          onBack={handleBackToCategory}
          onComplete={handleExerciseComplete}
        />
      );
    }
    return (
      <ExerciseScreen
        category={selectedCategory}
        level={selectedLevel}
        user={user}
        onBack={handleBackToCategory}
        onComplete={handleExerciseComplete}
      />
    );
  }

  // Category Levels Screen
  if (selectedCategory) {
    return (
      <CategoryLevelsScreen
        category={selectedCategory}
        user={user}
        onBack={handleBackToHome}
        onLevelSelect={handleLevelSelect}
      />
    );
  }

  return (
    <div className="min-h-screen bg-[#0A0A0A]" data-testid="main-app">
      <div className="max-w-lg mx-auto">
        {activeTab === 'home' && (
          <HomeScreen 
            user={user} 
            onCategorySelect={handleCategorySelect}
          />
        )}
        {activeTab === 'journal' && <JournalScreen user={user} />}
        {activeTab === 'profile' && (
          <ProfileScreen
            user={user}
            onLogout={onLogout}
            onUserUpdate={setUser}
          />
        )}
        <BottomNav activeTab={activeTab} setActiveTab={setActiveTab} />
      </div>
    </div>
  );
};

// ==================== APP WRAPPER ====================

function App() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Check for saved user session
    const savedUser = localStorage.getItem('tradelingo_user');
    if (savedUser) {
      try {
        const userData = JSON.parse(savedUser);
        // Verify user still exists
        axios.get(`${API}/users/${userData.id}`)
          .then(response => {
            setUser(response.data);
            localStorage.setItem('tradelingo_user', JSON.stringify(response.data));
          })
          .catch(() => {
            localStorage.removeItem('tradelingo_user');
          })
          .finally(() => setLoading(false));
      } catch (e) {
        localStorage.removeItem('tradelingo_user');
        setLoading(false);
      }
    } else {
      setLoading(false);
    }
  }, []);

  const handleLogin = (userData) => {
    setUser(userData);
  };

  const handleLogout = () => {
    localStorage.removeItem('tradelingo_user');
    setUser(null);
    toast.success('Logged out successfully');
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#0A0A0A] flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-[#58CC02]"></div>
      </div>
    );
  }

  return (
    <div className="App">
      <Toaster position="top-center" richColors />
      {user ? (
        <MainApp user={user} onLogout={handleLogout} />
      ) : (
        <AuthScreen onLogin={handleLogin} />
      )}
    </div>
  );
}

export default App;
