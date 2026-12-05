import asyncio
import math
import os
import re
from typing import Optional
import urllib.parse
import aiohttp
from aiohttp import web
import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
TOMTOM_API_KEY = os.getenv("TOMTOM_API_KEY")

HEADERS = {"User-Agent": "HazmatHaulinRoadCheckBot/1.0 (discord-trucking-bot)"}

STATE_511 = {
    "AL": "https://algotraffic.com/", "AK": "https://511.alaska.gov/", "AZ": "https://www.az511.com/",
    "AR": "https://www.idrivearkansas.com/", "CA": "https://quickmap.dot.ca.gov/", "CO": "https://www.cotrip.org/",
    "CT": "https://ctroads.org/", "DE": "https://deldot.gov/map/", "FL": "https://fl511.com/",
    "GA": "https://511ga.org/", "HI": "https://hidot.hawaii.gov/", "ID": "https://511.idaho.gov/",
    "IL": "https://www.gettingaroundillinois.com/", "IN": "https://511in.org/", "IA": "https://www.511ia.org/",
    "KS": "https://www.kandrive.gov/", "KY": "https://goky.ky.gov/", "LA": "https://www.511la.org/",
    "ME": "https://newengland511.org/", "MD": "https://chart.maryland.gov/", "MA": "https://mass511.com/",
    "MI": "https://mdotjboss.state.mi.us/MiDrive/map", "MN": "https://511mn.org/", "MS": "https://www.mdottraffic.com/",
    "MO": "https://traveler.modot.org/", "MT": "https://www.511mt.net/", "NE": "https://new.511.nebraska.gov/",
    "NV": "https://www.nvroads.com/", "NH": "https://newengland511.org/", "NJ": "https://511nj.org/",
    "NM": "https://www.nmroads.com/", "NY": "https://511ny.org/", "NC": "https://drivenc.gov/",
    "ND": "https://travel.dot.nd.gov/", "OH": "https://www.ohgo.com/", "OK": "https://www.oktraffic.org/",
    "OR": "https://www.tripcheck.com/", "PA": "https://www.511pa.com/", "RI": "https://www.dot.ri.gov/travel/",
    "SC": "https://www.511sc.org/", "SD": "https://www.sd511.org/", "TN": "https://smartway.tn.gov/",
    "TX": "https://drivetexas.org/", "UT": "https://www.udottraffic.utah.gov/", "VT": "https://newengland511.org/",
    "VA": "https://www.511virginia.org/", "WA": "https://wsdot.com/Travel/Real-time/Map/", "WV": "https://wv511.org/",
    "WI": "https://511wi.gov/", "WY": "https://www.wyoroad.info/"
}

CHAIN_LAWS = {
    "CO": "Sept 1 – May 31: Carry chains on I-70 (MM 133–259). Code 18 requires chains on 4 drive tires; also enforced on US-40, US-50, US-550.",
    "CA": "R1/R2/R3 active on I-80 (Donner) & US-50 (Echo Summit) when posted. Carry Nov–Apr; 25–30 MPH max when chained.",
    "WA": "Nov 1 – Apr 1: Carry chains on I-90 (Snoqualmie), I-82, US-2, US-12. Required when signs posted.",
    "OR": "Required when signs posted (Oct–Apr) on I-5, I-84, US-20, US-26, US-97. Chain drive & trailer axles per ODOT chart.",
    "WY": "Level 1 (chains/snow tires) or Level 2 (chains on drive axles) enforced dynamically on I-80, I-25, US-14, US-26.",
    "UT": "Oct 1 – Apr 30: Carry chains for UDOT 'Chains Required' passes (I-80 Parleys, I-15, I-70, US-6, US-40) when active.",
    "MT": "Mandatory when MDT signs active on passes (I-90 Lookout/Homestake/Bozeman, US-2, US-191). Carry Oct–Apr.",
    "ID": "Required when ITD flashing signs active on Lookout Pass (I-90), 4th of July Pass, US-12, and US-95.",
    "NV": "Required on I-80 (Gold Run/Pequop) and US-50 (Spooner/Austin) when NDOT signs active.",
    "PA": "PennDOT Tiers 1–4: Bans empty/light trailers or requires chains during winter storms on I-80, I-81, I-76 & US routes.",
    "VA": "Required on I-77 (Fancy Gap), I-81/I-64 grades & US-58/US-460 only when VDOT emergency signs active.",
    "WV": "Mandatory on I-77 (WV Turnpike), I-68 & US-48 (Corridor H) when WVDOH winter emergency signs posted.",
    "NC": "Required on I-40 (Pigeon River Gorge), I-26 & US-19/US-23 grades when NCDOT emergency signs posted."
}

US_STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California",
    "CO": "Colorado", "CT": "Connecticut", "DE": "Delaware", "FL": "Florida", "GA": "Georgia",
    "HI": "Hawaii", "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa",
    "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana", "ME": "Maine", "MD": "Maryland",
    "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi", "MO": "Missouri",
    "MT": "Montana", "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey",
    "NM": "New Mexico", "NY": "New York", "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio",
    "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina",
    "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont",
    "VA": "Virginia", "WA": "Washington", "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming"
}

