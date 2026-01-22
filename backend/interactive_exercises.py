"""
Interactive Chart Exercise System
TradeLingo - Hands-on Trading Education
"""
import os
import uuid
import random
from typing import List, Dict, Optional
from datetime import datetime, timezone
from pydantic import BaseModel, Field

# ============================================================
# EXERCISE TYPES & MODELS
# ============================================================

class CandleData(BaseModel):
    """Single candlestick data"""
    time: int  # Unix timestamp
    open: float
    high: float
    low: float
    close: float
    volume: Optional[float] = None

class ClickZone(BaseModel):
    """Defines a clickable area on the chart"""
    id: str
    type: str  # "price_level", "candle_part", "zone", "pattern"
    price_min: float
    price_max: float
    time_start: int
    time_end: int
    label: str
    is_correct: bool = False

class InteractiveExercise(BaseModel):
    """Interactive chart exercise"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    category_id: str = "chart_practice"
    level: int
    exercise_number: int
    exercise_type: str  # "identify_price", "mark_swing", "draw_zone", "identify_pattern"
    title: str
    instruction: str
    candles: List[Dict]
    target_candle_index: Optional[int] = None  # For single candle exercises
    correct_answer: Dict  # Contains the correct click zone or answer
    tolerance: float = 0.5  # Price tolerance for correct answers (percentage)
    hints: List[str] = []
    explanation: str
    xp_reward: int = 10

class ExerciseAttempt(BaseModel):
    """User's attempt at an exercise"""
    user_id: str
    exercise_id: str
    clicked_price: float
    clicked_time: int
    is_correct: bool
    feedback: str

# ============================================================
# SAMPLE MARKET DATA - Real-looking OHLC data
# ============================================================

def generate_realistic_candles(base_price: float = 100, num_candles: int = 20, volatility: float = 2) -> List[Dict]:
    """Generate realistic-looking candlestick data"""
    candles = []
    current_price = base_price
    
    for i in range(num_candles):
        # Random price movement
        change = random.uniform(-volatility, volatility)
        
        open_price = current_price
        close_price = current_price + change
        
        # High is always above open and close
        high_price = max(open_price, close_price) + random.uniform(0.1, volatility * 0.5)
        # Low is always below open and close
        low_price = min(open_price, close_price) - random.uniform(0.1, volatility * 0.5)
        
        candles.append({
            "time": base_time + (i * 3600),  # 1 hour candles
            "open": round(open_price, 2),
            "high": round(high_price, 2),
            "low": round(low_price, 2),
            "close": round(close_price, 2)
        })
        
        current_price = close_price
    
    return candles

