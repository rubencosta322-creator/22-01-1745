from fastapi import FastAPI, APIRouter, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import bcrypt

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI(title="TradeLingo API", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Serve static files (images) from /api/static/
STATIC_DIR = ROOT_DIR / "static"
STATIC_DIR.mkdir(exist_ok=True)
(STATIC_DIR / "images").mkdir(exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== MODELS ====================

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    email: str
    password_hash: str
    xp: int = 0
    level: int = 1
    completed_lessons: List[str] = Field(default_factory=list)
    subscription: str = "free"  # free, standard, pro
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserResponse(BaseModel):
    id: str
    username: str
    email: str
    xp: int
    level: int
    completed_lessons: List[str]
    subscription: str
    rank: str

class Lesson(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    level: int
    order: int
    title: str
    description: str
    content: str
    quiz: dict
    xp_reward: int

class LessonResponse(BaseModel):
    id: str
    level: int
    order: int
    title: str
    description: str
    content: str
    quiz: dict
    xp_reward: int
    is_completed: bool = False
    is_unlocked: bool = False

class JournalEntry(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    win: bool
    confluences: List[str] = Field(default_factory=list)
    description: str
    photo: Optional[str] = None  # Base64 image
    reflection_change: Optional[str] = None
    reflection_mistakes: Optional[str] = None
    reflection_proud: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class JournalCreate(BaseModel):
    user_id: str
    win: bool
    confluences: List[str] = Field(default_factory=list)
    description: str
    photo: Optional[str] = None
    reflection_change: Optional[str] = None
    reflection_mistakes: Optional[str] = None
    reflection_proud: Optional[str] = None

class SubscriptionUpgrade(BaseModel):
    user_id: str
    plan: str  # standard, pro

class LessonComplete(BaseModel):
    user_id: str

# ==================== HELPER FUNCTIONS ====================

def calculate_rank(xp: int) -> str:
    """Calculate user rank based on XP"""
    if xp < 500:
        return "Retail Trader"
    elif xp < 1500:
        return "Aware Trader"
    elif xp < 3000:
        return "SMC Student"
    elif xp < 6000:
        return "Pro Trader"
    else:
        return "Market Engineer"

def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against its hash"""
    return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))

def get_user_response(user_doc: dict) -> UserResponse:
    """Convert user document to UserResponse with rank"""
    return UserResponse(
        id=user_doc['id'],
        username=user_doc['username'],
        email=user_doc['email'],
        xp=user_doc['xp'],
        level=user_doc['level'],
        completed_lessons=user_doc['completed_lessons'],
        subscription=user_doc['subscription'],
        rank=calculate_rank(user_doc['xp'])
    )

# ==================== LESSONS DATA ====================

LESSONS_DATA = [
    # Level 1 - SMC Basics
    {
        "id": "l1-1",
        "level": 1,
        "order": 1,
        "title": "What is Smart Money?",
        "description": "Introduction to Smart Money Concepts",
        "content": """Smart Money Concepts (SMC) is a trading methodology that focuses on understanding how institutional traders and banks move the markets.

Unlike retail trading strategies, SMC teaches you to:
• Identify where big players are entering positions
• Understand market structure from an institutional perspective
• Trade with the "smart money" instead of against it

The term "Smart Money" refers to institutional investors, hedge funds, and banks who have significant capital and market influence. By learning to read their footprints in the market, you can make more informed trading decisions.""",
        "quiz": {
            "question": "What does 'Smart Money' refer to in SMC trading?",
            "options": [
                "Cryptocurrency trading",
                "Institutional investors and banks",
                "Day trading strategies",
                "Technical indicators"
            ],
            "correct": 1,
            "explanation": "Smart Money refers to institutional investors, hedge funds, and banks who have significant capital and influence in the markets."
        },
        "xp_reward": 10
    },
    {
        "id": "l1-2",
        "level": 1,
        "order": 2,
        "title": "Market Structure Basics",
        "description": "Understanding highs and lows",
        "content": """Market structure is the foundation of SMC trading. It helps you understand the overall direction of the market.

Key Concepts:
• Higher Highs (HH): Price makes a new high above the previous high
• Higher Lows (HL): Price makes a low above the previous low
• Lower Highs (LH): Price makes a high below the previous high
• Lower Lows (LL): Price makes a low below the previous low

Bullish Structure: HH + HL pattern indicates an uptrend
Bearish Structure: LH + LL pattern indicates a downtrend

Understanding structure helps you trade in the direction of the dominant trend.""",
        "quiz": {
            "question": "What pattern indicates a bullish market structure?",
            "options": [
                "Lower Highs and Lower Lows",
                "Higher Highs and Higher Lows",
                "Equal Highs and Equal Lows",
                "Random price movement"
            ],
            "correct": 1,
            "explanation": "Higher Highs (HH) and Higher Lows (HL) indicate a bullish market structure, showing an uptrend."
        },
        "xp_reward": 10
    },
    {
        "id": "l1-3",
        "level": 1,
        "order": 3,
        "title": "Break of Structure (BOS)",
        "description": "Identifying trend continuation",
        "content": """Break of Structure (BOS) is a key concept that confirms trend continuation.

What is BOS?
A BOS occurs when price breaks through a significant swing point in the direction of the trend:
• Bullish BOS: Price breaks above a previous high
• Bearish BOS: Price breaks below a previous low

Why is BOS important?
1. Confirms the trend is still intact
2. Shows institutional order flow
3. Provides entry opportunities after the break

Trading with BOS:
After a BOS, look for a pullback to enter in the direction of the break. This gives you a better risk-reward ratio.""",
        "quiz": {
            "question": "What does a Bullish Break of Structure indicate?",
            "options": [
                "Trend is reversing to bearish",
                "Trend continuation to the upside",
                "Market is ranging",
                "Time to exit all trades"
            ],
            "correct": 1,
            "explanation": "A Bullish BOS occurs when price breaks above a previous high, confirming the uptrend is continuing."
        },
        "xp_reward": 10
    },
    {
        "id": "l1-4",
        "level": 1,
        "order": 4,
        "title": "Change of Character (ChoCH)",
        "description": "Spotting trend reversals",
        "content": """Change of Character (ChoCH) signals a potential trend reversal.

What is ChoCH?
ChoCH occurs when the market breaks structure against the current trend:
• Bullish ChoCH: In a downtrend, price breaks above a previous high
• Bearish ChoCH: In an uptrend, price breaks below a previous low

ChoCH vs BOS:
• BOS = Trend continuation
• ChoCH = Potential trend reversal

How to trade ChoCH:
1. Identify the current trend
2. Wait for price to break against the trend
3. Look for confirmation (multiple ChoCH or follow-through)
4. Enter on pullback after ChoCH

ChoCH gives you early entry into new trends before they fully develop.""",
        "quiz": {
            "question": "When does a Bearish Change of Character occur?",
            "options": [
                "When price breaks above resistance",
                "When price breaks below a low in an uptrend",
                "When price consolidates",
                "When volume increases"
            ],
            "correct": 1,
            "explanation": "A Bearish ChoCH occurs when price breaks below a previous low while in an uptrend, signaling a potential reversal."
        },
        "xp_reward": 10
    },
    {
        "id": "l1-5",
        "level": 1,
        "order": 5,
        "title": "Swing Points",
        "description": "Identifying key price levels",
        "content": """Swing points are crucial reference levels in SMC trading.

Types of Swing Points:
• Swing High: A peak where price reverses downward
• Swing Low: A trough where price reverses upward

Identifying Valid Swings:
A valid swing typically has:
1. At least 2-3 candles on each side
2. Clear rejection from the level
3. Significance in the overall structure

Why Swing Points Matter:
1. They act as support and resistance
2. They define market structure
3. They're targets for liquidity hunts
4. They help identify BOS and ChoCH

Practice identifying swings on different timeframes to improve your market structure analysis.""",
        "quiz": {
            "question": "What characterizes a valid swing high?",
            "options": [
                "A single candle spike",
                "A peak with price reversing downward, typically with 2-3 candles on each side",
                "The highest price ever reached",
                "A gap in price"
            ],
            "correct": 1,
            "explanation": "A valid swing high is a peak where price reverses downward, typically confirmed by having 2-3 candles on each side."
        },
        "xp_reward": 15
    },
    # Level 2 - Order Blocks & Zones
    {
        "id": "l2-1",
        "level": 2,
        "order": 1,
        "title": "What are Order Blocks?",
        "description": "Understanding institutional footprints",
        "content": """Order Blocks (OB) are specific candle formations that represent areas where institutions placed large orders.

What is an Order Block?
An Order Block is the last opposing candle before a significant move:
• Bullish OB: Last bearish candle before a strong bullish move
• Bearish OB: Last bullish candle before a strong bearish move

Why do Order Blocks form?
1. Institutions can't fill large orders at once
2. They break orders into smaller pieces
3. Price often returns to these areas to fill remaining orders

Characteristics of valid Order Blocks:
• Creates a Break of Structure
• Has displacement (strong momentum after)
• Located at key structural levels""",
        "quiz": {
            "question": "What is a Bullish Order Block?",
            "options": [
                "A green candle at resistance",
                "The last bearish candle before a strong bullish move",
                "Multiple bullish candles in a row",
                "A breakout candle"
            ],
            "correct": 1,
            "explanation": "A Bullish Order Block is the last bearish (red) candle before a significant bullish move, representing institutional buying."
        },
        "xp_reward": 15
    },
    {
        "id": "l2-2",
        "level": 2,
        "order": 2,
        "title": "Trading Order Blocks",
        "description": "Entry and exit strategies",
        "content": """Now let's learn how to trade Order Blocks effectively.

Entry Strategies:
1. Aggressive: Enter when price touches the OB
2. Conservative: Wait for rejection/confirmation at the OB
3. Refined: Use lower timeframe confirmation

Order Block Zones:
• High of the OB: First area of interest
• 50% of OB: Optimal entry zone
• Low of OB: Last line of defense

Risk Management:
• Stop Loss: Below/above the Order Block
• Take Profit: Previous swing high/low or opposing OB

Tips for Success:
1. Trade OBs in the direction of the trend
2. Look for OBs that created structure breaks
3. Fresh (untested) OBs are more reliable
4. Higher timeframe OBs are more significant""",
        "quiz": {
            "question": "Where is the optimal entry zone in an Order Block?",
            "options": [
                "At the high of the Order Block",
                "At the 50% level of the Order Block",
                "Below the Order Block",
                "Anywhere within the Order Block"
            ],
            "correct": 1,
            "explanation": "The 50% level of an Order Block is considered the optimal entry zone, offering the best risk-reward ratio."
        },
        "xp_reward": 15
    },
    {
        "id": "l2-3",
        "level": 2,
        "order": 3,
        "title": "Fair Value Gaps (FVG)",
        "description": "Imbalances in price",
        "content": """Fair Value Gaps (FVGs) represent imbalances in price that the market often revisits.

What is an FVG?
An FVG is a gap between three candles where:
• The wick of candle 1 doesn't overlap with the wick of candle 3
• The middle candle (candle 2) creates the gap

Types of FVGs:
• Bullish FVG: Gap during upward movement
• Bearish FVG: Gap during downward movement

Why do FVGs matter?
1. They show rapid institutional movement
2. Price often returns to "fill" these gaps
3. They act as support/resistance zones

FVG Trading:
• Use FVGs as entry zones
• Combine with Order Blocks for confluence
• Expect partial or full fills of the gap""",
        "quiz": {
            "question": "What creates a Fair Value Gap?",
            "options": [
                "A single large candle",
                "Two candles of the same color",
                "A gap between candle 1's wick and candle 3's wick",
                "A breakout of resistance"
            ],
            "correct": 2,
            "explanation": "An FVG is created when the wick of candle 1 doesn't overlap with the wick of candle 3, leaving a gap in price."
        },
        "xp_reward": 15
    },
    {
        "id": "l2-4",
        "level": 2,
        "order": 4,
        "title": "Supply and Demand Zones",
        "description": "Institutional trading ranges",
        "content": """Supply and Demand zones are areas where significant buying or selling occurred.

Supply Zone:
• Area where selling pressure exceeded buying
• Price dropped sharply from this zone
• Acts as resistance when price returns

Demand Zone:
• Area where buying pressure exceeded selling
• Price rallied sharply from this zone
• Acts as support when price returns

Identifying Quality Zones:
1. Strong departure: Big move away from the zone
2. Fresh: Zone hasn't been tested yet
3. Structure: Zone aligns with market structure
4. Time: Less time at the zone = more orders left

Trading Supply/Demand:
• Buy at demand zones in uptrends
• Sell at supply zones in downtrends
• Set stops beyond the zone""",
        "quiz": {
            "question": "What makes a high-quality demand zone?",
            "options": [
                "A zone that's been tested multiple times",
                "A fresh zone with strong departure and structural alignment",
                "Any zone where price bounced",
                "A zone near round numbers"
            ],
            "correct": 1,
            "explanation": "High-quality demand zones are fresh (untested), have strong departure moves, and align with market structure."
        },
        "xp_reward": 15
    },
    {
        "id": "l2-5",
        "level": 2,
        "order": 5,
        "title": "Combining OB and FVG",
        "description": "Building confluence",
        "content": """The most powerful setups combine Order Blocks with Fair Value Gaps.

Why combine them?
1. Increases probability of success
2. Confirms institutional interest
3. Provides precise entry zones

OB + FVG Confluence:
When an Order Block and FVG overlap:
• This creates a "high probability zone"
• Institutions are likely to defend this area
• Entry risk is reduced

How to identify:
1. Find an Order Block
2. Check if an FVG exists within or near it
3. The overlapping area is your key zone

Trading the confluence:
• Enter at the OB/FVG overlap
• Stop below/above the OB
• Target the next key level
• Risk no more than 1-2% per trade

This confluence strategy significantly improves win rates.""",
        "quiz": {
            "question": "What happens when an Order Block and FVG overlap?",
            "options": [
                "The setup is invalid",
                "It creates a high probability trading zone",
                "You should avoid trading",
                "The trade will always win"
            ],
            "correct": 1,
            "explanation": "When an Order Block and FVG overlap, it creates a high probability zone where institutions are likely to defend price."
        },
        "xp_reward": 20
    },
    # Level 3 - Liquidity
    {
        "id": "l3-1",
        "level": 3,
        "order": 1,
        "title": "What is Liquidity?",
        "description": "Understanding where money rests",
        "content": """Liquidity is one of the most important concepts in SMC trading.

What is Liquidity?
Liquidity = Resting orders in the market
• Stop losses
• Pending orders
• Limit orders

Where does liquidity rest?
1. Above swing highs (buy stops)
2. Below swing lows (sell stops)
3. At obvious levels (round numbers, trend lines)
4. At equal highs/lows

Why do institutions hunt liquidity?
1. They need liquidity to fill large orders
2. Retail traders place stops at obvious levels
3. Taking liquidity provides fuel for moves

Understanding liquidity changes everything:
• You'll stop getting stopped out at the worst times
• You'll understand why price "spikes" before reversing
• You'll trade with institutions, not against them""",
        "quiz": {
            "question": "Where does liquidity typically rest in the market?",
            "options": [
                "Only at random price levels",
                "Above swing highs and below swing lows",
                "Only at round numbers",
                "In the middle of ranges"
            ],
            "correct": 1,
            "explanation": "Liquidity typically rests above swing highs (buy stops) and below swing lows (sell stops), where retail traders place their stop losses."
        },
        "xp_reward": 20
    },
    {
        "id": "l3-2",
        "level": 3,
        "order": 2,
        "title": "Liquidity Sweeps",
        "description": "Hunting stop losses",
        "content": """A liquidity sweep is when price quickly takes out a level of liquidity before reversing.

Types of Sweeps:
• Sweep of highs: Price spikes above a high, then reverses
• Sweep of lows: Price dips below a low, then reverses

Why sweeps happen:
1. Institutions need to fill orders
2. Stop losses above highs = buy orders (liquidity for sells)
3. Stop losses below lows = sell orders (liquidity for buys)

Identifying sweeps:
1. Price approaches a swing point
2. Price breaks the level briefly
3. Strong rejection candle forms
4. Price reverses in the opposite direction

Trading sweeps:
• Wait for the sweep to complete
• Enter on the rejection/reversal
• Stop loss beyond the sweep
• Target the next liquidity level

Sweeps are prime entry opportunities!""",
        "quiz": {
            "question": "What typically happens after a liquidity sweep?",
            "options": [
                "Price continues in the same direction",
                "Price reverses in the opposite direction",
                "Market closes",
                "Nothing significant"
            ],
            "correct": 1,
            "explanation": "After a liquidity sweep, price typically reverses as institutions have grabbed the liquidity they needed to fill their orders."
        },
        "xp_reward": 20
    },
    {
        "id": "l3-3",
        "level": 3,
        "order": 3,
        "title": "Equal Highs and Lows",
        "description": "Liquidity pools",
        "content": """Equal highs and lows are powerful liquidity pools that institutions love to target.

What are Equal Highs/Lows?
• Equal Highs (EQH): Two or more highs at the same level
• Equal Lows (EQL): Two or more lows at the same level

Why are they significant?
1. Retail traders see them as "strong" support/resistance
2. More traders place stops beyond them
3. More liquidity = bigger target for institutions

The Truth about "Double Tops/Bottoms":
• Retail sees double top = "sell signal"
• Smart money sees double top = "liquidity to grab"
• Most double tops get swept before any reversal

Trading Equal Highs/Lows:
1. Mark them on your chart
2. Expect them to be swept
3. Wait for the sweep
4. Enter on the reversal
5. Target the next liquidity pool

This mindset shift is crucial for SMC trading.""",
        "quiz": {
            "question": "What do Smart Money traders see when they identify equal highs?",
            "options": [
                "A strong resistance level to sell at",
                "A liquidity pool to be swept",
                "A buy signal",
                "A market top"
            ],
            "correct": 1,
            "explanation": "Smart Money sees equal highs as liquidity pools that will likely be swept, not as strong resistance levels."
        },
        "xp_reward": 20
    },
    {
        "id": "l3-4",
        "level": 3,
        "order": 4,
        "title": "Buy Side & Sell Side Liquidity",
        "description": "Complete liquidity mapping",
        "content": """Understanding buy side and sell side liquidity gives you a complete market picture.

Buy Side Liquidity (BSL):
• Located ABOVE price
• Includes: Buy stops, stop losses from shorts
• When taken: Fuels selling (institutions sell into buy orders)

Sell Side Liquidity (SSL):
• Located BELOW price
• Includes: Sell stops, stop losses from longs
• When taken: Fuels buying (institutions buy into sell orders)

The Liquidity Cycle:
1. Market sweeps SSL (takes out longs)
2. Reverses and rallies up
3. Market sweeps BSL (takes out shorts)
4. Reverses and drops
5. Cycle repeats

Mapping liquidity:
• Draw horizontal lines at swing highs (BSL)
• Draw horizontal lines at swing lows (SSL)
• Note which levels have been swept
• Trade towards untaken liquidity

This is how smart money moves the market!""",
        "quiz": {
            "question": "What happens when Buy Side Liquidity is taken?",
            "options": [
                "Price typically continues higher",
                "Institutions use those buy orders to sell, often causing price to drop",
                "Nothing happens",
                "Volume decreases"
            ],
            "correct": 1,
            "explanation": "When BSL is taken, institutions sell into those buy orders (stop losses from shorts), which often causes price to reverse and drop."
        },
        "xp_reward": 20
    },
    {
        "id": "l3-5",
        "level": 3,
        "order": 5,
        "title": "Inducement",
        "description": "Traps for retail traders",
        "content": """Inducement is how smart money traps retail traders before the real move.

What is Inducement?
Inducement is a small liquidity level created to:
1. Attract retail traders to enter
2. Place their stops in predictable locations
3. Get swept before the main move

Types of Inducement:
• Highs that look like breakouts
• Lows that look like support
• Minor swing points

How Inducement Works:
1. Small level forms (minor high/low)
2. Retail traders enter based on this level
3. Price sweeps the level (takes stops)
4. Real move happens in opposite direction

Identifying Inducement:
• Usually forms before Order Blocks
• Small, tempting levels
• Within larger structure moves

Trading Strategy:
• Don't trade inducement levels
• Wait for them to get swept
• Enter after the sweep towards the real target

This keeps you on the right side of trades!""",
        "quiz": {
            "question": "What is the purpose of inducement in SMC?",
            "options": [
                "To show trend direction",
                "To trap retail traders and collect their stop losses before the real move",
                "To confirm Order Blocks",
                "To indicate market strength"
            ],
            "correct": 1,
            "explanation": "Inducement traps retail traders by creating tempting levels that get swept, collecting stop losses before the actual move."
        },
        "xp_reward": 25
    },
    # Level 4 - Advanced Concepts
    {
        "id": "l4-1",
        "level": 4,
        "order": 1,
        "title": "Premium & Discount Arrays",
        "description": "Optimal trade zones",
        "content": """Premium and Discount zones help you find optimal entries and avoid bad trades.

The Concept:
Using the Fibonacci tool on a range:
• Premium Zone: Above 50% (0.5 to 1.0) - Expensive price
• Discount Zone: Below 50% (0 to 0.5) - Cheap price
• Equilibrium: The 50% level

Trading Rules:
• BUY in discount zones (below 50%)
• SELL in premium zones (above 50%)
• Avoid entries at equilibrium

Why This Works:
1. Smart money sells at premium
2. Smart money buys at discount
3. You align with institutional flow

Application:
1. Identify a range (swing high to swing low)
2. Use Fibonacci or visually find 50%
3. Only take longs in discount
4. Only take shorts in premium

This simple rule dramatically improves your risk-reward.""",
        "quiz": {
            "question": "In which zone should you look for buy entries?",
            "options": [
                "Premium zone (above 50%)",
                "Discount zone (below 50%)",
                "Equilibrium (50%)",
                "Anywhere in the range"
            ],
            "correct": 1,
            "explanation": "You should buy in the Discount zone (below 50%) where price is 'cheap' and smart money is buying."
        },
        "xp_reward": 25
    },
    {
        "id": "l4-2",
        "level": 4,
        "order": 2,
        "title": "Optimal Trade Entry (OTE)",
        "description": "Perfect entry technique",
        "content": """The Optimal Trade Entry (OTE) gives you the best risk-reward entries.

What is OTE?
OTE is an entry technique using specific Fibonacci levels:
• 0.62 - Primary OTE zone
• 0.705 - Sweet spot
• 0.79 - Deep OTE zone

How to find OTE:
1. Identify an impulse move
2. Wait for retracement to begin
3. Draw Fibonacci from start to end of impulse
4. OTE zone is between 0.62 and 0.79

Why OTE Works:
1. Deep enough for good risk-reward
2. Not so deep it invalidates the setup
3. Aligns with institutional entry zones
4. Often coincides with OBs and FVGs

OTE + Confluence:
Best setups have:
• OTE level
• Order Block
• Fair Value Gap
• Proper market structure

This combination is the holy grail of SMC entries!""",
        "quiz": {
            "question": "What Fibonacci levels define the OTE zone?",
            "options": [
                "0.236 to 0.382",
                "0.62 to 0.79",
                "0.886 to 1.0",
                "0 to 0.5"
            ],
            "correct": 1,
            "explanation": "The OTE zone is between the 0.62 and 0.79 Fibonacci levels, with 0.705 being the sweet spot."
        },
        "xp_reward": 25
    },
    {
        "id": "l4-3",
        "level": 4,
        "order": 3,
        "title": "Kill Zones",
        "description": "Best trading times",
        "content": """Kill Zones are specific time periods when institutional activity is highest.

The Main Kill Zones (EST):
1. Asian Session: 8PM - 12AM
   • Usually ranging/consolidation
   • Sets up liquidity for London

2. London Kill Zone: 2AM - 5AM
   • High volatility
   • Often sweeps Asian range
   • Major moves start here

3. New York Kill Zone: 7AM - 10AM
   • Highest volatility
   • NY + London overlap (8AM-12PM)
   • Best trading opportunities

4. London Close: 10AM - 12PM
   • Reversals common
   • Profit-taking occurs

Why Trade Kill Zones:
1. Institutions are active
2. Highest volume/liquidity
3. Cleanest price action
4. Better order execution

Pro Tip:
• Mark kill zones on your chart
• Only trade during these times
• Avoid slow periods (reduces overtrading)""",
        "quiz": {
            "question": "Which Kill Zone typically has the highest volatility?",
            "options": [
                "Asian Session",
                "London Kill Zone",
                "New York Kill Zone",
                "Weekend"
            ],
            "correct": 2,
            "explanation": "The New York Kill Zone (7AM-10AM EST) typically has the highest volatility, especially during London overlap."
        },
        "xp_reward": 25
    },
    {
        "id": "l4-4",
        "level": 4,
        "order": 4,
        "title": "Multi-Timeframe Analysis",
        "description": "Top-down approach",
        "content": """Multi-timeframe analysis is essential for consistent SMC trading.

The Top-Down Approach:
1. Higher Timeframe (HTF): Direction & bias
   • Daily/4H for swing trading
   • 1H/4H for day trading

2. Medium Timeframe (MTF): Structure & zones
   • Identify OBs, FVGs, liquidity
   • Confirm HTF bias

3. Lower Timeframe (LTF): Entry & timing
   • 15M/5M/1M for entries
   • Precise execution

Process:
1. Check HTF for overall bias (bullish/bearish)
2. Mark key levels on MTF
3. Drop to LTF for entry when price reaches your zone

Example:
• Daily: Bullish trend, price in discount
• 4H: Price approaching demand zone
• 15M: Wait for ChoCH + OB entry

Why This Works:
• HTF keeps you on right side
• MTF identifies opportunities
• LTF optimizes entries

Master this and you'll trade like a pro!""",
        "quiz": {
            "question": "In multi-timeframe analysis, what is the purpose of the Higher Timeframe?",
            "options": [
                "To find exact entries",
                "To determine overall direction and bias",
                "To place stop losses",
                "To exit trades"
            ],
            "correct": 1,
            "explanation": "The Higher Timeframe is used to determine the overall market direction and bias, keeping you on the right side of the trend."
        },
        "xp_reward": 25
    },
    {
        "id": "l4-5",
        "level": 4,
        "order": 5,
        "title": "Building Your Trading Plan",
        "description": "Putting it all together",
        "content": """Congratulations! You've learned the core SMC concepts. Now let's build your trading plan.

Your SMC Trading Checklist:
1. ☐ Determine HTF bias (bullish/bearish)
2. ☐ Identify key liquidity levels
3. ☐ Mark Order Blocks and FVGs
4. ☐ Wait for price in premium/discount
5. ☐ Look for liquidity sweep
6. ☐ Find LTF entry trigger (ChoCH + OB)
7. ☐ Enter at OTE with confluence
8. ☐ Set stop beyond structure
9. ☐ Target next liquidity level

Risk Management:
• Risk 1-2% per trade maximum
• Aim for 1:3 risk-reward minimum
• Take partials at 1:2
• Never move stop to break even too early

Trading Psychology:
• Only trade during Kill Zones
• Journal every trade
• Review weekly
• Stay patient for A+ setups

You're now equipped with SMC knowledge. Practice, journal, and become profitable!

Remember: Consistency > Perfection""",
        "quiz": {
            "question": "What is the recommended minimum risk-reward ratio for SMC trades?",
            "options": [
                "1:1",
                "1:2",
                "1:3",
                "1:5"
            ],
            "correct": 2,
            "explanation": "A minimum 1:3 risk-reward ratio is recommended to ensure your winners outpace your losers over time."
        },
        "xp_reward": 30
    }
]

# Prop Firm Ads Data
PROP_FIRM_ADS = [
    {
        "id": "apex",
        "name": "Apex Trader Funding",
        "description": "Get funded up to $300K. No minimum trading days!",
        "url": "https://apextraderfunding.com",
        "discount": "Use code TRADELINGO for 80% off"
    },
    {
        "id": "topstep",
        "name": "TopStep",
        "description": "Trade the combine, get funded. Trusted by 100K+ traders.",
        "url": "https://topstep.com",
        "discount": "Start your journey today!"
    },
    {
        "id": "tradeify",
        "name": "Tradeify",
        "description": "Fast funding, keep up to 90% of profits.",
        "url": "https://tradeify.com",
        "discount": "Special offer for TradeLingo users"
    }
]

# ==================== AUTH ROUTES ====================

@api_router.post("/auth/register", response_model=UserResponse)
async def register(user_data: UserCreate):
    """Register a new user"""
    # Check if email already exists
    existing_user = await db.users.find_one({"email": user_data.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Check if username exists
    existing_username = await db.users.find_one({"username": user_data.username})
    if existing_username:
        raise HTTPException(status_code=400, detail="Username already taken")
    
    # Create new user
    user = User(
        username=user_data.username,
        email=user_data.email,
        password_hash=hash_password(user_data.password)
    )
    
    user_dict = user.model_dump()
    user_dict['created_at'] = user_dict['created_at'].isoformat()
    
    await db.users.insert_one(user_dict)
    
    logger.info(f"New user registered: {user_data.email}")
    return get_user_response(user_dict)

@api_router.post("/auth/login", response_model=UserResponse)
async def login(login_data: UserLogin):
    """Login user"""
    user = await db.users.find_one({"email": login_data.email})
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    if not verify_password(login_data.password, user['password_hash']):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    logger.info(f"User logged in: {login_data.email}")
    return get_user_response(user)

# ==================== USER ROUTES ====================

@api_router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: str):
    """Get user by ID"""
    user = await db.users.find_one({"id": user_id})
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return get_user_response(user)

# ==================== LESSON ROUTES ====================

@api_router.get("/lessons")
async def get_lessons(user_id: Optional[str] = None):
    """Get all lessons with optional user progress"""
    lessons = []
    completed_lessons = []
    
    if user_id:
        user = await db.users.find_one({"id": user_id})
        if user:
            completed_lessons = user.get('completed_lessons', [])
    
    for i, lesson in enumerate(LESSONS_DATA):
        # Determine if lesson is unlocked
        is_unlocked = False
        if i == 0:
            is_unlocked = True  # First lesson always unlocked
        elif i > 0:
            prev_lesson_id = LESSONS_DATA[i-1]['id']
            is_unlocked = prev_lesson_id in completed_lessons
        
        lessons.append({
            **lesson,
            "is_completed": lesson['id'] in completed_lessons,
            "is_unlocked": is_unlocked
        })
    
    return lessons

@api_router.get("/lessons/{lesson_id}")
async def get_lesson(lesson_id: str, user_id: Optional[str] = None):
    """Get a specific lesson"""
    lesson = next((l for l in LESSONS_DATA if l['id'] == lesson_id), None)
    
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    
    is_completed = False
    is_unlocked = True
    
    if user_id:
        user = await db.users.find_one({"id": user_id})
        if user:
            completed_lessons = user.get('completed_lessons', [])
            is_completed = lesson_id in completed_lessons
            
            # Check if previous lesson is completed
            lesson_index = LESSONS_DATA.index(lesson)
            if lesson_index > 0:
                prev_lesson_id = LESSONS_DATA[lesson_index - 1]['id']
                is_unlocked = prev_lesson_id in completed_lessons or is_completed
    
    return {
        **lesson,
        "is_completed": is_completed,
        "is_unlocked": is_unlocked
    }

@api_router.post("/lessons/{lesson_id}/complete")
async def complete_lesson(lesson_id: str, data: LessonComplete):
    """Complete a lesson and award XP"""
    lesson = next((l for l in LESSONS_DATA if l['id'] == lesson_id), None)
    
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    
    user = await db.users.find_one({"id": data.user_id})
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if already completed
    if lesson_id in user.get('completed_lessons', []):
        return {
            "message": "Lesson already completed",
            "xp_gained": 0,
            "total_xp": user['xp'],
            "level": user['level'],
            "rank": calculate_rank(user['xp'])
        }
    
    # Update user
    new_xp = user['xp'] + lesson['xp_reward']
    new_level = (new_xp // 100) + 1
    completed_lessons = user.get('completed_lessons', []) + [lesson_id]
    
    await db.users.update_one(
        {"id": data.user_id},
        {
            "$set": {
                "xp": new_xp,
                "level": new_level,
                "completed_lessons": completed_lessons
            }
        }
    )
    
    logger.info(f"User {data.user_id} completed lesson {lesson_id}, gained {lesson['xp_reward']} XP")
    
    return {
        "message": "Lesson completed!",
        "xp_gained": lesson['xp_reward'],
        "total_xp": new_xp,
        "level": new_level,
        "rank": calculate_rank(new_xp)
    }

# ==================== JOURNAL ROUTES ====================

@api_router.get("/journal/{user_id}")
async def get_journal_entries(user_id: str):
    """Get all journal entries for a user"""
    entries = await db.journal.find({"user_id": user_id}).sort("created_at", -1).to_list(1000)
    
    for entry in entries:
        if '_id' in entry:
            del entry['_id']
        if isinstance(entry.get('created_at'), str):
            entry['created_at'] = datetime.fromisoformat(entry['created_at'])
    
    return entries

@api_router.post("/journal")
async def create_journal_entry(entry_data: JournalCreate):
    """Create a new journal entry"""
    entry = JournalEntry(**entry_data.model_dump())
    
    entry_dict = entry.model_dump()
    entry_dict['created_at'] = entry_dict['created_at'].isoformat()
    
    await db.journal.insert_one(entry_dict)
    
    # Remove MongoDB's _id from response
    if '_id' in entry_dict:
        del entry_dict['_id']
    
    logger.info(f"New journal entry created for user {entry_data.user_id}")
    
    return entry_dict

@api_router.delete("/journal/{entry_id}")
async def delete_journal_entry(entry_id: str):
    """Delete a journal entry"""
    result = await db.journal.delete_one({"id": entry_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Entry not found")
    
    return {"message": "Entry deleted"}

# ==================== SUBSCRIPTION ROUTES ====================

@api_router.post("/subscription/upgrade")
async def upgrade_subscription(data: SubscriptionUpgrade):
    """Upgrade user subscription"""
    if data.plan not in ['standard', 'pro']:
        raise HTTPException(status_code=400, detail="Invalid plan")
    
    user = await db.users.find_one({"id": data.user_id})
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    await db.users.update_one(
        {"id": data.user_id},
        {"$set": {"subscription": data.plan}}
    )
    
    logger.info(f"User {data.user_id} upgraded to {data.plan}")
    
    return {"message": f"Upgraded to {data.plan}", "subscription": data.plan}

# ==================== PROP FIRM ADS ====================

@api_router.get("/ads/propfirms")
async def get_prop_firm_ads():
    """Get prop firm advertisements"""
    return PROP_FIRM_ADS

# ==================== INIT DATA ROUTE ====================

@api_router.post("/init-lessons")
async def init_lessons():
    """Initialize lessons in database (for reference)"""
    return {"message": "Lessons are stored in memory", "count": len(LESSONS_DATA)}

# ==================== SECURITY MODELS ====================

class PasswordChangeRequest(BaseModel):
    user_id: str
    current_password: str
    new_password: str
    confirm_password: str

class TwoFactorEnableRequest(BaseModel):
    user_id: str
    email: EmailStr

class TwoFactorVerifyRequest(BaseModel):
    user_id: str
    otp_code: str

class TwoFactorDisableRequest(BaseModel):
    user_id: str
    password: str

class Session(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    device_info: str = "Unknown Device"
    ip_address: str = "Unknown"
    location: str = "Unknown"
    is_current: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_active: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class SecurityLog(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    event_type: str  # password_change, login, logout, 2fa_enabled, 2fa_disabled, session_logout
    description: str
    ip_address: str = "Unknown"
    device_info: str = "Unknown"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class TwoFactorSettings(BaseModel):
    model_config = ConfigDict(extra="ignore")
    user_id: str
    is_enabled: bool = False
    backup_codes: List[str] = Field(default_factory=list)
    pending_otp: Optional[str] = None
    otp_expires_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# ==================== SECURITY HELPER FUNCTIONS ====================

import secrets
import random
from datetime import timedelta

def generate_otp() -> str:
    """Generate a 6-digit OTP code"""
    return ''.join([str(random.randint(0, 9)) for _ in range(6)])

def generate_backup_codes(count: int = 8) -> List[str]:
    """Generate backup codes for 2FA recovery"""
    return [secrets.token_hex(4).upper() for _ in range(count)]

async def log_security_event(user_id: str, event_type: str, description: str, ip_address: str = "Unknown", device_info: str = "Unknown"):
    """Log a security event"""
    log_entry = SecurityLog(
        user_id=user_id,
        event_type=event_type,
        description=description,
        ip_address=ip_address,
        device_info=device_info
    )
    log_dict = log_entry.model_dump()
    log_dict['created_at'] = log_dict['created_at'].isoformat()
    await db.security_logs.insert_one(log_dict)
    logger.info(f"Security event logged: {event_type} for user {user_id}")

async def create_session(user_id: str, device_info: str = "Web Browser", ip_address: str = "Unknown", is_current: bool = True) -> str:
    """Create a new session for user"""
    session = Session(
        user_id=user_id,
        device_info=device_info,
        ip_address=ip_address,
        is_current=is_current
    )
    session_dict = session.model_dump()
    session_dict['created_at'] = session_dict['created_at'].isoformat()
    session_dict['last_active'] = session_dict['last_active'].isoformat()
    await db.sessions.insert_one(session_dict)
    return session.id

# ==================== SECURITY ROUTES ====================

@api_router.post("/security/change-password")
async def change_password(data: PasswordChangeRequest):
    """Change user password"""
    # Validate new password confirmation
    if data.new_password != data.confirm_password:
        raise HTTPException(status_code=400, detail="New passwords do not match")
    
    # Validate password length
    if len(data.new_password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
    
    # Get user
    user = await db.users.find_one({"id": data.user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Verify current password
    if not verify_password(data.current_password, user['password_hash']):
        raise HTTPException(status_code=401, detail="Current password is incorrect")
    
    # Check new password is different
    if verify_password(data.new_password, user['password_hash']):
        raise HTTPException(status_code=400, detail="New password must be different from current password")
    
    # Update password
    new_hash = hash_password(data.new_password)
    await db.users.update_one(
        {"id": data.user_id},
        {"$set": {"password_hash": new_hash}}
    )
    
    # Log security event
    await log_security_event(
        user_id=data.user_id,
        event_type="password_change",
        description="Password was changed successfully"
    )
    
    logger.info(f"Password changed for user {data.user_id}")
    return {"message": "Password changed successfully"}

@api_router.post("/security/2fa/enable")
async def enable_2fa(data: TwoFactorEnableRequest):
    """Enable 2FA - sends OTP to email"""
    user = await db.users.find_one({"id": data.user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if already enabled
    existing_2fa = await db.two_factor.find_one({"user_id": data.user_id})
    if existing_2fa and existing_2fa.get('is_enabled'):
        raise HTTPException(status_code=400, detail="2FA is already enabled")
    
    # Generate OTP
    otp = generate_otp()
    otp_expires = datetime.now(timezone.utc) + timedelta(minutes=10)
    
    # Store or update 2FA settings
    if existing_2fa:
        await db.two_factor.update_one(
            {"user_id": data.user_id},
            {"$set": {
                "pending_otp": otp,
                "otp_expires_at": otp_expires.isoformat()
            }}
        )
    else:
        backup_codes = generate_backup_codes()
        two_fa = TwoFactorSettings(
            user_id=data.user_id,
            is_enabled=False,
            backup_codes=backup_codes,
            pending_otp=otp,
            otp_expires_at=otp_expires
        )
        two_fa_dict = two_fa.model_dump()
        two_fa_dict['created_at'] = two_fa_dict['created_at'].isoformat()
        two_fa_dict['otp_expires_at'] = two_fa_dict['otp_expires_at'].isoformat() if two_fa_dict['otp_expires_at'] else None
        await db.two_factor.insert_one(two_fa_dict)
    
    # In production, send OTP via email. For now, return it (demo purposes)
    logger.info(f"2FA OTP generated for user {data.user_id}: {otp}")
    
    return {
        "message": "OTP sent to your email",
        "otp_demo": otp,  # Remove in production - only for demo
        "expires_in_minutes": 10
    }

@api_router.post("/security/2fa/verify")
async def verify_2fa(data: TwoFactorVerifyRequest):
    """Verify OTP to complete 2FA setup"""
    two_fa = await db.two_factor.find_one({"user_id": data.user_id})
    if not two_fa:
        raise HTTPException(status_code=404, detail="2FA setup not initiated")
    
    # Check if OTP expired
    if two_fa.get('otp_expires_at'):
        expires_at = datetime.fromisoformat(two_fa['otp_expires_at'].replace('Z', '+00:00')) if isinstance(two_fa['otp_expires_at'], str) else two_fa['otp_expires_at']
        if datetime.now(timezone.utc) > expires_at:
            raise HTTPException(status_code=400, detail="OTP has expired. Please request a new one.")
    
    # Verify OTP
    if two_fa.get('pending_otp') != data.otp_code:
        raise HTTPException(status_code=400, detail="Invalid OTP code")
    
    # Enable 2FA
    await db.two_factor.update_one(
        {"user_id": data.user_id},
        {"$set": {
            "is_enabled": True,
            "pending_otp": None,
            "otp_expires_at": None
        }}
    )
    
    # Log security event
    await log_security_event(
        user_id=data.user_id,
        event_type="2fa_enabled",
        description="Two-factor authentication was enabled"
    )
    
    logger.info(f"2FA enabled for user {data.user_id}")
    return {
        "message": "2FA enabled successfully",
        "backup_codes": two_fa.get('backup_codes', [])
    }

@api_router.post("/security/2fa/disable")
async def disable_2fa(data: TwoFactorDisableRequest):
    """Disable 2FA with password verification"""
    user = await db.users.find_one({"id": data.user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Verify password
    if not verify_password(data.password, user['password_hash']):
        raise HTTPException(status_code=401, detail="Incorrect password")
    
    # Check if 2FA exists
    two_fa = await db.two_factor.find_one({"user_id": data.user_id})
    if not two_fa or not two_fa.get('is_enabled'):
        raise HTTPException(status_code=400, detail="2FA is not enabled")
    
    # Disable 2FA
    await db.two_factor.update_one(
        {"user_id": data.user_id},
        {"$set": {"is_enabled": False}}
    )
    
    # Log security event
    await log_security_event(
        user_id=data.user_id,
        event_type="2fa_disabled",
        description="Two-factor authentication was disabled"
    )
    
    logger.info(f"2FA disabled for user {data.user_id}")
    return {"message": "2FA disabled successfully"}

@api_router.get("/security/2fa/status/{user_id}")
async def get_2fa_status(user_id: str):
    """Get 2FA status for user"""
    two_fa = await db.two_factor.find_one({"user_id": user_id})
    if not two_fa:
        return {"is_enabled": False, "has_backup_codes": False}
    
    return {
        "is_enabled": two_fa.get('is_enabled', False),
        "has_backup_codes": len(two_fa.get('backup_codes', [])) > 0
    }

@api_router.get("/security/2fa/backup-codes/{user_id}")
async def get_backup_codes(user_id: str):
    """Get backup codes for 2FA recovery"""
    two_fa = await db.two_factor.find_one({"user_id": user_id})
    if not two_fa:
        raise HTTPException(status_code=404, detail="2FA not configured")
    
    return {"backup_codes": two_fa.get('backup_codes', [])}

@api_router.post("/security/2fa/regenerate-codes/{user_id}")
async def regenerate_backup_codes(user_id: str):
    """Regenerate backup codes"""
    two_fa = await db.two_factor.find_one({"user_id": user_id})
    if not two_fa:
        raise HTTPException(status_code=404, detail="2FA not configured")
    
    new_codes = generate_backup_codes()
    await db.two_factor.update_one(
        {"user_id": user_id},
        {"$set": {"backup_codes": new_codes}}
    )
    
    # Log security event
    await log_security_event(
        user_id=user_id,
        event_type="backup_codes_regenerated",
        description="2FA backup codes were regenerated"
    )
    
    return {"backup_codes": new_codes, "message": "Backup codes regenerated"}

@api_router.get("/security/sessions/{user_id}")
async def get_sessions(user_id: str):
    """Get all active sessions for user"""
    sessions = await db.sessions.find({"user_id": user_id}).sort("last_active", -1).to_list(100)
    
    for session in sessions:
        if '_id' in session:
            del session['_id']
    
    return sessions

@api_router.post("/security/sessions/create")
async def create_new_session(user_id: str, device_info: str = "Web Browser", ip_address: str = "Unknown"):
    """Create a new session (called during login)"""
    session_id = await create_session(user_id, device_info, ip_address, True)
    
    # Log security event
    await log_security_event(
        user_id=user_id,
        event_type="login",
        description=f"New login from {device_info}",
        ip_address=ip_address,
        device_info=device_info
    )
    
    return {"session_id": session_id}

@api_router.post("/security/sessions/logout-all/{user_id}")
async def logout_all_sessions(user_id: str):
    """Logout from all devices"""
    result = await db.sessions.delete_many({"user_id": user_id})
    
    # Log security event
    await log_security_event(
        user_id=user_id,
        event_type="logout_all",
        description=f"Logged out from all {result.deleted_count} sessions"
    )
    
    logger.info(f"User {user_id} logged out from all sessions")
    return {"message": f"Logged out from {result.deleted_count} sessions"}

@api_router.delete("/security/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a specific session"""
    session = await db.sessions.find_one({"id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    await db.sessions.delete_one({"id": session_id})
    
    # Log security event
    await log_security_event(
        user_id=session['user_id'],
        event_type="session_logout",
        description="Logged out from a specific session"
    )
    
    return {"message": "Session terminated"}

@api_router.get("/security/activity/{user_id}")
async def get_security_activity(user_id: str, limit: int = 50):
    """Get security activity log for user"""
    logs = await db.security_logs.find({"user_id": user_id}).sort("created_at", -1).to_list(limit)
    
    for log in logs:
        if '_id' in log:
            del log['_id']
    
    return logs

# ==================== CURRICULUM ROUTES (NEW LEARNING SYSTEM) ====================

from curriculum import (
    CURRICULUM_STRUCTURE,
    get_all_categories,
    get_category_by_id,
    generate_exercises_with_ai,
    generate_fallback_exercises
)

class ExerciseComplete(BaseModel):
    user_id: str
    exercise_id: str
    is_correct: bool

@api_router.get("/curriculum/tiers")
async def get_curriculum_tiers():
    """Get all curriculum tiers with categories"""
    result = []
    for tier_id, tier_data in CURRICULUM_STRUCTURE.items():
        result.append({
            "id": tier_id,
            "name": tier_data['name'],
            "order": tier_data['order'],
            "categories": tier_data['categories']
        })
    return sorted(result, key=lambda x: x['order'])

@api_router.get("/curriculum/categories")
async def get_categories():
    """Get all categories with metadata"""
    return get_all_categories()

@api_router.get("/curriculum/categories/{category_id}")
async def get_category(category_id: str):
    """Get a specific category"""
    category = get_category_by_id(category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return category

@api_router.get("/curriculum/categories/{category_id}/levels")
async def get_category_levels(category_id: str, user_id: Optional[str] = None):
    """Get all levels for a category with user progress"""
    category = get_category_by_id(category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    # Get user progress if user_id provided
    user_progress = {}
    if user_id:
        progress = await db.curriculum_progress.find_one({"user_id": user_id, "category_id": category_id})
        if progress:
            user_progress = progress.get('levels', {})
    
    levels = []
    for level_num in range(1, 11):
        level_key = str(level_num)
        level_progress = user_progress.get(level_key, {})
        completed_exercises = level_progress.get('completed', 0)
        
        # Level is unlocked if it's level 1 OR previous level has 10 completed
        is_unlocked = level_num == 1
        if level_num > 1:
            prev_level_progress = user_progress.get(str(level_num - 1), {})
            is_unlocked = prev_level_progress.get('completed', 0) >= 10
        
        levels.append({
            "level": level_num,
            "category_id": category_id,
            "total_exercises": 10,
            "completed_exercises": completed_exercises,
            "is_completed": completed_exercises >= 10,
            "is_unlocked": is_unlocked,
            "xp_per_exercise": 5 + (level_num * 2)
        })
    
    return levels

@api_router.get("/curriculum/categories/{category_id}/levels/{level}/exercises")
async def get_level_exercises(category_id: str, level: int, user_id: Optional[str] = None):
    """Get exercises for a specific level - generates if not cached"""
    category = get_category_by_id(category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    
    if level < 1 or level > 10:
        raise HTTPException(status_code=400, detail="Level must be between 1 and 10")
    
    # Check if exercises are cached in DB
    cache_key = f"{category_id}-level-{level}"
    cached = await db.curriculum_exercises.find_one({"cache_key": cache_key})
    
    if cached and cached.get('exercises'):
        exercises = cached['exercises']
    else:
        # Generate exercises
        logger.info(f"Generating exercises for {category_id} level {level}")
        exercises = await generate_exercises_with_ai(category_id, category['name'], level)
        
        # Cache the exercises
        await db.curriculum_exercises.update_one(
            {"cache_key": cache_key},
            {"$set": {
                "cache_key": cache_key,
                "category_id": category_id,
                "level": level,
                "exercises": exercises,
                "generated_at": datetime.now(timezone.utc).isoformat()
            }},
            upsert=True
        )
    
    # Add user completion status if user_id provided
    if user_id:
        progress = await db.curriculum_progress.find_one({"user_id": user_id, "category_id": category_id})
        completed_ids = []
        if progress:
            level_progress = progress.get('levels', {}).get(str(level), {})
            completed_ids = level_progress.get('completed_exercises', [])
        
        for ex in exercises:
            ex['is_completed'] = ex.get('id') in completed_ids
    
    return exercises

class ExerciseImageUpdate(BaseModel):
    exercise_id: str
    image_url: str

@api_router.put("/curriculum/exercises/{exercise_id}/image")
async def update_exercise_image(exercise_id: str, data: ExerciseImageUpdate):
    """Update the image URL for a specific exercise"""
    # Parse exercise ID: category-Llevel-Eexercise (e.g., candlesticks-L1-E1)
    parts = exercise_id.split('-')
    if len(parts) < 3:
        raise HTTPException(status_code=400, detail="Invalid exercise ID format")
    
    category_id = '-'.join(parts[:-2])
    level_part = parts[-2]
    exercise_part = parts[-1]
    
    if not level_part.startswith('L') or not exercise_part.startswith('E'):
        raise HTTPException(status_code=400, detail="Invalid exercise ID format")
    
    level = int(level_part[1:])
    exercise_num = int(exercise_part[1:])
    
    cache_key = f"{category_id}-level-{level}"
    
    # Get cached exercises
    cached = await db.curriculum_exercises.find_one({"cache_key": cache_key})
    if not cached or not cached.get('exercises'):
        raise HTTPException(status_code=404, detail="Exercises not found. Generate them first by accessing the level.")
    
    exercises = cached['exercises']
    
    # Find and update the specific exercise
    updated = False
    for ex in exercises:
        if ex.get('id') == exercise_id or ex.get('exercise_number') == exercise_num:
            ex['image_url'] = data.image_url
            ex['custom_image'] = True
            updated = True
            break
    
    if not updated:
        raise HTTPException(status_code=404, detail=f"Exercise {exercise_id} not found")
    
    # Save back to database
    await db.curriculum_exercises.update_one(
        {"cache_key": cache_key},
        {"$set": {"exercises": exercises, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    logger.info(f"Updated image for exercise {exercise_id}")
    return {"message": "Image updated successfully", "exercise_id": exercise_id, "image_url": data.image_url}

@api_router.get("/curriculum/exercises/{exercise_id}")
async def get_single_exercise(exercise_id: str):
    """Get a single exercise by ID"""
    parts = exercise_id.split('-')
    if len(parts) < 3:
        raise HTTPException(status_code=400, detail="Invalid exercise ID format")
    
    category_id = '-'.join(parts[:-2])
    level_part = parts[-2]
    
    if not level_part.startswith('L'):
        raise HTTPException(status_code=400, detail="Invalid exercise ID format")
    
    level = int(level_part[1:])
    cache_key = f"{category_id}-level-{level}"
    
    cached = await db.curriculum_exercises.find_one({"cache_key": cache_key})
    if not cached or not cached.get('exercises'):
        raise HTTPException(status_code=404, detail="Exercise not found")
    
    for ex in cached['exercises']:
        if ex.get('id') == exercise_id:
            return ex
    
    raise HTTPException(status_code=404, detail="Exercise not found")

@api_router.post("/curriculum/exercises/complete")
async def complete_exercise(data: ExerciseComplete):
    """Mark an exercise as complete and award XP"""
    # Parse exercise ID: category-Llevel-Eexercise
    parts = data.exercise_id.split('-')
    if len(parts) < 3:
        raise HTTPException(status_code=400, detail="Invalid exercise ID format")
    
    category_id = '-'.join(parts[:-2])  # Handle category IDs with hyphens
    level_part = parts[-2]  # e.g., "L1"
    
    if not level_part.startswith('L'):
        raise HTTPException(status_code=400, detail="Invalid exercise ID format")
    
    level = int(level_part[1:])
    
    # Get user
    user = await db.users.find_one({"id": data.user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Get or create progress document
    progress = await db.curriculum_progress.find_one({"user_id": data.user_id, "category_id": category_id})
    
    if not progress:
        progress = {
            "user_id": data.user_id,
            "category_id": category_id,
            "levels": {},
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    
    level_key = str(level)
    if level_key not in progress.get('levels', {}):
        progress['levels'] = progress.get('levels', {})
        progress['levels'][level_key] = {
            "completed": 0,
            "completed_exercises": [],
            "correct_count": 0
        }
    
    level_progress = progress['levels'][level_key]
    
    # Check if already completed
    if data.exercise_id in level_progress.get('completed_exercises', []):
        return {
            "message": "Exercise already completed",
            "xp_gained": 0,
            "total_xp": user['xp'],
            "level_completed": level_progress['completed'],
            "is_level_complete": level_progress['completed'] >= 10
        }
    
    # Mark as complete
    level_progress['completed_exercises'] = level_progress.get('completed_exercises', []) + [data.exercise_id]
    level_progress['completed'] = len(level_progress['completed_exercises'])
    if data.is_correct:
        level_progress['correct_count'] = level_progress.get('correct_count', 0) + 1
    
    # Calculate XP (only if correct)
    xp_reward = (5 + (level * 2)) if data.is_correct else 2  # Partial XP for wrong answers
    
    # Update user XP
    new_xp = user['xp'] + xp_reward
    new_level = (new_xp // 100) + 1
    
    await db.users.update_one(
        {"id": data.user_id},
        {"$set": {"xp": new_xp, "level": new_level}}
    )
    
    # Update progress
    progress['levels'][level_key] = level_progress
    progress['updated_at'] = datetime.now(timezone.utc).isoformat()
    
    await db.curriculum_progress.update_one(
        {"user_id": data.user_id, "category_id": category_id},
        {"$set": progress},
        upsert=True
    )
    
    logger.info(f"User {data.user_id} completed exercise {data.exercise_id}, XP: +{xp_reward}")
    
    return {
        "message": "Exercise completed!",
        "xp_gained": xp_reward,
        "total_xp": new_xp,
        "user_level": new_level,
        "level_completed": level_progress['completed'],
        "is_level_complete": level_progress['completed'] >= 10,
        "is_correct": data.is_correct,
        "rank": calculate_rank(new_xp)
    }

@api_router.get("/curriculum/progress/{user_id}")
async def get_user_curriculum_progress(user_id: str):
    """Get overall curriculum progress for a user"""
    progress_docs = await db.curriculum_progress.find({"user_id": user_id}).to_list(100)
    
    result = {}
    for doc in progress_docs:
        if '_id' in doc:
            del doc['_id']
        category_id = doc['category_id']
        
        total_completed = 0
        for level_data in doc.get('levels', {}).values():
            total_completed += level_data.get('completed', 0)
        
        result[category_id] = {
            "category_id": category_id,
            "levels_progress": doc.get('levels', {}),
            "total_completed": total_completed,
            "total_exercises": 100,  # 10 levels × 10 exercises
            "completion_percentage": (total_completed / 100) * 100
        }
    
    return result

@api_router.get("/curriculum/progress/{user_id}/{category_id}")
async def get_category_progress(user_id: str, category_id: str):
    """Get progress for a specific category"""
    progress = await db.curriculum_progress.find_one({"user_id": user_id, "category_id": category_id})
    
    if not progress:
        return {
            "category_id": category_id,
            "levels_progress": {},
            "total_completed": 0,
            "total_exercises": 100
        }
    
    if '_id' in progress:
        del progress['_id']
    
    total_completed = 0
    for level_data in progress.get('levels', {}).values():
        total_completed += level_data.get('completed', 0)
    
    return {
        "category_id": category_id,
        "levels_progress": progress.get('levels', {}),
        "total_completed": total_completed,
        "total_exercises": 100
    }

# ==================== ROOT & HEALTH ====================

@api_router.get("/")
async def root():
    return {"message": "TradeLingo API", "version": "1.0.0"}

@api_router.get("/health")
async def health_check():
    return {"status": "healthy"}

# ==================== INTERACTIVE CHART EXERCISES ====================

from interactive_exercises import get_interactive_exercises, validate_click_answer

class InteractiveAnswerSubmit(BaseModel):
    user_id: str
    exercise_id: str
    clicked_price: float
    clicked_time: Optional[str] = None
    zone_high: Optional[float] = None  # For FVG drawing
    zone_low: Optional[float] = None   # For FVG drawing

@api_router.get("/interactive/exercises/{category_id}/level/{level}")
async def get_interactive_level_exercises(category_id: str, level: int, user_id: Optional[str] = None):
    """Get interactive chart exercises for a category and level"""
    if level < 1 or level > 10:
        raise HTTPException(status_code=400, detail="Level must be between 1 and 10")
    
    # Check cache first
    cache_key = f"interactive-{category_id}-level-{level}"
    cached = await db.interactive_exercises.find_one({"cache_key": cache_key})
    
    if cached and cached.get("exercises"):
        exercises = cached["exercises"]
    else:
        # Generate exercises
        exercises = get_interactive_exercises(category_id, level)
        
        # Cache them
        await db.interactive_exercises.update_one(
            {"cache_key": cache_key},
            {"$set": {
                "cache_key": cache_key,
                "category_id": category_id,
                "level": level,
                "exercises": exercises,
                "generated_at": datetime.now(timezone.utc).isoformat()
            }},
            upsert=True
        )
    
    # Add user progress if user_id provided
    if user_id:
        progress = await db.interactive_progress.find_one({
            "user_id": user_id,
            "category_id": category_id
        })
        completed_ids = []
        if progress:
            level_progress = progress.get("levels", {}).get(str(level), {})
            completed_ids = level_progress.get("completed_exercises", [])
        
        for ex in exercises:
            ex["is_completed"] = ex.get("id") in completed_ids
    
    return exercises

@api_router.post("/interactive/exercises/submit")
async def submit_interactive_answer(data: InteractiveAnswerSubmit):
    """Submit an answer for an interactive exercise"""
    import re
    
    # Parse exercise ID - format: category_id-L{level}-E{num}
    # Example: smc_entry_models-L1-E1 or candlesticks-L1-E1
    match = re.match(r'^(.+)-L(\d+)-E(\d+)$', data.exercise_id)
    if not match:
        raise HTTPException(status_code=400, detail=f"Invalid exercise ID format: {data.exercise_id}")
    
    category_id = match.group(1)
    level = int(match.group(2))
    
    # Get the exercise
    cache_key = f"interactive-{category_id}-level-{level}"
    cached = await db.interactive_exercises.find_one({"cache_key": cache_key})
    
    if not cached:
        raise HTTPException(status_code=404, detail="Exercise not found")
    
    exercise = next((e for e in cached["exercises"] if e["id"] == data.exercise_id), None)
    if not exercise:
        raise HTTPException(status_code=404, detail="Exercise not found")
    
    # Validate the answer (with optional zone data for FVG)
    result = validate_click_answer(
        exercise, 
        data.clicked_price, 
        data.clicked_time,
        zone_high=data.zone_high,
        zone_low=data.zone_low
    )
    
    # Update user progress
    user = await db.users.find_one({"id": data.user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    xp_gained = 0
    if result["is_correct"]:
        # Get or create progress
        progress = await db.interactive_progress.find_one({
            "user_id": data.user_id,
            "category_id": category_id
        })
        
        if not progress:
            progress = {
                "user_id": data.user_id,
                "category_id": category_id,
                "levels": {}
            }
        
        level_key = str(level)
        if level_key not in progress.get("levels", {}):
            progress["levels"] = progress.get("levels", {})
            progress["levels"][level_key] = {
                "completed": 0,
                "completed_exercises": []
            }
        
        level_progress = progress["levels"][level_key]
        
        # Check if not already completed
        if data.exercise_id not in level_progress.get("completed_exercises", []):
            level_progress["completed_exercises"] = level_progress.get("completed_exercises", []) + [data.exercise_id]
            level_progress["completed"] = len(level_progress["completed_exercises"])
            
            # Award XP
            xp_gained = exercise.get("xp_reward", 10)
            new_xp = user["xp"] + xp_gained
            new_level = (new_xp // 100) + 1
            
            await db.users.update_one(
                {"id": data.user_id},
                {"$set": {"xp": new_xp, "level": new_level}}
            )
            
            # Save progress
            await db.interactive_progress.update_one(
                {"user_id": data.user_id, "category_id": category_id},
                {"$set": progress},
                upsert=True
            )
    
    return {
        **result,
        "xp_gained": xp_gained,
        "exercise_id": data.exercise_id
    }

@api_router.get("/interactive/progress/{user_id}")
async def get_interactive_progress(user_id: str):
    """Get user's interactive exercise progress"""
    progress_docs = await db.interactive_progress.find({"user_id": user_id}).to_list(100)
    
    result = {}
    for doc in progress_docs:
        if "_id" in doc:
            del doc["_id"]
        category_id = doc.get("category_id")
        if category_id:
            total_completed = sum(
                level_data.get("completed", 0)
                for level_data in doc.get("levels", {}).values()
            )
            result[category_id] = {
                "levels": doc.get("levels", {}),
                "total_completed": total_completed,
                "completion_percentage": (total_completed / 100) * 100
            }
    
    return result

# Include the router in the main app
app.include_router(api_router)

# Mount static files AFTER router so images are served at /api/static/images/
app.mount("/api/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