HAZMAT_DB = {
    "1005": {
        "name": "Ammonia, anhydrous",
        "class": "2.2 (Non-Flammable Gas) / 2.3 (Toxic Inhalation)",
        "erg": "125",
        "placard": "Non-Flammable Gas / Inhalation Hazard",
        "isolation": "Isolate 100m (330 ft) all directions; large spill downwind 0.6–3.4 mi.",
        "notes": "Corrosive vapors; water spray reduces vapor cloud."
    },
    "1017": {
        "name": "Chlorine",
        "class": "2.3 (Toxic Gas) / 5.1 / 8",
        "erg": "124",
        "placard": "Poison Gas (Inhalation Hazard)",
        "isolation": "Isolate 60m (200 ft) all directions; large spill downwind 1.5–4.7 mi.",
        "notes": "Heavier than air; collects in low-lying areas."
    },
    "1075": {
        "name": "Petroleum gases, liquefied (LPG / Propane)",
        "class": "2.1 (Flammable Gas)",
        "erg": "115",
        "placard": "Flammable Gas",
        "isolation": "Isolate 100m (330 ft); tank fire isolate 1,600m (1 mile).",
        "notes": "BLEVE hazard if tank is exposed to direct flame."
    },
    "1202": {
        "name": "Diesel fuel / Gas oil / Heating oil, light",
        "class": "3 (Flammable / Combustible Liquid)",
        "erg": "128",
        "placard": "Flammable / Combustible (1202)",
        "isolation": "Isolate 50m (150 ft); tank fire isolate 800m (1/2 mile).",
        "notes": "Prevent runoff into waterways and storm sewers."
    },
    "1203": {
        "name": "Gasoline / Motor spirit / Petrol",
        "class": "3 (Flammable Liquid)",
        "erg": "128",
        "placard": "Flammable (1203)",
        "isolation": "Isolate 50m (150 ft); tank fire isolate 800m (1/2 mile).",
        "notes": "Vapors heavier than air; flashback hazard from ignition sources."
    },
    "1263": {
        "name": "Paint or Paint related material",
        "class": "3 (Flammable Liquid)",
        "erg": "128",
        "placard": "Flammable",
        "isolation": "Isolate 50m (150 ft); tank fire isolate 800m (1/2 mile).",
        "notes": "Use alcohol-resistant foam or dry chemical for fire."
    },
    "1789": {
        "name": "Hydrochloric acid",
        "class": "8 (Corrosive)",
        "erg": "157",
        "placard": "Corrosive",
        "isolation": "Isolate 50m (150 ft); spill downwind 0.2–1.1 mi.",
        "notes": "Reacts with metals to release flammable hydrogen gas."
    },
    "1805": {
        "name": "Phosphoric acid, solution",
        "class": "8 (Corrosive)",
        "erg": "154",
        "placard": "Corrosive",
        "isolation": "Isolate 50m (150 ft); fire isolate 800m (1/2 mile).",
        "notes": "Non-combustible; contact causes severe skin/eye burns."
    },
    "1824": {
        "name": "Sodium hydroxide solution (Caustic soda)",
        "class": "8 (Corrosive)",
        "erg": "154",
        "placard": "Corrosive",
        "isolation": "Isolate 50m (150 ft); fire isolate 800m (1/2 mile).",
        "notes": "Generates heat when mixed with water or acids."
    },
    "1830": {
        "name": "Sulfuric acid (with >51% acid)",
        "class": "8 (Corrosive)",
        "erg": "137",
        "placard": "Corrosive",
        "isolation": "Isolate 50m (150 ft); fire isolate 800m (1/2 mile).",
        "notes": "DO NOT use water directly on spilled acid (violent heat reaction)."
    },
    "1993": {
        "name": "Flammable liquid, n.o.s.",
        "class": "3 (Flammable Liquid)",
        "erg": "128",
        "placard": "Flammable",
        "isolation": "Isolate 50m (150 ft); tank fire isolate 800m (1/2 mile).",
        "notes": "Check shipping paper technical name in parentheses."
    },
    "2794": {
        "name": "Batteries, wet, filled with acid",
        "class": "8 (Corrosive)",
        "erg": "154",
        "placard": "Corrosive",
        "isolation": "Isolate 25m (75 ft); fire isolate 800m (1/2 mile).",
        "notes": "Electrolyte is sulfuric acid; keep upright and dry."
    },
    "3082": {
        "name": "Environmentally hazardous substance, liquid, n.o.s.",
        "class": "9 (Miscellaneous)",
        "erg": "171",
        "placard": "Class 9",
        "isolation": "Isolate 25m (75 ft); fire isolate 800m (1/2 mile).",
        "notes": "Dike spill to prevent contamination of soil/waterways."
    },
    "3264": {
        "name": "Corrosive liquid, acidic, inorganic, n.o.s.",
        "class": "8 (Corrosive)",
        "erg": "154",
        "placard": "Corrosive",
        "isolation": "Isolate 50m (150 ft); fire isolate 800m (1/2 mile).",
        "notes": "Check shipping paper for exact chemical constituent."
    },
    "3480": {
        "name": "Lithium ion batteries",
        "class": "9 (Miscellaneous)",
        "erg": "147",
        "placard": "Class 9 (Lithium Battery)",
        "isolation": "Isolate 25m (75 ft); fire isolate 800m (1/2 mile).",
        "notes": "Thermal runaway/re-ignition risk; cool with large amounts of water."
    }
}

MAJOR_TRUCK_STOP_REGEX = (
    r"Pilot|Flying J|Love's|Loves|TravelCenters|Travel Centers|\bTA\b|\bTA Express\b|"
    r"Petro|Sapp Bros|Ambest|Roady's|Roadys|One9|Bosselmann|Iowa 80|Kenly 95|"
    r"Little America|Jubitz|Town Pump|Maverik.*Truck|Coffee Cup Fuel"
)

MAJOR_CHAIN_KEYWORDS = (
    "pilot", "flying j", "love's", "loves", "travelcenters", "travel center",
    "ta ", "ta-", "ta express", "petro", "sapp bros", "ambest", "roady's",
    "roadys", "one9", "bosselmann", "iowa 80", "kenly 95", "little america",
    "jubitz", "town pump", "coffee cup"
)

TRUCK_WASH_REGEX = (
    r"Blue Beacon|Streakin.*Beacon|Truck Wash|Trailer Wash|Washout|Wash Out|"
    r"Danny's.*Wash|Eagle.*Truck Wash|Pride.*Truck Wash|Speedco.*Wash|Boss.*Wash|"
    r"Tank.*Wash|Reefer.*Wash|Fleet Wash"
)

TRUCK_WASH_KEYWORDS = (
    "blue beacon", "streakin", "truck wash", "trailer wash", "washout",
    "wash out", "tank wash", "reefer wash", "fleet wash", "semi wash",
    "tractor wash", "danny's", "dannys", "truckomat"
)

DIR_CONFIG = {
    "Northbound": {"abbr": "NB", "opp_tokens": {"S", "SB", "SOUTH", "SOUTHBOUND"}, "bearing": 0, "dlat": 0.06, "dlon": 0.0},
    "Southbound": {"abbr": "SB", "opp_tokens": {"N", "NB", "NORTH", "NORTHBOUND"}, "bearing": 180, "dlat": -0.06, "dlon": 0.0},
    "Eastbound":  {"abbr": "EB", "opp_tokens": {"W", "WB", "WEST", "WESTBOUND"}, "bearing": 90, "dlat": 0.0, "dlon": 0.08},
    "Westbound":  {"abbr": "WB", "opp_tokens": {"E", "EB", "EAST", "EASTBOUND"}, "bearing": 270, "dlat": 0.0, "dlon": -0.08},
}

WIND_BEARINGS = {
    "N": 0, "NNE": 22.5, "NE": 45, "ENE": 67.5,
    "E": 90, "ESE": 112.5, "SE": 135, "SSE": 157.5,
    "S": 180, "SSW": 202.5, "SW": 225, "WSW": 247.5,
    "W": 270, "WNW": 292.5, "NW": 315, "NNW": 337.5
}

FRC_LABELS = {
    "FRC0": "Interstate / Freeway",
    "FRC1": "Major Highway",
    "FRC2": "Principal Arterial",
    "FRC3": "Secondary Highway",
    "FRC4": "Connecting Road",
    "FRC5": "Local Road",
    "FRC6": "Local Street"
}

FRC_PRIORITY = {"FRC0": 0, "FRC1": 1, "FRC2": 2, "FRC3": 3, "FRC4": 4, "FRC5": 5, "FRC6": 6}


def format_route(raw_route: str) -> str:
    cleaned = raw_route.strip().upper()
    if re.fullmatch(r"\d+[A-Z]?", cleaned):
        return f"I-{cleaned}"
    cleaned = re.sub(r"^(US|U\.S\.|RTE|ROUTE)\s*-?\s*(\d+[A-Z]?)$", r"US-\2", cleaned)
    cleaned = re.sub(r"^(I|INT|INTERSTATE)\s*-?\s*(\d+[A-Z]?)$", r"I-\2", cleaned)
    cleaned = re.sub(r"^(SR|ST|STATE)\s*-?\s*(\d+[A-Z]?)$", r"SR-\2", cleaned)
    return cleaned


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 3958.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def is_major_truck_stop(name: str, brand: str = "") -> bool:
    combined = f" {name} {brand} ".lower()
    if any(kw in combined for kw in MAJOR_CHAIN_KEYWORDS):
        return True
    return bool(re.search(r"\bTA\b", f"{name} {brand}"))


def is_opposite_direction_only(roads: list, direction: str) -> bool:
    opp_tokens = DIR_CONFIG[direction]["opp_tokens"]
    if not roads:
        return False
    tagged_opposite = 0
    for r in roads:
        tokens = set(re.findall(r"[A-Z]+", r.upper()))
        if tokens & opp_tokens:
            tagged_opposite += 1
        else:
            return False
    return tagged_opposite == len(roads)