# Pre-defined exercise scenarios with clear patterns - using business day format
EXERCISE_SCENARIOS = {
    "single_bullish": {
        "candles": [
            {"time": "2024-01-01", "open": 100.00, "high": 105.50, "low": 99.20, "close": 104.80}
        ],
        "description": "A strong bullish candle with clear open, high, low, close"
    },
    "single_bearish": {
        "candles": [
            {"time": "2024-01-01", "open": 105.00, "high": 106.30, "low": 99.50, "close": 100.20}
        ],
        "description": "A strong bearish candle"
    },
    "doji": {
        "candles": [
            {"time": "2024-01-01", "open": 100.00, "high": 103.00, "low": 97.00, "close": 100.10}
        ],
        "description": "A doji candle showing indecision"
    },
    "pin_bar_bullish": {
        "candles": [
            {"time": "2024-01-01", "open": 100.00, "high": 100.80, "low": 95.00, "close": 100.50}
        ],
        "description": "A bullish pin bar with long lower wick"
    },
    "uptrend_3candles": {
        "candles": [
            {"time": "2024-01-01", "open": 100.00, "high": 102.00, "low": 99.50, "close": 101.50},
            {"time": "2024-01-02", "open": 101.50, "high": 104.00, "low": 101.00, "close": 103.50},
            {"time": "2024-01-03", "open": 103.50, "high": 106.50, "low": 103.00, "close": 106.00}
        ],
        "description": "Three bullish candles forming an uptrend"
    },
    "downtrend_3candles": {
        "candles": [
            {"time": "2024-01-01", "open": 106.00, "high": 107.00, "low": 104.00, "close": 104.50},
            {"time": "2024-01-02", "open": 104.50, "high": 105.00, "low": 102.00, "close": 102.50},
            {"time": "2024-01-03", "open": 102.50, "high": 103.00, "low": 100.00, "close": 100.50}
        ],
        "description": "Three bearish candles forming a downtrend"
    },
    "swing_high_low": {
        "candles": [
            {"time": "2024-01-01", "open": 100.00, "high": 101.50, "low": 99.50, "close": 101.00},
            {"time": "2024-01-02", "open": 101.00, "high": 103.00, "low": 100.50, "close": 102.50},
            {"time": "2024-01-03", "open": 102.50, "high": 105.00, "low": 102.00, "close": 104.50},
            {"time": "2024-01-04", "open": 104.50, "high": 105.00, "low": 102.00, "close": 102.50},
            {"time": "2024-01-05", "open": 102.50, "high": 103.00, "low": 100.00, "close": 100.50},
            {"time": "2024-01-08", "open": 100.50, "high": 102.00, "low": 100.00, "close": 101.50},
            {"time": "2024-01-09", "open": 101.50, "high": 104.00, "low": 101.00, "close": 103.50}
        ],
        "description": "Price action with clear swing high and swing low"
    },
    "order_block_bullish": {
        "candles": [
            {"time": "2024-01-01", "open": 100.00, "high": 101.00, "low": 99.00, "close": 100.50},
            {"time": "2024-01-02", "open": 100.50, "high": 101.50, "low": 99.50, "close": 99.80},
            {"time": "2024-01-03", "open": 99.80, "high": 104.00, "low": 99.50, "close": 103.50},
            {"time": "2024-01-04", "open": 103.50, "high": 106.00, "low": 103.00, "close": 105.50},
            {"time": "2024-01-05", "open": 105.50, "high": 108.00, "low": 105.00, "close": 107.50}
        ],
        "description": "Bullish order block formation"
    },
    "fvg_bullish": {
        "candles": [
            {"time": "2024-01-01", "open": 100.00, "high": 101.50, "low": 99.50, "close": 101.00},
            {"time": "2024-01-02", "open": 101.00, "high": 105.00, "low": 100.80, "close": 104.80},
            {"time": "2024-01-03", "open": 104.80, "high": 107.00, "low": 103.50, "close": 106.50}
        ],
        "description": "Fair Value Gap (imbalance) formation"
    },
    "bos_bullish": {
        "candles": [
            {"time": "2024-01-01", "open": 100.00, "high": 102.00, "low": 99.50, "close": 101.50},
            {"time": "2024-01-02", "open": 101.50, "high": 104.00, "low": 101.00, "close": 103.50},
            {"time": "2024-01-03", "open": 103.50, "high": 104.00, "low": 101.00, "close": 101.50},
            {"time": "2024-01-04", "open": 101.50, "high": 102.50, "low": 100.50, "close": 102.00},
            {"time": "2024-01-05", "open": 102.00, "high": 105.50, "low": 101.80, "close": 105.00}
        ],
        "description": "Break of Structure (bullish continuation)"
    },
    "choch_bearish": {
        "candles": [
            {"time": "2024-01-01", "open": 105.00, "high": 106.00, "low": 104.00, "close": 105.50},
            {"time": "2024-01-02", "open": 105.50, "high": 107.00, "low": 105.00, "close": 106.50},
            {"time": "2024-01-03", "open": 106.50, "high": 108.00, "low": 106.00, "close": 107.50},
            {"time": "2024-01-04", "open": 107.50, "high": 108.00, "low": 105.00, "close": 105.50},
            {"time": "2024-01-05", "open": 105.50, "high": 106.00, "low": 103.00, "close": 103.50}
        ],
        "description": "Change of Character (trend reversal signal)"
    }
}

# ============================================================
# EXERCISE GENERATORS BY LEVEL
# ============================================================

