import math
import os
import re
import urllib.parse
import aiohttp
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


def is_opposite_direction_only(roads: list[str], direction: str) -> bool:
    """Returns True if every road tag on an incident belongs strictly to the opposite travel direction."""
    opp_tokens = DIR_CONFIG[direction]["opp_tokens"]
    if not roads:
        return False
    tagged_opposite = 0
    for r in roads:
        tokens = set(re.findall(r"[A-Z]+", r.upper()))
        if tokens & opp_tokens:
            tagged_opposite += 1
        else:
            # At least one tag matches our direction or is bidirectional/untagged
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


class DotLinkView(discord.ui.View):
    def __init__(self, state: str, url: str):
        super().__init__()
        self.add_item(discord.ui.Button(label=f"Open {state} 511 DOT Map", url=url, style=discord.ButtonStyle.link))


class RoadCheckBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        synced = await self.tree.sync()
        print(f"Synced {len(synced)} slash command(s).")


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

                        # Skip incidents tagged strictly for the opposite direction of travel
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


import asyncio
from aiohttp import web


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