def analyze_wind_impact(travel_dir: str, wind_dir_str: str, wind_speed_str: str) -> str:
    w_deg = WIND_BEARINGS.get(wind_dir_str.strip().upper())
    t_deg = DIR_CONFIG[travel_dir]["bearing"]
    abbr = DIR_CONFIG[travel_dir]["abbr"]
    if w_deg is None:
        return ""

    diff = abs((w_deg - t_deg + 180) % 360 - 180)
    nums = [int(n) for n in re.findall(r"\d+", wind_speed_str)]
    max_mph = max(nums) if nums else 0

    if diff <= 35:
        impact = "Headwind"
    elif diff >= 145:
        impact = "Tailwind"
    elif 55 <= diff <= 125:
        impact = "⚠️ **Direct Crosswind**" if max_mph >= 25 else "Crosswind"
    else:
        impact = "⚠️ **Quartering Crosswind**" if max_mph >= 25 else "Quartering wind"

    if max_mph >= 30 and 45 <= diff <= 135:
        impact += " *(High-profile caution)*"
    return f"\n🧭 **{abbr} Impact:** {impact}"


def parse_hours_input(raw: str) -> Optional[float]:
    cleaned = raw.strip()
    if ":" in cleaned:
        parts = cleaned.split(":")
        if len(parts) != 2:
            return None
        try:
            hrs = int(parts[0])
            mins = int(parts[1])
            if hrs < 0 or mins < 0 or mins >= 60:
                return None
            return hrs + (mins / 60.0)
        except ValueError:
            return None
    try:
        val = float(cleaned)
        return val if val >= 0 else None
    except ValueError:
        return None


def fmt_hm(hours: float) -> str:
    total_mins = max(0, int(round(hours * 60)))
    h, m = divmod(total_mins, 60)
    return f"{h}:{m:02d}"


class DotLinkView(discord.ui.View):
    def __init__(self, state: str, url: str):
        super().__init__()
        self.add_item(discord.ui.Button(label=f"Open {state} 511 DOT Map", url=url, style=discord.ButtonStyle.link))


class RoadCheckBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        try:
            synced = await self.tree.sync()
            print(f"Synced {len(synced)} slash command(s).")
        except discord.HTTPException as e:
            if e.status == 429:
                print("⚠️ Shared-IP 429 on command sync. Skipping sync for now.")
            else:
                raise


bot = RoadCheckBot()


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} (ID: {bot.user.id})")
    print("RoadCheck Bot is online and ready!")


async def geocode_location(session: aiohttp.ClientSession, route: str, city: str, state: str):
    city_lat, city_lon = None, None

    if TOMTOM_API_KEY:
        q_city = urllib.parse.quote(f"{city}, {state}")
        tt_city_url = f"https://api.tomtom.com/search/2/geocode/{q_city}.json?key={TOMTOM_API_KEY}&countrySet=US&limit=1"
        async with session.get(tt_city_url) as resp:
            if resp.status == 200:
                data = await resp.json()
                results = data.get("results", [])
                if results:
                    pos = results[0]["position"]
                    city_lat, city_lon = float(pos["lat"]), float(pos["lon"])

        if city_lat and city_lon:
            q_rte = urllib.parse.quote(f"{route}")
            tt_rte_url = (
                f"https://api.tomtom.com/search/2/search/{q_rte}.json"
                f"?key={TOMTOM_API_KEY}&countrySet=US&lat={city_lat}&lon={city_lon}&radius=25000&idxSet=Str&limit=5"
            )
            async with session.get(tt_rte_url) as r_resp:
                if r_resp.status == 200:
                    r_data = await r_resp.json()
                    for item in r_data.get("results", []):
                        street = item.get("address", {}).get("streetName", "").upper()
                        route_num = "".join(re.findall(r"\d+", route))
                        if route_num and route_num in street:
                            r_pos = item["position"]
                            return float(r_pos["lat"]), float(r_pos["lon"]), city_lat, city_lon

            return city_lat, city_lon, city_lat, city_lon

    om_q = urllib.parse.quote(city)
    om_url = f"https://geocoding-api.open-meteo.com/v1/search?name={om_q}&count=10&language=en&format=json"
    full_state = US_STATES.get(state.upper(), "").lower()
    async with session.get(om_url) as resp:
        if resp.status == 200:
            data = await resp.json()
            for r in data.get("results", []):
                if r.get("country_code") == "US" and r.get("admin1", "").lower() == full_state:
                    lat, lon = float(r["latitude"]), float(r["longitude"])
                    return lat, lon, lat, lon
    return None


async def get_nws_weather(session: aiohttp.ClientSession, lat: float, lon: float, direction: str):
    weather_info = "Unavailable"
    alerts_info = "✅ None active"
    try:
        async with session.get(f"https://api.weather.gov/points/{lat:.4f},{lon:.4f}", headers=HEADERS) as resp:
            if resp.status == 200:
                pt = await resp.json()
                forecast_url = pt["properties"]["forecast"]
                async with session.get(forecast_url, headers=HEADERS) as f_resp:
                    if f_resp.status == 200:
                        f_data = await f_resp.json()
                        p = f_data["properties"]["periods"][0]
                        impact_note = analyze_wind_impact(direction, p["windDirection"], p["windSpeed"])
                        weather_info = (
                            f"**{p['temperature']}°F** • {p['shortForecast']}\n"
                            f"💨 Wind: **{p['windSpeed']} {p['windDirection']}**"
                            f"{impact_note}"
                        )
        async with session.get(f"https://api.weather.gov/alerts/active?point={lat:.4f},{lon:.4f}", headers=HEADERS) as a_resp:
            if a_resp.status == 200:
                a_data = await a_resp.json()
                features = a_data.get("features", [])
                if features:
                    titles = [f["properties"]["event"] for f in features[:3]]
                    alerts_info = "⚠️ **" + "**\n⚠️ **".join(titles) + "**"
    except Exception:
        pass
    return weather_info, alerts_info


async def get_tomtom_traffic(session: aiohttp.ClientSession, rte_lat: float, rte_lon: float, direction: str, route: str):
    if not TOMTOM_API_KEY:
        return "TomTom API key missing in .env"
    try:
        cfg = DIR_CONFIG[direction]
        ahead_lat = rte_lat + cfg["dlat"]
        ahead_lon = rte_lon + cfg["dlon"]

        offsets = [(0.0, 0.0), (0.02, 0.0), (-0.02, 0.0), (0.0, 0.025), (0.0, -0.025)]
        best_seg = None
        for dlat, dlon in offsets:
            flow_url = (
                f"https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/8/json"
                f"?key={TOMTOM_API_KEY}&point={ahead_lat + dlat:.5f},{ahead_lon + dlon:.5f}&unit=mph"
            )
            async with session.get(flow_url) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    seg = data.get("flowSegmentData", {})
                    if seg.get("currentSpeed") and seg.get("freeFlowSpeed"):
                        if best_seg is None:
                            best_seg = seg
                        else:
                            cur_rank = FRC_PRIORITY.get(seg.get("frc", "FRC6"), 6)
                            best_rank = FRC_PRIORITY.get(best_seg.get("frc", "FRC6"), 6)
                            if (cur_rank, -seg["freeFlowSpeed"]) < (best_rank, -best_seg["freeFlowSpeed"]):
                                best_seg = seg

        speed_text = "Highway flow sensor unavailable at this milepost"
        if best_seg:
            cur = best_seg["currentSpeed"]
            free = best_seg["freeFlowSpeed"]
            frc = best_seg.get("frc", "")
            ratio = cur / free if free else 1
            badge = "🟢 Flowing" if ratio >= 0.8 else ("🟡 Slowing" if ratio >= 0.5 else "🔴 Heavy Delays")
            road_type = FRC_LABELS.get(frc, "Corridor")
            speed_text = f"{badge} ({direction}) — **{cur} MPH** *(Normal: {free} MPH • {road_type})*"

        bbox = f"{ahead_lon - 0.22},{ahead_lat - 0.22},{ahead_lon + 0.22},{ahead_lat + 0.22}"
        fields = "{incidents{properties{roadNumbers,from,events{description}}}}"
        inc_url = (
            f"https://api.tomtom.com/traffic/services/5/incidentDetails"
            f"?key={TOMTOM_API_KEY}&bbox={bbox}&timeValidityFilter=present&fields={urllib.parse.quote(fields)}"
        )
        inc_text = f"✅ No active {direction} major highway incidents within ~15 mi."
        async with session.get(inc_url) as i_resp:
            if i_resp.status == 200:
                i_data = await i_resp.json()
                incidents = i_data.get("incidents", [])
                if incidents:
                    route_digits = "".join(re.findall(r"\d+", route))
                    matched = []
                    major_other = []
                    seen = set()

                    for inc in incidents:
                        props = inc.get("properties", {})
                        ev = props.get("events", [])
                        if not ev:
                            continue
                        roads = props.get("roadNumbers") or []
                        road_str = "/".join(roads)
                        if not road_str:
                            continue

                        if is_opposite_direction_only(roads, direction):
                            continue

                        desc = ev[0].get("description", "Incident")
                        origin = props.get("from", "")
                        where = f" *(near {origin})*" if origin else ""
                        entry = f"• **{road_str}**: {desc}{where}"
                        if entry in seen:
                            continue
                        seen.add(entry)

                        if route_digits and any(re.search(rf"\b{route_digits}\b", r) for r in roads):
                            matched.append(entry)
                        elif any(re.match(r"^(I-|US-|[A-Z]{2}-\d{1,2}\b)", r.upper()) for r in roads):
                            major_other.append(entry)

                    combined = (matched + major_other)[:4]
                    if combined:
                        inc_text = "\n".join(combined)
        return f"{speed_text}\n\n**Active {direction} Highway Incidents (~15 mi):**\n{inc_text}"
    except Exception:
        return "Traffic data temporarily unavailable."