def generate_level_1_exercises(category_id: str = "chart_practice") -> List[Dict]:
    """Level 1: Identify Open Price"""
    exercises = []
    scenarios = ["single_bullish", "single_bearish", "doji", "pin_bar_bullish"]
    
    for i, scenario_key in enumerate(scenarios[:10] if len(scenarios) >= 10 else scenarios * 3):
        scenario = EXERCISE_SCENARIOS.get(scenario_key, EXERCISE_SCENARIOS["single_bullish"])
        candle = scenario["candles"][0]
        
        exercises.append({
            "id": f"{category_id}-L1-E{i+1}",
            "category_id": category_id,
            "level": 1,
            "exercise_number": i + 1,
            "exercise_type": "identify_price",
            "title": "Find the Open Price",
            "instruction": "Click on the OPEN price of this candle. The open is where the candle body starts.",
            "candles": [candle],
            "target_candle_index": 0,
            "target_part": "open",
            "correct_answer": {
                "type": "price_level",
                "price": candle["open"],
                "label": "Open Price"
            },
            "tolerance": 1.0,
            "hints": [
                "For a bullish (green) candle, open is at the BOTTOM of the body",
                "For a bearish (red) candle, open is at the TOP of the body"
            ],
            "explanation": f"The open price is ${candle['open']:.2f}. This is where trading began for this candle.",
            "xp_reward": 7
        })
    
    return exercises[:10]

def generate_level_2_exercises(category_id: str = "chart_practice") -> List[Dict]:
    """Level 2: Identify Close Price"""
    exercises = []
    scenarios = ["single_bullish", "single_bearish", "doji", "pin_bar_bullish"]
    
    for i, scenario_key in enumerate(scenarios * 3):
        scenario = EXERCISE_SCENARIOS.get(scenario_key, EXERCISE_SCENARIOS["single_bullish"])
        candle = scenario["candles"][0]
        
        exercises.append({
            "id": f"{category_id}-L2-E{i+1}",
            "category_id": category_id,
            "level": 2,
            "exercise_number": i + 1,
            "exercise_type": "identify_price",
            "title": "Find the Close Price",
            "instruction": "Click on the CLOSE price of this candle. The close is where the candle body ends.",
            "candles": [candle],
            "target_candle_index": 0,
            "target_part": "close",
            "correct_answer": {
                "type": "price_level",
                "price": candle["close"],
                "label": "Close Price"
            },
            "tolerance": 1.0,
            "hints": [
                "For a bullish (green) candle, close is at the TOP of the body",
                "For a bearish (red) candle, close is at the BOTTOM of the body"
            ],
            "explanation": f"The close price is ${candle['close']:.2f}. This is where trading ended for this candle.",
            "xp_reward": 7
        })
    
    return exercises[:10]

def generate_level_3_exercises(category_id: str = "chart_practice") -> List[Dict]:
    """Level 3: Identify High and Low"""
    exercises = []
    scenarios = ["single_bullish", "single_bearish", "pin_bar_bullish", "doji"]
    
    for i in range(10):
        scenario = EXERCISE_SCENARIOS.get(scenarios[i % len(scenarios)])
        candle = scenario["candles"][0]
        
        # Alternate between high and low
        target = "high" if i % 2 == 0 else "low"
        
        exercises.append({
            "id": f"{category_id}-L3-E{i+1}",
            "category_id": category_id,
            "level": 3,
            "exercise_number": i + 1,
            "exercise_type": "identify_price",
            "title": f"Find the {target.upper()} Price",
            "instruction": f"Click on the {target.upper()} price (the {'top' if target == 'high' else 'bottom'} of the wick).",
            "candles": [candle],
            "target_candle_index": 0,
            "target_part": target,
            "correct_answer": {
                "type": "price_level",
                "price": candle[target],
                "label": f"{target.title()} Price"
            },
            "tolerance": 0.8,
            "hints": [
                f"The {target} is at the tip of the {'upper' if target == 'high' else 'lower'} wick",
                "Wicks show price rejection - the market tested this level but rejected it"
            ],
            "explanation": f"The {target} price is ${candle[target]:.2f}. This represents the {'highest' if target == 'high' else 'lowest'} price reached during this candle.",
            "xp_reward": 9
        })
    
    return exercises