async def get_osm_stops(session: aiohttp.ClientSession, lat: float, lon: float, direction: str):
    cfg = DIR_CONFIG[direction]
    ahead_lat = lat + cfg["dlat"]
    ahead_lon = lon + cfg["dlon"]

    s, w, n, e = ahead_lat - 0.36, ahead_lon - 0.45, ahead_lat + 0.36, ahead_lon + 0.45
    query = f"""
    [out:json][timeout:8];
    (
      node["amenity"="weighbridge"]({s:.4f},{w:.4f},{n:.4f},{e:.4f});
      node["highway"="rest_area"]({s:.4f},{w:.4f},{n:.4f},{e:.4f});
      node["highway"="services"]({s:.4f},{w:.4f},{n:.4f},{e:.4f});
    );
    out body 10;
    """
    mirrors = [
        "https://overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter"
    ]
    for url in mirrors:
        try:
            async with session.post(url, data={"data": query}, headers=HEADERS, timeout=aiohttp.ClientTimeout(total=8)) as resp:
                if resp.status != 200:
                    continue
                data = await resp.json()
                elements = data.get("elements", [])
                items = []
                seen = set()
                for el in elements:
                    tags = el.get("tags", {})
                    name = tags.get("name") or tags.get("operator") or "Highway Facility"
                    kind = "⚖️ Weigh Station" if tags.get("amenity") == "weighbridge" else "🅿️ Rest Area / Plaza"
                    el_lat, el_lon = el.get("lat"), el.get("lon")
                    dist_mi = haversine_miles(lat, lon, el_lat, el_lon) if (el_lat and el_lon) else 999.0
                    key = f"{kind}:{name.lower()}"
                    if key not in seen:
                        seen.add(key)
                        items.append((dist_mi, f"• {kind}: **{name}** *(~{dist_mi:.1f} mi)*"))
                if items:
                    items.sort(key=lambda x: x[0])
                    return "\n".join(line for _, line in items[:5])
                return "None mapped within ~25 mi of corridor."
        except Exception:
            continue

    if TOMTOM_API_KEY:
        try:
            tt_url = (
                f"https://api.tomtom.com/search/2/search/rest%20area.json"
                f"?key={TOMTOM_API_KEY}&lat={ahead_lat:.5f}&lon={ahead_lon:.5f}&radius=40000&limit=5"
            )
            async with session.get(tt_url) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    results = data.get("results", [])
                    if results:
                        items = []
                        for r in results[:5]:
                            name = r.get("poi", {}).get("name", "Rest Area")
                            dist_mi = r.get("dist", 0) / 1609.34
                            items.append((dist_mi, f"• 🅿️ **{name}** *(~{dist_mi:.1f} mi)*"))
                        items.sort(key=lambda x: x[0])
                        return "\n".join(line for _, line in items[:4])
        except Exception:
            pass

    return "None mapped within ~25 mi — check 511 DOT map below."


async def lookup_un_live(session: aiohttp.ClientSession, clean_query: str):
    search_term = f"UN{clean_query}" if clean_query.isdigit() else clean_query
    encoded = urllib.parse.quote(search_term)
    cid_url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/{encoded}/cids/JSON"

    cid = None
    try:
        async with session.get(cid_url, headers=HEADERS, timeout=aiohttp.ClientTimeout(total=8)) as resp:
            if resp.status == 200:
                data = await resp.json()
                cids = data.get("IdentifierList", {}).get("CID", [])
                if cids:
                    cid = cids[0]
    except Exception:
        return None

    if not cid:
        return None

    view_url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/data/compound/{cid}/JSON"
    try:
        async with session.get(view_url, headers=HEADERS, timeout=aiohttp.ClientTimeout(total=10)) as resp:
            if resp.status != 200:
                return None
            vdata = await resp.json()
    except Exception:
        return None

    record = vdata.get("Record", {})
    title = record.get("RecordTitle", search_term)

    def find_section_strings(sections, target_headings):
        found = []
        for sec in sections:
            heading = sec.get("TOCHeading", "")
            if any(t.lower() in heading.lower() for t in target_headings):
                for info in sec.get("Information", []):
                    for val in info.get("Value", {}).get("StringWithMarkup", []):
                        txt = val.get("String", "").strip()
                        if txt and txt not in found:
                            found.append(txt)
            if "Section" in sec:
                found.extend(find_section_strings(sec["Section"], target_headings))
        return found

    top_sections = record.get("Section", [])
    dot_info = find_section_strings(top_sections, ["DOT Emergency Guidelines", "DOT Label", "Shipping Name", "UN Number"])
    erg_info = find_section_strings(top_sections, ["Emergency Response", "Isolation", "Fire Fighting", "Spill"])

    summary_lines = dot_info[:4] if dot_info else ["Listed hazardous material — verify exact UN/PG on shipping papers."]
    response_lines = erg_info[:2] if erg_info else ["Refer to PHMSA Emergency Response Guidebook (ERG) for evacuation/isolation distances."]

    dot_text = "\n".join(f"• {line[:220]}" for line in summary_lines)[:1000]
    erg_text = "\n".join(f"• {line[:450]}" for line in response_lines)[:1000]

    return {
        "title": title,
        "cid": cid,
        "dot_text": dot_text,
        "erg_text": erg_text
    }


@bot.tree.command(name="roadcheck", description="Get live weather, wind impact, traffic, chain laws, and stops along your route")
@app_commands.describe(
    route="Interstate or US Route (e.g., I-81, US-23, US-50)",
    direction="Direction of travel",
    city="City or town name",
    state="2-letter state abbreviation (e.g., VA, OH, MD)"
)
@app_commands.choices(direction=[
    app_commands.Choice(name="Northbound (NB)", value="Northbound"),
    app_commands.Choice(name="Southbound (SB)", value="Southbound"),
    app_commands.Choice(name="Eastbound (EB)", value="Eastbound"),
    app_commands.Choice(name="Westbound (WB)", value="Westbound"),
])
async def roadcheck(interaction: discord.Interaction, route: str, direction: app_commands.Choice[str], city: str, state: str):
    await interaction.response.defer(thinking=True)

    st = state.strip().upper()
    rte = format_route(route)
    cty = city.strip().title()
    dir_name = direction.value

    async with aiohttp.ClientSession() as session:
        loc = await geocode_location(session, rte, cty, st)
        if not loc:
            await interaction.followup.send(f"❌ Could not find **{cty}, {st}**. Check spelling and use a 2-letter state code.")
            return

        rte_lat, rte_lon, city_lat, city_lon = loc
        weather_text, alerts_text = await get_nws_weather(session, city_lat, city_lon, dir_name)
        traffic_text = await get_tomtom_traffic(session, rte_lat, rte_lon, dir_name, rte)
        stops_text = await get_osm_stops(session, rte_lat, rte_lon, dir_name)

    chain_text = CHAIN_LAWS.get(
        st,
        "No seasonal chain mandate; follow local DOT winter emergency signage."
    )
    dot_url = STATE_511.get(st, f"https://www.google.com/search?q={st}+511+traffic")

    embed = discord.Embed(
        title=f"🚛 RoadCheck — {rte} {dir_name} ({cty}, {st})",
        description=f"Live conditions heading **{dir_name}** past {cty}, {st}",
        color=discord.Color.orange()
    )
    embed.add_field(name="🌦️ Weather & Wind Impact", value=weather_text, inline=True)
    embed.add_field(name="🚨 Weather Alerts", value=alerts_text, inline=True)
    embed.add_field(name=f"🚦 {dir_name} Traffic & Corridor", value=traffic_text, inline=False)
    embed.add_field(name="⚖️ Weigh Stations & Rest Areas (~25 mi)", value=stops_text, inline=False)
    embed.add_field(name="⛓️ Commercial Chain Laws", value=chain_text, inline=False)
    embed.set_footer(text="Verify all restrictions with state DOT signage before rolling.")

    view = DotLinkView(st, dot_url)
    await interaction.followup.send(embed=embed, view=view)


@bot.tree.command(name="hazmat", description="Look up ANY UN/NA hazmat number, placard, ERG guide, and isolation rules")
@app_commands.describe(query="4-digit UN/NA number (e.g., 1203, 1090, 2031) or chemical name (e.g., Acetone)")
async def hazmat(interaction: discord.Interaction, query: str):
    clean = query.upper().replace("UN", "").replace("NA", "").strip()
    match_un = None
    match_data = None

    if clean in HAZMAT_DB:
        match_un = clean
        match_data = HAZMAT_DB[clean]
    else:
        for un, data in HAZMAT_DB.items():
            if clean.lower() in data["name"].lower():
                match_un = un
                match_data = data
                break

    if match_data:
        embed = discord.Embed(
            title=f"☣️ UN {match_un} — {match_data['name']}",
            color=discord.Color.orange()
        )
        embed.add_field(name="Hazard Class", value=match_data["class"], inline=True)
        embed.add_field(name="ERG Guide #", value=f"**Guide {match_data['erg']}**", inline=True)
        embed.add_field(name="Placard", value=match_data["placard"], inline=True)
        embed.add_field(name="Initial Isolation / Evacuation", value=match_data["isolation"], inline=False)
        embed.add_field(name="Driver / First-Responder Notes", value=match_data["notes"], inline=False)
        embed.set_footer(text="Reference only — always follow shipping papers, SDS, and official PHMSA ERG.")

        cameo_url = f"https://cameochemicals.noaa.gov/search/simple?query={urllib.parse.quote(match_un)}"
        view = discord.ui.View()
        view.add_item(discord.ui.Button(label="Open NOAA CAMEO / ERG Sheet", url=cameo_url, style=discord.ButtonStyle.link))

        await interaction.response.send_message(embed=embed, view=view)
        return

    await interaction.response.defer(thinking=True)
    async with aiohttp.ClientSession() as session:
        live = await lookup_un_live(session, clean)

    if not live:
        await interaction.followup.send(
            f"❌ Could not find a UN/NA match for **{query}**. Try a 4-digit UN number (e.g., `1090`, `1823`, `2031`) or chemical name."
        )
        return

    label = f"UN {clean} — {live['title']}" if clean.isdigit() else live["title"]
    embed = discord.Embed(
        title=f"☣️ {label}",
        color=discord.Color.orange()
    )
    embed.add_field(name="DOT / UN Classification Details", value=live["dot_text"], inline=False)
    embed.add_field(name="Emergency Response & Handling", value=live["erg_text"], inline=False)
    embed.set_footer(text="Source: NIH PubChem / DOT ERG • Always verify against shipping papers & SDS.")

    cameo_url = f"https://cameochemicals.noaa.gov/search/simple?query={urllib.parse.quote(clean)}"
    view = discord.ui.View()
    view.add_item(discord.ui.Button(label="Open Full NOAA CAMEO / ERG Sheet", url=cameo_url, style=discord.ButtonStyle.link))

    await interaction.followup.send(embed=embed, view=view)