def generate_level_4_exercises(category_id: str = "chart_practice") -> List[Dict]:
    """Level 4: Identify all OHLC on a single candle"""
    exercises = []
    scenarios = ["single_bullish", "single_bearish", "pin_bar_bullish", "doji"]
    parts = ["open", "high", "low", "close"]
    
    for i in range(10):
        scenario = EXERCISE_SCENARIOS.get(scenarios[i % len(scenarios)])
        candle = scenario["candles"][0]
        target = parts[i % len(parts)]
        
        exercises.append({
            "id": f"{category_id}-L4-E{i+1}",
            "category_id": category_id,
            "level": 4,
            "exercise_number": i + 1,
            "exercise_type": "identify_price",
            "title": f"Quick Fire: Find {target.upper()}",
            "instruction": f"Quickly identify the {target.upper()} price on this candle!",
            "candles": [candle],
            "target_candle_index": 0,
            "target_part": target,
            "correct_answer": {
                "type": "price_level",
                "price": candle[target],
                "label": f"{target.title()}"
            },
            "tolerance": 0.8,
            "hints": [],
            "explanation": f"The {target} is ${candle[target]:.2f}.",
            "xp_reward": 11
        })
    
    return exercises

def generate_level_5_exercises(category_id: str = "chart_practice") -> List[Dict]:
    """Level 5: Identify candle type (bullish/bearish)"""
    exercises = []
    
    for i in range(10):
        is_bullish = i % 2 == 0
        scenario = EXERCISE_SCENARIOS["single_bullish" if is_bullish else "single_bearish"]
        candle = scenario["candles"][0]
        
        exercises.append({
            "id": f"{category_id}-L5-E{i+1}",
            "category_id": category_id,
            "level": 5,
            "exercise_number": i + 1,
            "exercise_type": "identify_type",
            "title": "Bullish or Bearish?",
            "instruction": "Is this candle BULLISH (buyers won) or BEARISH (sellers won)?",
            "candles": [candle],
            "target_candle_index": 0,
            "correct_answer": {
                "type": "candle_type",
                "answer": "bullish" if is_bullish else "bearish",
                "label": "Bullish" if is_bullish else "Bearish"
            },
            "options": ["Bullish (Green)", "Bearish (Red)"],
            "tolerance": 0,
            "hints": [
                "Bullish = Close > Open (price went UP)",
                "Bearish = Close < Open (price went DOWN)"
            ],
            "explanation": f"This is a {'BULLISH' if is_bullish else 'BEARISH'} candle because the close (${candle['close']:.2f}) is {'higher' if is_bullish else 'lower'} than the open (${candle['open']:.2f}).",
            "xp_reward": 11
        })
    
    return exercises

def generate_level_6_exercises(category_id: str = "chart_practice") -> List[Dict]:
    """Level 6: Multi-candle - Find highest/lowest point"""
    exercises = []
    scenarios = ["uptrend_3candles", "downtrend_3candles"]
    
    for i in range(10):
        scenario = EXERCISE_SCENARIOS[scenarios[i % 2]]
        candles = scenario["candles"]
        
        # Find the highest high and lowest low
        highest = max(candles, key=lambda c: c["high"])
        lowest = min(candles, key=lambda c: c["low"])
        
        target = "high" if i % 2 == 0 else "low"
        target_candle = highest if target == "high" else lowest
        
        exercises.append({
            "id": f"{category_id}-L6-E{i+1}",
            "category_id": category_id,
            "level": 6,
            "exercise_number": i + 1,
            "exercise_type": "identify_price",
            "title": f"Find the {'Highest High' if target == 'high' else 'Lowest Low'}",
            "instruction": f"Click on the {'HIGHEST point' if target == 'high' else 'LOWEST point'} across all candles.",
            "candles": candles,
            "target_candle_index": candles.index(target_candle),
            "target_part": target,
            "correct_answer": {
                "type": "price_level",
                "price": target_candle[target],
                "time": target_candle["time"],
                "label": f"{'Highest High' if target == 'high' else 'Lowest Low'}"
            },
            "tolerance": 0.5,
            "hints": [
                "Scan all candle wicks to find the extreme point",
                f"Look for the {'top' if target == 'high' else 'bottom'} of all wicks"
            ],
            "explanation": f"The {'highest high' if target == 'high' else 'lowest low'} is ${target_candle[target]:.2f}.",
            "xp_reward": 13
        })
    
    return exercises