@bot.tree.command(name="truckstops", description="Find major commercial truck stops (Pilot, Flying J, Love's, TA, Petro, etc.) within ~25 mi")
@app_commands.describe(
    city="City or town name (e.g., Wytheville)",
    state="2-letter state abbreviation (e.g., VA, OH, MD)"
)
async def truckstops(interaction: discord.Interaction, city: str, state: str):
    await interaction.response.defer(thinking=True)
    st = state.strip().upper()
    cty = city.strip().title()

    async with aiohttp.ClientSession() as session:
        loc = await geocode_location(session, "I-0", cty, st)
        if not loc:
            await interaction.followup.send(f"❌ Could not find **{cty}, {st}**. Check spelling and use a 2-letter state code.")
            return

        _, _, lat, lon = loc
        s, w, n, e = lat - 0.36, lon - 0.45, lat + 0.36, lon + 0.45
        overpass_query = f"""
        [out:json][timeout:10];
        (
          node["amenity"="fuel"]["name"~"{MAJOR_TRUCK_STOP_REGEX}",i]({s:.4f},{w:.4f},{n:.4f},{e:.4f});
          way["amenity"="fuel"]["name"~"{MAJOR_TRUCK_STOP_REGEX}",i]({s:.4f},{w:.4f},{n:.4f},{e:.4f});
          node["amenity"="fuel"]["brand"~"{MAJOR_TRUCK_STOP_REGEX}",i]({s:.4f},{w:.4f},{n:.4f},{e:.4f});
          way["amenity"="fuel"]["brand"~"{MAJOR_TRUCK_STOP_REGEX}",i]({s:.4f},{w:.4f},{n:.4f},{e:.4f});
          node["highway"="services"]["name"~"{MAJOR_TRUCK_STOP_REGEX}",i]({s:.4f},{w:.4f},{n:.4f},{e:.4f});
          way["highway"="services"]["name"~"{MAJOR_TRUCK_STOP_REGEX}",i]({s:.4f},{w:.4f},{n:.4f},{e:.4f});
        );
        out center 30;
        """

        mirrors = [
            "https://overpass-api.de/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter"
        ]
        stops = []
        seen_locations = []

        for url in mirrors:
            try:
                async with session.post(url, data={"data": overpass_query}, headers=HEADERS, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status != 200:
                        continue
                    osm_data = await resp.json()
                    for el in osm_data.get("elements", []):
                        tags = el.get("tags", {})
                        name = tags.get("name") or tags.get("brand") or ""
                        brand = tags.get("brand", "")
                        if not is_major_truck_stop(name, brand):
                            continue

                        s_lat = el.get("lat") or el.get("center", {}).get("lat")
                        s_lon = el.get("lon") or el.get("center", {}).get("lon")
                        if not s_lat or not s_lon:
                            continue
                        s_lat, s_lon = float(s_lat), float(s_lon)

                        if any(haversine_miles(s_lat, s_lon, prev_lat, prev_lon) < 0.25 for prev_lat, prev_lon in seen_locations):
                            continue
                        seen_locations.append((s_lat, s_lon))

                        dist = haversine_miles(lat, lon, s_lat, s_lon)
                        display_name = name if name.lower() != brand.lower() and brand and brand.lower() not in name.lower() else (name or brand)

                        street = tags.get("addr:street", "")
                        exit_ref = tags.get("ref", "")
                        detail = f" ({street})" if street else (f" (Exit {exit_ref})" if exit_ref else "")

                        amenities = []
                        if tags.get("shower") == "yes":
                            amenities.append("Showers")
                        if tags.get("toilets") == "yes":
                            amenities.append("Restrooms")
                        if tags.get("hgv") == "yes":
                            amenities.append("HGV Lanes")

                        tag_str = f" `[{', '.join(amenities)}]`" if amenities else ""
                        stops.append((dist, f"• **{display_name}**{detail} — **~{dist:.1f} mi**{tag_str}"))
                    if stops:
                        break
            except Exception:
                continue

        if not stops and TOMTOM_API_KEY:
            for chain_query in ("Pilot Flying J", "Love's Travel Stop", "TravelCenters of America", "Petro Stopping Center"):
                try:
                    tt_url = (
                        f"https://api.tomtom.com/search/2/search/{urllib.parse.quote(chain_query)}.json"
                        f"?key={TOMTOM_API_KEY}&lat={lat:.5f}&lon={lon:.5f}&radius=40000&limit=5"
                    )
                    async with session.get(tt_url) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            for r in data.get("results", []):
                                name = r.get("poi", {}).get("name", "")
                                if not is_major_truck_stop(name):
                                    continue
                                pos = r.get("position", {})
                                s_lat, s_lon = float(pos.get("lat", 0)), float(pos.get("lon", 0))
                                if any(haversine_miles(s_lat, s_lon, prev_lat, prev_lon) < 0.25 for prev_lat, prev_lon in seen_locations):
                                    continue
                                seen_locations.append((s_lat, s_lon))
                                dist = r.get("dist", 0) / 1609.34
                                addr = r.get("address", {}).get("streetName", "")
                                detail = f" ({addr})" if addr else ""
                                stops.append((dist, f"• **{name}**{detail} — **~{dist:.1f} mi**"))
                except Exception:
                    continue

    if not stops:
        await interaction.followup.send(f"No major chain truck stops found within ~25 miles of **{cty}, {st}**.")
        return

    stops.sort(key=lambda x: x[0])
    top_stops = [line for _, line in stops[:10]]

    embed = discord.Embed(
        title=f"⛽ Major Truck Stops Near {cty}, {st}",
        description="\n".join(top_stops),
        color=discord.Color.green()
    )
    embed.set_footer(text="Major travel centers (Pilot, Flying J, Love's, TA, Petro, Sapp Bros, etc.) within ~25 mi")

    maps_url = f"https://www.google.com/maps/search/Pilot+Flying+J+Loves+TA+Petro/@{lat},{lon},11z"
    view = discord.ui.View()
    view.add_item(discord.ui.Button(label="Open Truck Stops in Google Maps", url=maps_url, style=discord.ButtonStyle.link))

    await interaction.followup.send(embed=embed, view=view)


@bot.tree.command(name="splitsleeper", description="Calculate FMCSA 8/2 & 7/3 split-sleeper berth drive and 14-hour window math")
@app_commands.describe(
    drive_used="Driving hours used since last reset or valid split pair (e.g., 5:30 or 5.5)",
    shift_used="Total 14-hour shift window elapsed (e.g., 8:15 or 8.25)",
    first_break="Optional: Qualifying first split break already completed today"
)
@app_commands.choices(first_break=[
    app_commands.Choice(name="None yet (Starting first half of split)", value="none"),
    app_commands.Choice(name="2+ hrs Off-Duty / Sleeper (8/2 short half done)", value="2hr"),
    app_commands.Choice(name="3+ hrs Off-Duty / Sleeper (7/3 short half done)", value="3hr"),
    app_commands.Choice(name="7+ hrs Sleeper Berth (7/3 long half done)", value="7hr"),
    app_commands.Choice(name="8+ hrs Sleeper Berth (8/2 long half done)", value="8hr"),
])
async def splitsleeper(
    interaction: discord.Interaction,
    drive_used: str,
    shift_used: str,
    first_break: Optional[app_commands.Choice[str]] = None
):
    d_used = parse_hours_input(drive_used)
    s_used = parse_hours_input(shift_used)

    if d_used is None or s_used is None or d_used > 11.0 or s_used > 14.0:
        await interaction.response.send_message(
            "❌ Enter valid hours (e.g., `5:30` or `5.5`) with **Drive ≤ 11:00** and **Shift ≤ 14:00**.",
            ephemeral=True
        )
        return

    if d_used > s_used:
        await interaction.response.send_message(
            "❌ **Drive used** cannot be greater than total **14-hour shift window elapsed**.",
            ephemeral=True
        )
        return

    stage = first_break.value if first_break else "none"
    drive_left_now = max(0.0, 11.0 - d_used)
    shift_left_now = max(0.0, 14.0 - s_used)
    usable_now = min(drive_left_now, shift_left_now)

    embed = discord.Embed(
        title="🛏️ FMCSA Split-Sleeper Berth Calculator (8/2 & 7/3)",
        description=(
            f"**Logged Since Last Qualifying Period:** `{fmt_hm(d_used)}` Drive • `{fmt_hm(s_used)}` Shift\n"
            f"**Available Right Now (Before Break):** **`{fmt_hm(usable_now)}`** "
            f"*(Drive: `{fmt_hm(drive_left_now)}` | 14h Window: `{fmt_hm(shift_left_now)}`)*"
        ),
        color=discord.Color.blue()
    )

    if stage == "none":
        embed.add_field(
            name="Option A — 7/3 Split (Take First Half Now)",
            value=(
                f"• **Short First (`3:00+` Off-Duty or Sleeper):** Pauses your 14h clock. "
                f"After break, you still have **`{fmt_hm(usable_now)}`** usable drive time before needing your **`7:00+` Sleeper Berth** second half.\n"
                f"• **Long First (`7:00+` Sleeper Berth):** Pauses your 14h clock. "
                f"After break, you have **`{fmt_hm(usable_now)}`** usable drive time before needing your **`3:00+` Off-Duty/Sleeper** second half."
            ),
            inline=False
        )
        embed.add_field(
            name="Option B — 8/2 Split (Take First Half Now)",
            value=(
                f"• **Short First (`2:00+` Off-Duty or Sleeper):** Pauses your 14h clock. "
                f"After break, you still have **`{fmt_hm(usable_now)}`** usable drive time before needing your **`8:00+` Sleeper Berth** second half.\n"
                f"• **Long First (`8:00+` Sleeper Berth):** Pauses your 14h clock. "
                f"After break, you have **`{fmt_hm(usable_now)}`** usable drive time before needing your **`2:00+` Off-Duty/Sleeper** second half."
            ),
            inline=False
        )
    else:
        pair_map = {
            "2hr": ("8/2 Split", "8:00+ consecutive hours in Sleeper Berth", "2:00+ Off-Duty/Sleeper"),
            "8hr": ("8/2 Split", "2:00+ consecutive hours Off-Duty or Sleeper", "8:00+ Sleeper Berth"),
            "3hr": ("7/3 Split", "7:00+ consecutive hours in Sleeper Berth", "3:00+ Off-Duty/Sleeper"),
            "7hr": ("7/3 Split", "3:00+ consecutive hours Off-Duty or Sleeper", "7:00+ Sleeper Berth"),
        }
        split_name, needed_break, first_label = pair_map[stage]

        embed.add_field(
            name=f"✅ Completing Your {split_name} Pair",
            value=(
                f"• **First Half Logged:** {first_label}\n"
                f"• **Second Half Required Now:** **`{needed_break}`**\n"
                f"• **What You Regain Afterward:** Your 11h drive and 14h window recalculate from the **end of your first break**—"
                f"anything driven *before* that first break drops off your clocks.\n"
                f"• **If All `{fmt_hm(d_used)}` Drive / `{fmt_hm(s_used)}` Shift Was After First Break:** "
                f"You will have **`{fmt_hm(drive_left_now)}`** Drive and **`{fmt_hm(shift_left_now)}`** Shift left once your `{needed_break.split()[0]}` break finishes."
            ),
            inline=False
        )

    embed.add_field(
        name="📋 Key FMCSA Split Rules (49 CFR § 395.1(g))",
        value=(
            "• Total combined break time must equal **at least 10 hours** (`8+2` or `7+3`).\n"
            "• The **7-hour or 8-hour** period **must be spent entirely in the Sleeper Berth**.\n"
            "• The **2-hour or 3-hour** period can be **Off-Duty, Sleeper Berth, or any combination**.\n"
            "• Neither qualifying period counts against your 14-hour driving window once paired."
        ),
        inline=False
    )
    embed.set_footer(text="Always verify against your ELD clock and 70-hour/8-day cycle limit.")

    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="axle", description="Check federal axle weights, 80,000 lb gross limit, and tandem/5th-wheel slide holes")
@app_commands.describe(
    steer="Steer axle weight in lbs (e.g., 11650)",
    drives="Drive tandem group weight in lbs (e.g., 34750)",
    trailer="Trailer tandem group weight in lbs (e.g., 33100)",
    hole_lbs="Optional: Weight shift per trailer tandem hole in lbs (default: 250 lbs for 4-in spacing)"
)
async def axle(
    interaction: discord.Interaction,
    steer: int,
    drives: int,
    trailer: int,
    hole_lbs: int = 250
):
    if steer <= 0 or drives <= 0 or trailer <= 0:
        await interaction.response.send_message(
            "❌ Enter positive scale weights in pounds for **Steer**, **Drives**, and **Trailer**.",
            ephemeral=True
        )
        return

    if hole_lbs < 100 or hole_lbs > 1000:
        await interaction.response.send_message(
            "❌ Enter a realistic **hole transfer** (`100–1000 lbs`).",
            ephemeral=True
        )
        return

    gross = steer + drives + trailer
    gross_limit = 80000
    drive_limit = 34000
    trailer_limit = 34000

    gross_ok = gross <= gross_limit
    drive_ok = drives <= drive_limit
    trailer_ok = trailer <= trailer_limit
    all_legal = gross_ok and drive_ok and trailer_ok

    def fmt_group(label: str, actual: int, limit: int, note: str = "") -> str:
        diff = actual - limit
        if diff <= 0:
            return f"🟢 **{label}:** `{actual:,} lbs` *(Under {limit:,} limit by {abs(diff):,} lbs)*{note}"
        return f"🔴 **{label}:** `{actual:,} lbs` *(**OVER {limit:,} limit by {diff:,} lbs**)*{note}"

    steer_note = " *(Verify steer tire & front axle GAWR; federal cap is 20,000 lbs)*"
    steer_badge = "🟢" if steer <= 13200 else "🟡"
    steer_line = f"{steer_badge} **Steer Axle:** `{steer:,} lbs`{steer_note}"

    breakdown = "\n".join([
        fmt_group("Gross Weight", gross, gross_limit),
        steer_line,
        fmt_group("Drive Tandems", drives, drive_limit),
        fmt_group("Trailer Tandems", trailer, trailer_limit),
    ])

    advice = []
    if not gross_ok:
        over_gross = gross - gross_limit
        advice.append(
            f"• **Over Gross (`+{over_gross:,} lbs`):** Sliding axles will not reduce gross weight—freight must be reworked or lightened."
        )

    if drives > drive_limit and trailer <= trailer_limit:
        over_d = drives - drive_limit
        room_t = trailer_limit - trailer
        if over_d <= room_t:
            holes = math.ceil(over_d / hole_lbs)
            advice.append(
                f"• **Drives Heavy (`+{over_d:,} lbs`):** Slide trailer tandems **FORWARD (toward kingpin)** "
                f"approximately **{holes} hole(s)** *(~{holes * hole_lbs:,} lbs shifted to trailer)*."
            )
        else:
            advice.append(
                f"• **Drives Heavy (`+{over_d:,} lbs`):** Trailer tandems only have `{room_t:,} lbs` of headroom before hitting `34,000 lbs`. "
                f"Slide tandems **FORWARD** as far as possible and consider sliding the **5th wheel forward** if steer axle rating allows."
            )
    elif trailer > trailer_limit and drives <= drive_limit:
        over_t = trailer - trailer_limit
        room_d = drive_limit - drives
        if over_t <= room_d:
            holes = math.ceil(over_t / hole_lbs)
            advice.append(
                f"• **Trailer Heavy (`+{over_t:,} lbs`):** Slide trailer tandems **BACK (toward rear doors)** "
                f"approximately **{holes} hole(s)** *(~{holes * hole_lbs:,} lbs shifted to drives)*."
            )
        else:
            advice.append(
                f"• **Trailer Heavy (`+{over_t:,} lbs`):** Drives only have `{room_d:,} lbs` of headroom before hitting `34,000 lbs`—freight may need to be shifted forward at the shipper."
            )
    elif drives > drive_limit and trailer > trailer_limit:
        advice.append(
            "• **Both Tandems Over 34,000 lbs:** Sliding trailer tandems alone cannot legalize both groups—check if your steer axle can take weight via sliding the **5th wheel forward** or rework the load."
        )

    if steer > 13200:
        advice.append(
            f"• **Heavy Steer (`{steer:,} lbs`):** Confirm sidewall max load on both steer tires and front axle rating; sliding the **5th wheel BACK** transfers weight from steer to drives."
        )

    if not advice:
        advice.append("✅ **Good to roll!** All axle groups and gross weight are within standard federal interstate limits.")

    color = discord.Color.green() if all_legal else discord.Color.red()
    embed = discord.Embed(
        title="⚖️ CAT Scale & Axle Weight Calculator",
        description=breakdown,
        color=color
    )
    embed.add_field(
        name="🔧 Slide & Weight Adjustment Plan",
        value="\n".join(advice),
        inline=False
    )
    embed.add_field(
        name="📏 State Kingpin-to-Rear-Axle (KPRA) Note",
        value=(
            "Sliding tandems **BACK** increases KPRA—verify state limits (e.g., **40 ft** in CA, **41 ft** in NY/CT/FL/IL/IN/MN/WI) before stretching."
        ),
        inline=False
    )
    embed.set_footer(text="Re-weigh after sliding axles • State non-interstate limits and APU exemptions may vary.")

    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="truckwash", description="Find Blue Beacon, commercial truck washes, and trailer washout bays within ~35 mi")