def generate_level_7_exercises(category_id: str = "chart_practice") -> List[Dict]:
    """Level 7: Identify Swing Points"""
    exercises = []
    scenario = EXERCISE_SCENARIOS["swing_high_low"]
    candles = scenario["candles"]
    
    for i in range(10):
        target = "swing_high" if i % 2 == 0 else "swing_low"
        
        if target == "swing_high":
            target_idx = 2  # Candle index with swing high
            target_price = candles[target_idx]["high"]
        else:
            target_idx = 4  # Candle index with swing low
            target_price = candles[target_idx]["low"]
        
        exercises.append({
            "id": f"{category_id}-L7-E{i+1}",
            "category_id": category_id,
            "level": 7,
            "exercise_number": i + 1,
            "exercise_type": "identify_swing",
            "title": f"Find the {'Swing High' if target == 'swing_high' else 'Swing Low'}",
            "instruction": f"Click on the {'SWING HIGH' if target == 'swing_high' else 'SWING LOW'} - the point where price reversed direction.",
            "candles": candles,
            "target_candle_index": target_idx,
            "target_part": "high" if target == "swing_high" else "low",
            "correct_answer": {
                "type": "swing_point",
                "price": target_price,
                "time": candles[target_idx]["time"],
                "label": "Swing High" if target == "swing_high" else "Swing Low"
            },
            "tolerance": 0.8,
            "hints": [
                "A swing high has lower highs on both sides",
                "A swing low has higher lows on both sides",
                "These are reversal points in price"
            ],
            "explanation": f"The {'swing high' if target == 'swing_high' else 'swing low'} is at ${target_price:.2f}. This is where price reversed direction.",
            "xp_reward": 15
        })
    
    return exercises

def generate_level_8_exercises(category_id: str = "chart_practice") -> List[Dict]:
    """Level 8: Identify Order Block"""
    exercises = []
    scenario = EXERCISE_SCENARIOS["order_block_bullish"]
    candles = scenario["candles"]
    
    # Order block is candle index 1 (last bearish before rally)
    ob_candle = candles[1]
    
    for i in range(10):
        exercises.append({
            "id": f"{category_id}-L8-E{i+1}",
            "category_id": category_id,
            "level": 8,
            "exercise_number": i + 1,
            "exercise_type": "identify_zone",
            "title": "Find the Bullish Order Block",
            "instruction": "Click on the ORDER BLOCK - the last bearish candle before the strong bullish move.",
            "candles": candles,
            "target_candle_index": 1,
            "correct_answer": {
                "type": "zone",
                "price_high": ob_candle["high"],
                "price_low": ob_candle["low"],
                "time": ob_candle["time"],
                "label": "Bullish Order Block"
            },
            "tolerance": 1.5,
            "hints": [
                "Look for the last RED candle before a strong GREEN move",
                "Order blocks represent institutional buying/selling zones",
                "Price often returns to test these zones"
            ],
            "explanation": f"The Order Block is the bearish candle from ${ob_candle['high']:.2f} to ${ob_candle['low']:.2f}. It's the last opposing candle before the impulse move.",
            "xp_reward": 17
        })
    
    return exercises

def generate_level_9_exercises(category_id: str = "chart_practice") -> List[Dict]:
    """Level 9: Identify Fair Value Gap"""
    exercises = []
    scenario = EXERCISE_SCENARIOS["fvg_bullish"]
    candles = scenario["candles"]
    
    # FVG is between candle 0 high and candle 2 low
    fvg_top = candles[2]["low"]  # Bottom of candle 3
    fvg_bottom = candles[0]["high"]  # Top of candle 1
    
    for i in range(10):
        exercises.append({
            "id": f"{category_id}-L9-E{i+1}",
            "category_id": category_id,
            "level": 9,
            "exercise_number": i + 1,
            "exercise_type": "identify_gap",
            "title": "Find the Fair Value Gap",
            "instruction": "Click within the FVG - the GAP between candle 1's high and candle 3's low.",
            "candles": candles,
            "correct_answer": {
                "type": "gap",
                "price_high": fvg_top,
                "price_low": fvg_bottom,
                "time_start": candles[0]["time"],
                "time_end": candles[2]["time"],
                "label": "Fair Value Gap"
            },
            "tolerance": 1.0,
            "hints": [
                "FVG = gap between wick of candle 1 and wick of candle 3",
                "The middle candle creates the imbalance",
                "Price often returns to fill these gaps"
            ],
            "explanation": f"The FVG is between ${fvg_bottom:.2f} and ${fvg_top:.2f}. This imbalance zone is where price may return.",
            "xp_reward": 19
        })
    
    return exercises

def generate_level_10_exercises(category_id: str = "chart_practice") -> List[Dict]:
    """Level 10: Identify BOS/CHoCH"""
    exercises = []
    
    for i in range(10):
        if i % 2 == 0:
            scenario = EXERCISE_SCENARIOS["bos_bullish"]
            target_type = "bos"
            title = "Find the Break of Structure"
            instruction = "Click where price BREAKS above the previous high (BOS)."
            target_price = 104.00  # Previous high that gets broken
        else:
            scenario = EXERCISE_SCENARIOS["choch_bearish"]
            target_type = "choch"
            title = "Find the Change of Character"
            instruction = "Click where price BREAKS below the previous low (CHoCH)."
            target_price = 105.00  # Previous low that gets broken
        
        candles = scenario["candles"]
        
        exercises.append({
            "id": f"{category_id}-L10-E{i+1}",
            "category_id": category_id,
            "level": 10,
            "exercise_number": i + 1,
            "exercise_type": f"identify_{target_type}",
            "title": title,
            "instruction": instruction,
            "candles": candles,
            "correct_answer": {
                "type": target_type,
                "price": target_price,
                "label": "BOS" if target_type == "bos" else "CHoCH"
            },
            "tolerance": 1.5,
            "hints": [
                "BOS confirms trend continuation",
                "CHoCH signals potential trend reversal",
                "Look for the candle that breaks the key level"
            ],
            "explanation": f"The {'BOS' if target_type == 'bos' else 'CHoCH'} occurs at ${target_price:.2f}. This is a key structural break.",
            "xp_reward": 25
        })
    
    return exercises

# ============================================================
# MAIN GENERATOR
# ============================================================

def get_interactive_exercises(category_id: str = "chart_practice", level: int) -> List[Dict]:
    """Get interactive exercises for a category and level"""
    generators = {
        1: generate_level_1_exercises,
        2: generate_level_2_exercises,
        3: generate_level_3_exercises,
        4: generate_level_4_exercises,
        5: generate_level_5_exercises,
        6: generate_level_6_exercises,
        7: generate_level_7_exercises,
        8: generate_level_8_exercises,
        9: generate_level_9_exercises,
        10: generate_level_10_exercises
    }
    
    generator = generators.get(level, generate_level_1_exercises)
    return generator(category_id)

def validate_click_answer(exercise: Dict, clicked_price: float, clicked_time: Optional[int] = None) -> Dict:
    """Validate user's click answer"""
    correct = exercise["correct_answer"]
    tolerance = exercise.get("tolerance", 1.0)
    
    target_price = correct.get("price") or (correct.get("price_high", 0) + correct.get("price_low", 0)) / 2
    
    # Calculate percentage difference
    price_diff = abs(clicked_price - target_price)
    price_diff_percent = (price_diff / target_price) * 100
    
    is_correct = price_diff_percent <= tolerance
    
    if is_correct:
        feedback = f"✅ Correct! The {correct.get('label', 'answer')} is ${target_price:.2f}"
        accuracy = max(0, 100 - (price_diff_percent / tolerance * 100))
    else:
        feedback = f"❌ Not quite. The {correct.get('label', 'answer')} is ${target_price:.2f}. You clicked ${clicked_price:.2f}"
        accuracy = 0
    
    return {
        "is_correct": is_correct,
        "feedback": feedback,
        "correct_price": target_price,
        "clicked_price": clicked_price,
        "accuracy": round(accuracy, 1),
        "explanation": exercise.get("explanation", "")
    }