@app_commands.describe(
    city="City or town name (e.g., Wytheville)",
    state="2-letter state abbreviation (e.g., VA, OH, MD)",
    service_type="Optional: Filter for exterior truck wash or trailer washout bays"
)
@app_commands.choices(service_type=[
    app_commands.Choice(name="All Truck Washes & Trailer Washouts", value="all"),
    app_commands.Choice(name="Trailer Washout Bays (Reefer / Van / Tanker)", value="washout"),
    app_commands.Choice(name="Tractor-Trailer Exterior Wash", value="wash"),
])
async def truckwash(
    interaction: discord.Interaction,
    city: str,
    state: str,
    service_type: Optional[app_commands.Choice[str]] = None
):
    await interaction.response.defer(thinking=True)
    st = state.strip().upper()
    cty = city.strip().title()
    mode = service_type.value if service_type else "all"

    async with aiohttp.ClientSession() as session:
        loc = await geocode_location(session, "I-0", cty, st)
        if not loc:
            await interaction.followup.send(f"❌ Could not find **{cty}, {st}**. Check spelling and use a 2-letter state code.")
            return

        _, _, lat, lon = loc
        s, w, n, e = lat - 0.50, lon - 0.62, lat + 0.50, lon + 0.62
        overpass_query = f"""
        [out:json][timeout:10];
        (
          node["amenity"="car_wash"]["hgv"="yes"]({s:.4f},{w:.4f},{n:.4f},{e:.4f});
          way["amenity"="car_wash"]["hgv"="yes"]({s:.4f},{w:.4f},{n:.4f},{e:.4f});
          node["amenity"="car_wash"]["truck"="yes"]({s:.4f},{w:.4f},{n:.4f},{e:.4f});
          way["amenity"="car_wash"]["truck"="yes"]({s:.4f},{w:.4f},{n:.4f},{e:.4f});
          node["amenity"="car_wash"]["name"~"{TRUCK_WASH_REGEX}",i]({s:.4f},{w:.4f},{n:.4f},{e:.4f});
          way["amenity"="car_wash"]["name"~"{TRUCK_WASH_REGEX}",i]({s:.4f},{w:.4f},{n:.4f},{e:.4f});
          node["name"~"{TRUCK_WASH_REGEX}",i]({s:.4f},{w:.4f},{n:.4f},{e:.4f});
          way["name"~"{TRUCK_WASH_REGEX}",i]({s:.4f},{w:.4f},{n:.4f},{e:.4f});
        );
        out center 30;
        """

        mirrors = [
            "https://overpass-api.de/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter"
        ]
        results_list = []
        seen_locations = []

        def matches_filter(label_text: str) -> bool:
            low = label_text.lower()
            if "car wash" in low and not any(k in low for k in TRUCK_WASH_KEYWORDS):
                return False
            if mode == "washout":
                return any(k in low for k in ("washout", "wash out", "blue beacon", "streakin", "tank wash", "reefer", "trailer wash"))
            if mode == "wash":
                return any(k in low for k in TRUCK_WASH_KEYWORDS)
            return True

        def build_badges(name_str: str, tags: dict) -> str:
            low = f"{name_str} {tags.get('description', '')}".lower()
            badges = []
            if any(k in low for k in ("blue beacon", "streakin", "washout", "wash out", "trailer wash", "reefer")):
                badges.append("Trailer Washout")
            if any(k in low for k in ("tank wash", "tanker", "qualawash", "bulk")):
                badges.append("Tanker Wash")
            if tags.get("hgv") == "yes" or "truck wash" in low or "blue beacon" in low:
                badges.append("Tractor-Trailer Bay")
            return f" `[{', '.join(badges)}]`" if badges else ""

        for url in mirrors:
            try:
                async with session.post(url, data={"data": overpass_query}, headers=HEADERS, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status != 200:
                        continue
                    osm_data = await resp.json()
                    for el in osm_data.get("elements", []):
                        tags = el.get("tags", {})
                        name = tags.get("name") or tags.get("brand") or ""
                        if not name:
                            continue
                        if not (tags.get("hgv") == "yes" or tags.get("truck") == "yes" or any(k in name.lower() for k in TRUCK_WASH_KEYWORDS)):
                            continue
                        if not matches_filter(name):
                            continue

                        s_lat = el.get("lat") or el.get("center", {}).get("lat")
                        s_lon = el.get("lon") or el.get("center", {}).get("lon")
                        if not s_lat or not s_lon:
                            continue
                        s_lat, s_lon = float(s_lat), float(s_lon)

                        if any(haversine_miles(s_lat, s_lon, prev_lat, prev_lon) < 0.25 for prev_lat, prev_lon in seen_locations):
                            continue
                        seen_locations.append((s_lat, s_lon))

                        dist = haversine_miles(lat, lon, s_lat, s_lon)
                        street = tags.get("addr:street", "")
                        exit_ref = tags.get("ref", "")
                        detail = f" ({street})" if street else (f" (Exit {exit_ref})" if exit_ref else "")
                        badge_str = build_badges(name, tags)
                        results_list.append((dist, f"• **{name}**{detail} — **~{dist:.1f} mi**{badge_str}"))
                    if results_list:
                        break
            except Exception:
                continue

        if TOMTOM_API_KEY and len(results_list) < 5:
            search_queries = ("Blue Beacon Truck Wash", "truck wash", "trailer washout")
            for q in search_queries:
                try:
                    tt_url = (
                        f"https://api.tomtom.com/search/2/search/{urllib.parse.quote(q)}.json"
                        f"?key={TOMTOM_API_KEY}&lat={lat:.5f}&lon={lon:.5f}&radius=56000&limit=6"
                    )
                    async with session.get(tt_url) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            for r in data.get("results", []):
                                name = r.get("poi", {}).get("name", "")
                                if not name or not any(k in name.lower() for k in TRUCK_WASH_KEYWORDS):
                                    continue
                                if not matches_filter(name):
                                    continue
                                pos = r.get("position", {})
                                s_lat, s_lon = float(pos.get("lat", 0)), float(pos.get("lon", 0))
                                if any(haversine_miles(s_lat, s_lon, prev_lat, prev_lon) < 0.25 for prev_lat, prev_lon in seen_locations):
                                    continue
                                seen_locations.append((s_lat, s_lon))
                                dist = r.get("dist", 0) / 1609.34
                                addr = r.get("address", {}).get("streetName", "")
                                detail = f" ({addr})" if addr else ""
                                badge_str = build_badges(name, {})
                                results_list.append((dist, f"• **{name}**{detail} — **~{dist:.1f} mi**{badge_str}"))
                except Exception:
                    continue

    if not results_list:
        await interaction.followup.send(
            f"No commercial truck washes or trailer washout bays found within ~35 miles of **{cty}, {st}**."
        )
        return

    results_list.sort(key=lambda x: x[0])
    top_washes = [line for _, line in results_list[:10]]

    title_prefix = {
        "all": "🚿 Truck Washes & Trailer Washouts",
        "washout": "💦 Trailer Washout Bays",
        "wash": "🚛 Commercial Truck Washes"
    }[mode]

    embed = discord.Embed(
        title=f"{title_prefix} Near {cty}, {st}",
        description="\n".join(top_washes),
        color=discord.Color.teal()
    )
    embed.set_footer(text="Commercial truck washes & washout bays within ~35 mi • Call ahead for tanker/hazmat washouts.")

    maps_query = "trailer+washout+near+" if mode == "washout" else "truck+wash+trailer+washout+near+"
    maps_url = f"https://www.google.com/maps/search/{maps_query}{urllib.parse.quote(f'{cty}, {st}')}/@{lat},{lon},10z"
    view = discord.ui.View()
    view.add_item(discord.ui.Button(label="Open Wash Locations in Google Maps", url=maps_url, style=discord.ButtonStyle.link))

    await interaction.followup.send(embed=embed, view=view)


async def handle_health(request):
    return web.Response(text="RoadCheck Bot is alive!")


async def start_web_server():
    app = web.Application()
    app.router.add_get("/", handle_health)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    print(f"Health-check web server listening on port {port}")


async def main():
    await start_web_server()
    async with bot:
        await bot.start(DISCORD_TOKEN)


if __name__ == "__main__":
    asyncio.run(main())