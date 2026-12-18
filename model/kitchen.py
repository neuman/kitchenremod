"""kitchen.py — the one model of the Edmonds kitchen, living room and upstairs floors.

Everything else is generated from this file: the cabinet runs, the flow distances,
the bill of materials the budget gates read, the 3D twin the site draws, and every
option the configurator on the marketing page offers (rule 1).

What the family owns is listed in model/inventory.py (read from photographs of the
open cabinets); `stow()` here finds every thing a place in whatever layout is chosen.

Frame: inches, US dollars. Origin at the kitchen's inside north-west corner, at the
floor. +x runs east along wall 2 (the sink wall, 138 in). +y runs south along wall 1
(the long wall, 193 in). +z is up. "Hall end" is the south end of wall 1, beside the
hallway and the stairs; "alcove" is the recess at the east end of the sink wall where
the refrigerator stands today.

Where each number comes from is said beside it. Three kinds:
  stated    read off the contractor's drawings (inputs/sketches/contractor-*.jpg)
  scaled    read off the Homestyler floor plan, a consumer app: approximate
  assumed   nobody has measured it; an assumption claim owns it (claims/A*.json)

Standard library only. `python3 model/kitchen.py` prints the derived values.
"""
from __future__ import annotations

import math
import os as _os
import sys as _sys
from dataclasses import asdict, dataclass

# The things that live in the kitchen are listed in model/inventory.py, beside this
# file. However this file was loaded, its own folder is where that sibling is.
_HERE = _os.path.dirname(_os.path.abspath(globals().get("__file__", "model/kitchen.py")))
if _HERE not in _sys.path:
    _sys.path.insert(0, _HERE)
import inventory  # noqa: E402
import ral  # noqa: E402  (the RAL Classic colours, for the 27estore fronts)

# ----------------------------------------------------------------------------
# The catalog: every thing that can be chosen, with its price and where the price
# came from. Filled in below (CATALOG) so the geometry reads first.
# ----------------------------------------------------------------------------


@dataclass
class Config:
    """Every input. Nothing outside this dataclass is an input."""

    # --- the room, as the contractor drew it (stated) ---
    wall1_len: float = 193.0
    """in, the long wall. Stated on the GS Kitchen and Bath plan and elevation; the
    cabinet widths on that elevation sum to it exactly."""

    wall2_len: float = 138.0
    """in, the sink wall, corner to the stub wall beside the alcove. Stated."""

    window_w: float = 49.0
    """in, the window over the sink (Win49 on the elevation). It stays."""

    kitchen_w: float = 141.0
    """in, wall 1 to the line of the two posts that open the kitchen to the dining
    area. Scaled from the floor plan (11 ft 9 in), not measured."""

    alcove_w: float = 40.0
    """in, the old refrigerator recess, wall to wall, north to south: it opens west,
    toward the kitchen, behind the pillar. ASSUMED from a 36 in refrigerator with trim; claim A1 owns it. 36 would not take two 18 in pantry
    cabinets with fillers; measure before ordering anything for it."""

    alcove_d: float = 34.0
    """in, front to back of the recess, running east from its opening. ASSUMED (a standard-depth refrigerator sits
    nearly flush in it in the photo). The recess keeps its walls: it is the size of
    a refrigerator and is reached into, not walked into."""

    floor_area_sqft: float = 1257.0
    """sq ft of new floor: kitchen 193, living and dining 507, office 52, bedrooms
    236 + 89 + 85, closets 49 + 26 + 10 + 10. Scaled: the sum of the floor plan's
    room labels, without the two bathrooms. A tape measure will move it."""

    # --- cabinet standards (stated on the elevations) ---
    base_h: float = 34.5
    counter_t: float = 1.5
    upper_gap: float = 18.0
    """in, counter to the underside of the uppers. Stated; also the NKBA minimum of
    15 with margin."""
    base_d: float = 24.0
    counter_d: float = 25.5
    upper_d: float = 13.0
    """in, wall cabinet with its door. 12 in box plus a slab front."""
    fridge_d: float = 34.0
    """in, wall to the refrigerator's door face. ASSUMED standard depth; the
    existing French-door unit is kept and its model is not recorded."""

    # --- layout choices ---
    fridge_at: str = "hall"
    """'hall' (the contractor's mock-up, requirement R6) or 'alcove' (where it is
    today). What each costs in walking distance is in PARAMS."""

    island_len: float = 64.0
    """in, the island top along the long wall; 0 is no island. 64 is the
    contractor's: two 30 in bases and a 2 in overhang each end (now a 30, an 18 and a
    9, island_bases, and 3.5 in each end). 76 seats three."""

    island_top_d: float = 40.0
    """in, the island top across. 24 in base, 1 in front overhang, 15 in of knee
    room: the NKBA depth for a seat at a 36 in counter. The 36 in top that the
    contractor's plan suggests leaves 11 in and lost; see PARAMS."""

    island_aisle: float = 48.0
    """in, the range's door face to the island: the work aisle at its narrowest,
    as the NKBA measures it (between counter fronts and appliances). 48 is its
    width for more than one cook; 42 for one. Measured from the counter edge the
    range's half inch of projection was lost; see PARAMS."""

    island_north_aisle: float = 48.0
    """in, the sink run's counter edge to the island's north end. Leaves 22.5 in to
    stand behind an open dishwasher door."""

    prep_sink: bool = True
    """A small second sink in the island. It is what brings the cook's triangle
    inside 9 ft a leg once the refrigerator is at the hall end; without it the walk
    from the refrigerator to the only sink is 12.7 ft. See PARAMS."""

    island_waterfall: str = "none"
    """The island top carried down to the floor at its ends in the same stone, mitred at
    the corner: 'none', 'south' (the end toward the living room, the one seen from the
    hall and the sofa) or 'both'. Each end is a slab the island top's depth across and
    counter height tall, at the counter's installed rate, plus the mitre (CATALOG)."""

    pantry: str = "open"
    """What the old alcove becomes when the refrigerator leaves it. No wall is
    removed for any of them: 'open' (the recess lined with shelves on its back and
    both sides, no door), 'door' (the same behind a hinged door) or 'cabinets'
    (tall cabinets with fronts in the lower colour)."""

    microwave_at: str = "pantry"
    """'counter' (as today), 'pantry' (a shelf at 30 in in the alcove) or
    'island' (a drawer microwave in the island)."""

    stow_pins: str = ""
    """Things the owner wants in one particular place whatever the rules in `stow()`
    say, as 'thing=place; thing=place' with ids from model/inventory.py and from
    `bays()`. Empty: every thing goes where the rules put it. A pinned thing still
    has to fit, and the claims about where things are still judge it."""

    # --- selections (keys into CATALOG) ---
    cab_line: str = ""
    lower_color: str = ""
    upper_color: str = ""
    counter: str = ""
    sink: str = ""
    faucet: str = ""
    hood: str = "cosmo_63175s"
    """The vent hood: a wall-mount chimney hood whose flue cover runs to the ceiling,
    in place of the old under-cabinet hood and the short cabinet over it."""
    knife_strip: str = "backsplash"
    """Where the magnetic knife strip hangs. Today it is on the backsplash beside
    the microwave, in the corner. 'backsplash' puts it on the long wall just south
    of the range, over the counter the cook preps on, on the range-to-refrigerator
    leg of the triangle; 'fridge_panel' on the side of the new refrigerator housing,
    facing that same counter; 'none' leaves the knives in a drawer."""
    backsplash: str = ""
    splash_kiln: str = "bone,mustard,macy_gray"
    """The Kiln wedge backsplash's glazes, 1 to 4 keys of KILN_GLAZES separated by
    commas, laid in equal parts at random. Only read when backsplash is 'kiln_wedge'."""
    splash_vita: str = "mcm"
    """The blend of the Vita mosaic backsplash, and of its 4 in Element variant, a key
    of VITA_BLENDS. Only read when backsplash is 'vita_mosaic' or 'element_4in'."""
    splash_grout: str = ""
    """The grout of a Vita backsplash, a key of GROUTS; empty is the tile's own
    (white for the 1 in mosaic, charcoal for the 4 in)."""
    floor: str = ""
    handles: str = "integrated"
    managed_by: str = "self"
    """'self': the person hires the trades; 'gc': a general contractor adds 18%."""
    cab_install: str = "pro"
    floor_removal: str = "pro"

    # --- money ---
    budget_usd: float = 60000.0
    """USD, the whole job: kitchen and upstairs floors. The person's number."""

    sales_tax: float = 0.107
    """Edmonds combined rate (location code 3104), 6.5% state + 4.2% local, in
    effect from 1 April 2026 per the WA DOR table as quoted by two aggregators; the
    Q4 2026 notice was not seen. Washington taxes remodel labour as well as
    materials, so it applies to every line but permits."""

    contingency: float = 0.12
    """Of the pre-tax subtotal. 10% is a contractor's usual line and 20% a
    budgeting guide's; 12 because the sink and the range stay where they are, and
    the island drain and the refrigerator circuit are the only work inside walls."""

    # --- the people (assumed; claim A3 owns them) ---
    kid_small_h: float = 43.0
    """in, a 5-year-old at the CDC 50th percentile. ASSUMED, not measured."""
    kid_big_h: float = 50.5
    """in, an 8-year-old at the CDC 50th percentile. ASSUMED, not measured."""


# What lost, beside the value it lost to (rule 3). Numbers are this model's own,
# at the default design with the one field changed.
PARAMS = [
    {"name": "prep_sink", "rejected": [
        {"value": "no island sink (the contractor's plan as drawn)",
         "why": "refrigerator to sink is 12.7 ft, over the 9 ft a leg may be, and "
                "the triangle is 26.9 ft against 26"}]},
    {"name": "fridge_at", "rejected": [
        {"value": "alcove (where it is today)",
         "why": "refrigerator to range is 10.0 ft, over 9 ft, and the alcove "
                "cannot become a pantry; the person asked for the move (R6)"}]},
    {"name": "island_top_d", "units": "in", "rejected": [
        {"value": "36 in", "why": "11 in of knee room, 4 in short of the 15 in "
                                  "a seat at a 36 in counter needs"}]},
    {"name": "island_aisle", "units": "in", "rejected": [
        {"value": "42 in", "why": "right for one cook, 6 in short of the width "
                                  "for two to pass on a holiday"},
        {"value": "48 in from the counter edge", "why": "the range stands half an inch "
                                  "proud of the counter, so the aisle at the range was 47.5 in"}]},
]

# Which assumption each choice rests on (rule 3: a number nobody measured names
# the claim that owns it). The grounding map joins each assumption to these.
for _name, _aid in (("alcove_w", "A1"), ("alcove_d", "A1"),
                    ("kitchen_w", "A3"), ("floor_area_sqft", "A3"), ("fridge_d", "A3"),
                    ("kid_small_h", "A6"), ("kid_big_h", "A6"),
                    ("cab_line", "A2"), ("counter", "A2"), ("floor", "A2"), ("sink", "A2"),
                    ("faucet", "A2"), ("hood", "A2"), ("backsplash", "A2"), ("cab_install", "A2"), ("floor_removal", "A2"),
                    ("handles", "A4"), ("lower_color", "A4"), ("upper_color", "A4"),
                    ("stow_pins", "A7"), ("pantry", "A7"), ("island_waterfall", "A2")):
    _row = next((r for r in PARAMS if r["name"] == _name), None)
    if _row is None:
        _row = {"name": _name}
        PARAMS.append(_row)
    _row.setdefault("grounded_by", []).append(_aid)
next(r for r in PARAMS if r["name"] == "prep_sink").setdefault("grounded_by", []).append("A5")

# Fixed sizes of the things that are kept (the range, dishwasher and refrigerator
# stay; requirement of the budget) and of the contractor's boxes.
RANGE_W, DW_W, FRIDGE_W = 30.0, 24.0, 36.0
RANGE_D = 26.0           # in, wall to the range's door face: ASSUMED for the kept slide-in range (A3)
CORNER = 36.0            # DCB36: the corner base takes 36 in of each wall
SINK_X = CORNER + 2 + 24 + 33 / 2   # in from the corner: the middle of the sink base, under the window
UPPER_TALL_TOP = 94.0    # tops of the 40 in uppers and of the cabinet over the fridge
CAB_TOP = 84.0           # tops of the 30 in uppers toward the corner
FILL_HALL = 2.75         # stated: the filler that lets the fridge door open past the return wall
TOE = 4.5                # toe kick height, inside base_h
STOOL_W = 24.0           # NKBA seat width at a counter
KNEE_36 = 15.0           # NKBA knee depth at a 36 in counter
DRAWER_MW_BOTTOM = 19.0  # in above the floor, a 24 in drawer microwave under a 36 in counter
REACH_DROP = 3.0         # NKBA: a microwave's bottom sits 3 in below the user's shoulder, or lower
SHOULDER = 0.80          # shoulder height over stature, children 5 to 9
PANTRY_BACK_D = 12.0     # in, the shelves across the back of the alcove
PANTRY_SIDE_D = 10.0     # in, the shelves down each side; 40 in of alcove leaves 20 in to reach through
WALL_H = 96.0            # in, the wall plate. Above it the ceiling is vaulted
HOOD_Z = 64.0            # in, the hood canopy's underside: 28 in over the cooktop (makers ask 24 to 30 over electric)
HOOD_D, HOOD_CANOPY_H = 20.0, 10.0      # in, a 30 in chimney hood's canopy, wall to front and bottom to the flue
HOOD_FLUE_W, HOOD_FLUE_D = 11.0, 10.0   # in, its flue cover. Typical figures, not one maker's
WDC_W, WDC_D = 24.0, 12.0   # Pius WDC24xx diagonal corner wall cabinet: 24 in along each wall, 12 in deep (inputs: Pius cabinet guide)
OPEN_SHELF_Z = (54.0, 65.0, 76.0)       # in, the open shelves' undersides: the lowest where the uppers' bottoms are
OPEN_SHELF_D, OPEN_SHELF_T = 10.0, 1.5  # in, board depth and thickness
NICHE_Y0 = 30.0          # in from the sink wall: the old refrigerator recess starts where return wall 3 ends
NICHE_HEAD = 82.0        # in, the underside of the header over the recess's opening. By eye from the photo
TABLE_Y = 118.0          # in from the sink wall: the dining table's north end. By eye from the photos
PILLAR_W = 20.0          # in, the pillar south of the recess, as wide as it looks in the photos
# Three cube sconces on the triangular wall over the kitchen, (x, z, colour), by eye from the photo.
# They hang in one level line, a little above the flat ceiling's edge.
SCONCES = ((60.0, 104.0, "#3B49B8"), (91.0, 104.0, "#E3D21F"), (123.0, 104.0, "#D8203F"))
# The vault, as (x, z): the west eave over the long wall, the ridge beam, the east
# eave. By eye from the photos, like the rest of the room (claim A3).
VAULT = ((-5.0, 96.0), (185.0, 150.0), (277.0, 120.0))


def soffit_y(c: "Config") -> float:
    """in from the sink wall: the plane of the pillar's back, the office's front wall
    and the triangular wall over the kitchen. North of it, over the sink run, the
    ceiling is flat at the wall plate; south of it the room is vaulted."""
    return NICHE_Y0 + c.alcove_w


def ceiling_z(x: float) -> float:
    """in, the height of the vaulted ceiling over a point x in from the long wall."""
    (x0, z0), (x1, z1), (x2, z2) = VAULT
    if x <= x1:
        return z0 + (x - x0) * (z1 - z0) / (x1 - x0)
    return z1 + (x - x1) * (z2 - z1) / (x2 - x1)


def _box(id, kind, role, x, y, z, dx, dy, dz, face="", fronts="", label=""):
    return {"id": id, "kind": kind, "role": role, "x": x, "y": y, "z": z,
            "dx": dx, "dy": dy, "dz": dz, "face": face, "fronts": fronts,
            "label": label or id}


def wall1(c: Config) -> list[dict]:
    """The long wall's boxes, from the corner south. Widths are the contractor's."""
    out, y = [], 0.0
    bz, bh = 0.0, c.base_h

    def base(id, w, fronts, label):
        nonlocal y
        out.append(_box(id, "base", "lower", 0, y, bz, c.base_d, w, bh, "E", fronts, label))
        y += w

    base("w1_corner", CORNER, "corner", "corner base 36")
    base("w1_b3d24", 24, "drawer3", "3-drawer base 24")
    out.append(_box("range", "appliance", "range", 0, y, 0, RANGE_D, RANGE_W, 36, "E", "", "range 30 (kept)"))
    range_y = y
    y += RANGE_W
    base("w1_b3d30", 30, "drawer3", "3-drawer base 30")
    base("w1_b33", 33, "door2+drawer", "base 33")
    if c.fridge_at == "hall":
        out.append(_box("w1_panel", "panel", "lower", 0, y, 0, c.base_d + 2, 1.25, UPPER_TALL_TOP, "E", "", "fridge panel"))
        y += 1.25
        fridge_y = y
        out.append(_box("fridge", "appliance", "fridge", 0, y, 0, c.fridge_d, FRIDGE_W, 70, "E", "", "refrigerator 36 (kept, moved)"))
        y += FRIDGE_W
        out.append(_box("w1_filler", "filler", "lower", 0, y, 0, c.base_d, FILL_HALL, UPPER_TALL_TOP, "E", "", "filler 2 3/4"))
    else:
        fridge_y = None
        base("w1_b3d36", 36, "drawer3", "3-drawer base 36")
        out.append(_box("w1_filler", "filler", "lower", 0, y, 0, c.base_d, 4.0, bh, "E", "", "filler 4"))

    # uppers, from the corner south
    uz30, uz40 = CAB_TOP - 30, UPPER_TALL_TOP - 40
    # the corner: a Pius WDC2430, a diagonal corner wall cabinet with one door across the corner and two
    # adjustable shelves, reached in full (not a blind corner). 24 in along each wall, so it takes the corner
    # of the sink wall too, up to the open shelves. Its face is the diagonal ("SE"); its door is glazed
    out.append(_box("w1_u_corner", "upper", "upper", 0, 0, uz30, WDC_W, WDC_W, 30, "SE", "diag", "WDC2430 diagonal corner wall, glass door"))
    out[-1].update(glass=True, side_d=WDC_D, door_w=round(WDC_D * math.sqrt(2), 2))
    out.append(_box("w1_u30", "upper", "upper", 0, 24, uz30, c.upper_d, 30, 30, "E", "door2", "wall 30x30"))
    # the filler between that cabinet and the hood, as tall as it: with no cabinet over the hood, nothing taller shows
    out.append(_box("w1_u_fill", "filler", "upper", 0, 54, uz30, c.upper_d, range_y - 54, CAB_TOP - uz30, "E", "", "filler"))
    # the chimney hood: its canopy 28 in over the cooktop, its flue cover up to the flat ceiling.
    # The boxes are the usual envelope of a 30 in wall-mount hood; the drawing takes the shape
    # from CATALOG["hood"]; no gate reads more than where the boxes are
    out.append(_box("hood", "appliance", "hood", 0, range_y, HOOD_Z, HOOD_D, 30, HOOD_CANOPY_H, "E", "", "hood canopy"))
    out.append(_box("hood_flue", "appliance", "hood", 0, range_y + (30 - HOOD_FLUE_W) / 2, HOOD_Z + HOOD_CANOPY_H,
                    HOOD_FLUE_D, HOOD_FLUE_W, WALL_H - HOOD_Z - HOOD_CANOPY_H, "E", "", "hood flue cover, to the ceiling"))
    out.append(_box("w1_u3040", "upper", "upper", 0, range_y + 30, uz40, c.upper_d, 30, 40, "E", "door2", "wall 30x40"))
    # over the prep counter: a 15 in glass-front wine cabinet, a diamond lattice behind its door, then an
    # 18 in wall cabinet beside the refrigerator (the contractor's 33 in box, split)
    out.append(_box("w1_u_wine", "upper", "upper", 0, range_y + 60, uz40, c.upper_d, 15, 40, "E", "door1", "wine cabinet 15x40, glass door"))
    out[-1].update(glass=True, insert="wine")
    out.append(_box("w1_u1840", "upper", "upper", 0, range_y + 75, uz40, c.upper_d, 18, 40, "E", "door1", "wall 18x40"))
    if c.fridge_at == "hall":
        out.append(_box("w1_u_fridge", "upper", "upper", 0, fridge_y, UPPER_TALL_TOP - 21, c.base_d, FRIDGE_W, 21, "E", "door2", "wall 36x21 over fridge"))
    else:
        out.append(_box("w1_u3640", "upper", "upper", 0, range_y + 93, uz40, c.upper_d, 36, 40, "E", "door2", "wall 36x40"))
    return out


def apron_face(c: Config) -> float:
    """in, how far an apron-front sink's apron comes down the sink base's face: its
    apron is flush with the counter's top, so the counter's thickness is taken off."""
    return CATALOG["sink"][c.sink].get("apron_h", 9.4) - c.counter_t


def wall2(c: Config) -> list[dict]:
    """The sink wall's boxes, from the corner east."""
    out = []
    x = CORNER
    out.append(_box("w2_corner_return", "base", "lower", c.base_d, 0, 0, CORNER - c.base_d, c.base_d, c.base_h, "S", "corner", "corner base return"))
    out.append(_box("w2_fill_l", "filler", "lower", x, 0, 0, 2, c.base_d, c.base_h, "S", "", "filler 2"))
    x += 2
    out.append(_box("w2_b24", "base", "lower", x, 0, 0, 24, c.base_d, c.base_h, "S", "door2+drawer", "base 24"))
    x += 24
    apron = CATALOG["sink"][c.sink].get("style") == "apron"
    out.append(_box("w2_sink", "base", "lower", x, 0, 0, 33, c.base_d, c.base_h, "S",
                    "door2+apron" if apron else "door2+false", "sink base 33, cut for the apron" if apron else "sink base 33"))
    if apron:
        out[-1]["apron_h"] = apron_face(c)
    sink_x = x + 16.5
    x += 33
    out.append(_box("dishwasher", "appliance", "dishwasher", x, 0, 0, DW_W, c.base_d, c.base_h, "S", "", "dishwasher 24 (kept)"))
    x += DW_W
    out.append(_box("w2_b3d18", "base", "lower", x, 0, 0, 18, c.base_d, c.base_h, "S", "drawer3", "3-drawer base 18"))
    x += 18
    out.append(_box("w2_fill_r", "filler", "lower", x, 0, 0, 1.0, c.base_d, c.base_h, "S", "", "filler 1"))
    uz = CAB_TOP - 30
    win_x0 = sink_x - c.window_w / 2
    # open shelves left of the window, where a 27 in wall cabinet was: three solid boards on hidden brackets
    for i, z in enumerate(OPEN_SHELF_Z):
        out.append(_box(f"w2_open{i}", "openshelf", "shelf", 24, 0, z, 27, OPEN_SHELF_D, OPEN_SHELF_T, "S", "", "open shelf 27"))
    out.append(_box("w2_u33", "upper", "upper", x + 1.0 - 33, 0, uz, 33, c.upper_d, 30, "S", "door2", "wall 33x30"))
    out.append(_box("window", "window", "window", win_x0, -1, 44, c.window_w, 1, 40, "S", "", "window 49"))
    return out


# The island's south end, the one at the right as you face its drawers from the range: a Pius BRC18 (a
# drawer over a pull-out with two bins) and a BSR12 spice pull-out on the end. The owner's choice, 2026-12-01
# (a BSR09 at first; the 12 the same day).
ISLAND_END = ((18.0, "trash", "isl_trash", "trash pull-out base 18"), (12.0, "spice", "isl_spice", "spice pull-out base 12"))


def island_bases(c: Config) -> list[dict]:
    """The island's bases from north to south: {id, y, w, fronts, label}. The end pair (ISLAND_END) is at
    the south; the run north of it is 30 in three-drawer bases, a narrower one at the north end to fill
    what is left (Pius makes them 12 to 30 in, by threes). What no base fills is shared out as overhang at
    the two ends. A drawer microwave takes the northmost 30 and a prep sink the 30 nearest the bins. When
    the prep sink would leave the island without a drawer base, or finds no 30 free (a 64 in island has
    room for one 30 beside the end pair), the end pair gives way: on 64 in the contractor's two 30s again."""
    if c.island_len <= 0:
        return []
    row = _island_row(c, ISLAND_END)
    if c.prep_sink and not (any(r[1] == "drawer3" for r in row) and any(r[1] == "door2+false" for r in row)):
        row = _island_row(c, ())
    over = (c.island_len - sum(r[0] for r in row)) / 2.0
    y = c.counter_d + c.island_north_aisle + over
    out = []
    for i, (w, fronts, bid, label) in enumerate(row):
        out.append({"id": bid or f"isl_b{i}", "y": y, "w": w, "fronts": fronts, "label": label})
        y += w
    return out


def _island_row(c: Config, end) -> list[list]:
    """[width, fronts, id or None, label] north to south: the bases before `end`, then `end`."""
    end = [list(e) for e in end]
    rest = c.island_len - 4.0 - sum(e[0] for e in end)      # at least a 2 in overhang each end
    mids = [30.0] * int(rest // 30.0)
    left = 3.0 * math.floor((rest - 30.0 * len(mids)) / 3.0)
    if left >= 12.0:
        mids.insert(0, left)                          # the narrow one at the north end, away from the work
    row = [[w, "drawer3", None, f"3-drawer base {w:.0f}"] for w in mids]
    thirties = [r for r in row if r[0] == 30.0]
    if c.microwave_at == "island" and thirties:
        thirties[0][1], thirties[0][3] = "microwave", "drawer microwave base 30"
    if c.prep_sink:
        free = [r for r in thirties if r[1] == "drawer3"]
        if free:
            free[-1][1], free[-1][3] = "door2+false", "prep sink base 30"
    return row + end


def island(c: Config) -> list[dict]:
    """The island: bases on the range side (island_bases), knees on the dining side."""
    if c.island_len <= 0:
        return []
    out = []
    x0 = RANGE_D + c.island_aisle
    y0 = c.counter_d + c.island_north_aisle
    bases = island_bases(c)
    for b in bases:
        out.append(_box(b["id"], "base", "lower", x0 + 1, b["y"], 0, c.base_d, b["w"], c.base_h, "W", b["fronts"], b["label"]))
    over = bases[0]["y"] - y0
    run = bases[-1]["y"] + bases[-1]["w"] - bases[0]["y"]
    out.append(_box("isl_back", "panel", "lower", x0 + 1 + c.base_d, y0 + over, 0, 0.75, run, c.base_h, "E", "", "island back panel"))
    out.append(_box("isl_top", "counter", "counter", x0, y0, c.base_h, c.island_top_d, c.island_len, c.counter_t, "", "", "island top"))
    # waterfall ends: the top's stone turned down to the floor, flush with the top's end and its two edges.
    # The top overhangs the bases by at least 2 in at each end, so a 1.5 in slab stands clear of them
    for end in waterfall_ends(c):
        ye = y0 if end == "north" else y0 + c.island_len - c.counter_t
        out.append(_box(f"isl_fall_{end}", "waterfall", "counter", x0, ye, 0, c.island_top_d, c.counter_t, c.base_h, "", "", f"waterfall end, {end}"))
    if c.prep_sink:
        sb = next(b for b in bases if b["fronts"] == "door2+false")
        ys = sb["y"] + sb["w"] / 2
        out.append(_box("prep_sink", "sink", "sink", x0 + 5, ys - 7.5, c.base_h + c.counter_t - 7, 15, 15, 7.05, "", "", "prep sink 15"))
    for s in range(int(c.island_len // STOOL_W)):
        ys = y0 + (c.island_len - (c.island_len // STOOL_W) * STOOL_W) / 2 + s * STOOL_W + STOOL_W / 2
        out.append(_box(f"stool{s}", "stool", "stool", x0 + c.island_top_d - 9, ys - 7.5, 0, 15, 15, 25, "", "", "stool"))
    return out


def waterfall_ends(c: Config) -> tuple:
    """Which ends of the island the top turns down at."""
    if c.island_len <= 0:
        return ()
    return {"none": (), "south": ("south",), "both": ("north", "south")}[c.island_waterfall]


def alcove(c: Config) -> list[dict]:
    """What stands in the old refrigerator recess. The recess is east of return
    wall 3 and behind the pillar; its opening faces west, into the kitchen."""
    x0 = c.wall2_len + 5.0          # the inside of the opening: return wall 3 is ~5 in thick
    y0, w, d = NICHE_Y0, c.alcove_w, c.alcove_d
    out = []
    if c.fridge_at == "alcove":
        out.append(_box("fridge", "appliance", "fridge", x0, y0 + (w - FRIDGE_W) / 2, 0, c.fridge_d, FRIDGE_W, 70, "W", "", "refrigerator 36 (kept, stays)"))
        return out
    if c.pantry == "cabinets":
        cw = (w - 4) / 2
        cx = x0 + d - c.base_d
        for i in range(2):
            out.append(_box(f"pantry_tall{i}", "tall", "lower", cx, y0 + 2 + i * cw, 0, c.base_d, cw, 80, "W", "door1tall", f"pantry cabinet {cw:.0f}x80"))
        if c.microwave_at == "pantry":
            out.append(_box("microwave", "appliance", "microwave", cx, y0 + 2, 30, 16, 20, 12, "W", "", "microwave in pantry niche"))
        return out
    # the recess as it stands, lined with shelves: across the back and down both sides
    bd, sd = PANTRY_BACK_D, PANTRY_SIDE_D
    for i, z in enumerate((16, 30, 44, 58, 72)):
        out.append(_box(f"pantry_shelf_back{i}", "shelf", "shelf", x0 + d - bd, y0, z, bd, w, 1, "W", "", "pantry shelf, back"))
        out.append(_box(f"pantry_shelf_north{i}", "shelf", "shelf", x0 + 2, y0, z, d - bd - 2, sd, 1, "S", "", "pantry shelf, north side"))
        out.append(_box(f"pantry_shelf_south{i}", "shelf", "shelf", x0 + 2, y0 + w - sd, z, d - bd - 2, sd, 1, "N", "", "pantry shelf, south side"))
    if c.microwave_at == "pantry":
        out.append(_box("microwave", "appliance", "microwave", x0 + d - 14, y0 + w - 21, 31, 14, 20, 12, "W", "", "microwave on the 30 in shelf"))
    if c.pantry == "door":
        out.append(_box("pantry_door", "door", "door", x0 - 3.5, y0 + 2, 0, 1.5, w - 4, 80, "W", "", "pantry door"))
    return out


KNIFE_LEN, KNIFE_Z = 18.0, 46.25     # in: the strip's length, and its underside above the floor


def knife_strip(c: Config) -> dict | None:
    """The magnetic knife strip, or None. Both homes are on the cook's side of the
    range-to-refrigerator leg, over the 63 in of counter south of the range."""
    range_end = CORNER + 24 + RANGE_W
    if c.knife_strip == "backsplash":
        return _box("knife_strip", "knife_strip", "knife_strip", 0.35, range_end + 4, KNIFE_Z, 0.75, KNIFE_LEN, 1.5, "E", "", "magnetic knife strip, backsplash")
    if c.knife_strip == "fridge_panel" and c.fridge_at == "hall":
        panel_y = range_end + 30 + 33
        return _box("knife_strip", "knife_strip", "knife_strip", 5.0, panel_y - 0.75, KNIFE_Z, KNIFE_LEN, 0.75, 1.5, "N", "", "magnetic knife strip, refrigerator housing")
    return None


def counters(c: Config) -> list[dict]:
    """The countertop slabs on the two walls (the island's is in island())."""
    z, t, d = c.base_h, c.counter_t, c.counter_d
    sk = CATALOG["sink"][c.sink]
    range_y = CORNER + 24
    w1_end = (CORNER + 24 + RANGE_W + 30 + 33) if c.fridge_at == "hall" else c.wall1_len - 4
    out = [
        _box("top_w1_north", "counter", "counter", 0, 0, z, d, range_y, t, "", "", "counter, corner to range"),
        _box("top_w1_south", "counter", "counter", 0, range_y + RANGE_W, z, d, w1_end - range_y - RANGE_W, t, "", "", "counter, range to fridge"),
        _box("top_w2", "counter", "counter", d, 0, z, c.wall2_len - d, d, t, "", "", "counter, sink wall"),
        _box("sink", "sink", "sink", SINK_X - sk.get("w", 30.0) / 2, 3, z + t - sk.get("h", 9.05) + 0.05,
             sk.get("w", 30.0), sk.get("d", 18.0), sk.get("h", 9.05), "", "", "sink"),
    ]
    f = CATALOG["faucet"][c.faucet]
    # the faucet stands 1.5 in off the wall behind the sink's centre; the box is its
    # footprint and its stated height, so the twin shows it and nothing else reads it
    out.append(_box("faucet", "faucet", "faucet", CORNER + 2 + 24 + 16.5 - 1, 1.0, z + t, 2, 2, f["h_in"], "", "", f["label"]))
    if c.microwave_at == "counter":
        out.append(_box("microwave", "appliance", "microwave", 2, 4, z + t, 16, 20, 12, "E", "", "microwave on the counter"))
    ks = knife_strip(c)
    if ks:
        out.append(ks)
    return out


def room(c: Config) -> list[dict]:
    """The shell the kitchen stands in: walls, posts, windows, the office, the
    stair opening, the fireplace, and the furniture that is there today.

    APPROXIMATE. The kitchen's own walls are the contractor's; everything else is
    scaled from the Homestyler floor plan and placed by eye from five photos. It
    is drawn so the kitchen can be seen in its room; no gate reads it. Claim A3.
    """
    H, T = WALL_H, 5.0
    nx0 = c.wall2_len                     # the west face of return wall 3 and of the pillar
    nx1 = nx0 + T + c.alcove_d            # the back (east) wall of the old refrigerator recess
    ny0, ny1 = NICHE_Y0, soffit_y(c)      # the recess, north to south; ny1 is the pillar's back
    px1 = nx0 + PILLAR_W                  # the pillar's east edge
    E, S = 272.0, 376.0                   # inside faces of the east and south walls
    hall0, hall1 = 209.0, 258.0           # the hallway's mouth in the west wall
    out = []

    def add(id, kind, x, y, z, dx, dy, dz, label="", inner=False):
        out.append(_box(id, kind, kind, x, y, z, dx, dy, dz, "", "", label or id))
        if inner:       # a wall that stands inside the room: a viewer never hides it to see in
            out[-1]["inner"] = True

    def post(id, x, y, dx=6.0, dy=6.0, label="post, floor to the vaulted ceiling"):
        # a post carries the roof: it runs from the floor to the vaulted ceiling
        add(id, "post", x, y, 0, dx, dy, max(ceiling_z(x), ceiling_z(x + dx)), label)

    add("floor_main", "floor", -T, -T, -1, E + 2 * T, S + 2 * T, 1, "floor")
    add("floor_hall", "floor", -70, hall0, -1, 70 - T, hall1 - hall0, 1, "hallway floor")
    add("wall_w_kitchen", "wall", -T, -T, 0, T, hall0 + T, H, "wall 1 (long wall)")
    add("wall_hall_n", "wall", -70, hall0 - T, 0, 70 - T, T, H, "hallway wall")
    add("wall_hall_s", "wall", -70, hall1, 0, 70 - T, T, H, "hallway wall")
    add("wall_hall_end", "wall", -70 - T, hall0 - T, 0, T, hall1 - hall0 + 2 * T, H, "hallway end")
    add("wall_w_south", "wall", -T, hall1, 0, T, S - hall1 + T, H, "west wall")
    add("wall_n", "wall", 0, -T, 0, E + T, T, H, "wall 2 (sink wall)")
    add("wall_stub3", "wall", nx0, 0, 0, T, ny0, H, "return wall 3", inner=True)
    add("wall_stub4", "wall", 0, c.wall1_len, 0, 30, T, H, "return wall 4", inner=True)
    # the old refrigerator recess: behind the pillar, open to the west under a header
    add("wall_niche_n", "wall", nx0 + T, ny0 - T, 0, nx1 - nx0, T, H, "recess north wall", inner=True)
    add("wall_niche_e", "wall", nx1, ny0, 0, T, ny1 - ny0, H, "recess back wall", inner=True)
    add("wall_niche_head", "wall", nx0, ny0, NICHE_HEAD, T, ny1 - ny0, H - NICHE_HEAD, "header over the recess", inner=True)
    # the office's front wall, in the plane of the pillar's back
    add("wall_office_s1", "wall", px1, ny1, 0, 197 - px1, T, H, "office front wall")
    add("office_slider", "glass", 197, ny1 + 1.5, 0, 52, 2, 80, "office sliding door")
    add("wall_office_s2", "wall", 249, ny1, 0, E - 249, T, H, "office front wall")
    add("wall_office_head", "wall", 197, ny1, 80, 52, T, H - 80, "office door header")
    add("wall_e", "wall", E, -T, 0, T, S + 2 * T, H, "east wall")
    add("wall_s_sill", "wall", -T, S, 0, E + 2 * T, T, 30, "south wall below the windows")
    add("win_south", "glass", 86, S + 1.5, 30, 180, 2, 66, "gable windows")
    add("wall_s_w", "wall", -T, S, 30, 91, T, H - 30, "south wall")
    add("wall_s_e", "wall", 266, S, 30, E + T - 266, T, H - 30, "south wall")
    post("post_se", c.kitchen_w, 195)
    post("post_ne", nx0, ny1, PILLAR_W, 7.0, "pillar south of the recess, floor to the vaulted ceiling")
    # the brick fireplace, with its firebox open at the floor: 30 in wide, 26 in high
    add("fireplace_n", "brick", E - 10, 150, 0, 10, 11, H, "brick fireplace")
    add("fireplace_s", "brick", E - 10, 191, 0, 10, 11, H, "brick fireplace")
    add("fireplace_top", "brick", E - 10, 161, 26, 10, 30, H - 26, "brick fireplace")
    add("fireplace_box", "firebox", E - 2, 161, 0, 2, 30, 26, "firebox")
    add("fireplace_hearth", "firebox", E - 10, 161, 0, 8, 30, 0.5, "firebox floor")
    # three wood shelves on pipe brackets, on the east wall between the office's sliding door and the fireplace
    for i, (y, ln, z) in enumerate(((ny1 + T + 2, 17.0, 46.0), (ny1 + T + 1, 48.0, 58.0), (ny1 + T + 16, 16.0, 70.0))):
        add(f"wall_shelf{i}", "wallshelf", E - 8, y, z, 8, ln, 1.5, "wall shelf")
    add("stair_well", "stair", 0, 300, -0.5, 85, S - 300, 1, "stair opening")
    add("stair_rail_n", "rail", 0, 298, 0, 87, 2, 38, "stair rail")
    add("stair_rail_e", "rail", 85, 298, 0, 2, S - 298, 38, "stair rail")
    # the dining table: its north end 43 in clear of the office's front wall and
    # its sliding door, as in the photographs (it was drawn 3 in from that wall)
    add("f_table", "furniture", 196, TABLE_Y, 28.5, 40, 108, 1.5, "dining table")
    for i, (lx, ly) in enumerate(((198, TABLE_Y + 2), (232, TABLE_Y + 2), (198, TABLE_Y + 104), (232, TABLE_Y + 104))):
        add(f"f_table_leg{i}", "furniture", lx, ly, 0, 3, 3, 28.5, "table leg")
    # the new couch: larger and squarer than the grey one in the photos, in a spice
    # colour. Its size is not measured: 94 x 40 in is a deep three-seater.
    add("f_sofa_seat", "sofa", 145, 254, 0, 94, 40, 17, "couch (new: larger, square, spice)")
    add("f_sofa_back", "sofa", 145, 254, 17, 94, 9, 15, "couch back")
    add("f_rug", "rug", 140, 290, 0, 100, 70, 0.4, "rug")
    return out


# ----------------------------------------------------------------------------
# Fronts, open doors, collisions and walkways. The site draws the fronts from the
# same rectangles the door check swings, so the picture and the check cannot part.
# ----------------------------------------------------------------------------
DRAWER_TRAVEL = 20.0     # in, a full-extension drawer pulled out
DW_DOOR, OVEN_DOOR, FREEZER_TRAVEL, MW_TRAVEL = 26.0, 21.0, 24.0, 16.0
PANTRY_DOOR_W = 36.0
SOLID = ("base", "upper", "tall", "appliance", "panel", "filler", "counter", "waterfall", "shelf", "openshelf", "door")
ROOM_SOLID = ("wall", "post", "brick")
TOL = 0.1                # in; boxes that only touch do not collide


def _face_w(b):
    if b["face"] == "SE":
        return b["door_w"]          # a diagonal corner cabinet: its face is the door across the corner
    return b["dy"] if b["face"] in ("E", "W") else b["dx"]


def front_rects(b: dict) -> list:
    """[u0, u1, z0, z1, kind] for each door and drawer front of a box. u runs
    along the face from the box's low corner; kind is door, drawer, corner or mw."""
    w = _face_w(b)
    z0 = b["z"] + TOE if b["kind"] == "base" else b["z"]
    z1 = b["z"] + b["dz"]
    half = w / 2
    f = b["fronts"]

    def doors(a, c):
        return [[0, half, a, c, "door"], [half, w, a, c, "door"]] if w >= 21 else [[0, w, a, c, "door"]]

    if f == "drawer3":
        return [[0, w, z0, z0 + 15, "drawer"], [0, w, z0 + 15, z0 + 25, "drawer"], [0, w, z0 + 25, z1, "drawer"]]
    if f == "door2+apron":
        # an apron-front sink: its apron covers the top of the box, the doors stop under it
        a = b.get("apron_h", 8.5)
        return doors(z0, z1 - a) + [[0, w, z1 - a, z1, "apron"]]
    if f in ("door2+drawer", "door2+false"):
        return doors(z0, z1 - 5) + [[0, w, z1 - 5, z1, "drawer" if f == "door2+drawer" else "false"]]
    if f == "corner":
        # a bifold corner door: only the 12 in beside the next cabinet is a leaf
        return [[w - 12, w, z0, z1, "corner"]]
    if f == "door2":
        return doors(z0, z1)
    if f == "diag":
        return [[0, w, z0, z1, "door"]]
    if f == "door1":
        return [[0, w, z0, z1, "door"]]
    if f == "door1tall":
        return [[0, w, z0 + TOE, z0 + 60, "door"], [0, w, z0 + 60, z1, "door"]]
    if f == "microwave":
        return [[0, w, z0, z0 + 10, "drawer"], [0, w, z0 + 10, z1, "mw"]]
    if f == "trash":
        # Pius BRC: a pull-out carrying two bins under a 6 in drawer; the pull-out slides like a drawer
        return [[0, w, z0, z1 - 6, "drawer"], [0, w, z1 - 6, z1, "drawer"]]
    if f == "spice":
        # Pius BSR: one tall front on a pull-out, a three-tier spice rack behind it
        return [[0, w, z0, z1, "drawer"]]
    return []


def _out(b, u0, u1, z0, z1, reach):
    """The box a front sweeps when it opens `reach` inches out of its face."""
    if b["face"] == "E":
        return b["x"] + b["dx"], b["y"] + u0, z0, reach, u1 - u0, z1 - z0
    if b["face"] == "W":
        return b["x"] - reach, b["y"] + u0, z0, reach, u1 - u0, z1 - z0
    if b["face"] == "S":
        return b["x"] + u0, b["y"] + b["dy"], z0, u1 - u0, reach, z1 - z0
    return b["x"] + u0, b["y"] - reach, z0, u1 - u0, reach, z1 - z0


def open_volumes(c: Config, boxes: list[dict]) -> list[dict]:
    """What each door, drawer and appliance door sweeps as it opens.

    A hinged leaf sweeps a quarter circle; its bounding box is taken, as wide as
    the leaf and as far out as the leaf is wide. A corner bifold folds inside its
    own 12 in and is not swept. Wall-cabinet doors are swept too: they hit a
    hood or a neighbour, never a person, and this check is about things."""
    out = []

    def add(b, name, u0, u1, z0, z1, reach, kind):
        x, y, z, dx, dy, dz = _out(b, u0, u1, z0, z1, reach)
        out.append({"id": f"{b['id']}:{name}", "of": b["id"], "kind": kind, "x": x, "y": y, "z": z, "dx": dx, "dy": dy, "dz": dz})

    for b in boxes:
        if not b["face"]:
            continue
        w = _face_w(b)
        if b["face"] == "SE":
            # the diagonal door, hinged at its sink-wall end (W, D): its free end swings out from (D, W) through
            # the room side to square out of the corner. The box round the leaf from 10 degrees open to fully open;
            # before that it is inside the cabinet's own box
            hx, hy, pts = b["x"] + b["dx"], b["y"] + b["side_d"], []
            for a in range(10, 95, 5):
                ang = math.radians(135 - a)
                pts += [(hx + s * w * math.cos(ang), hy + s * w * math.sin(ang)) for s in (0.0, 0.5, 1.0)]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            out.append({"id": f"{b['id']}:door0", "of": b["id"], "kind": "door", "x": min(xs), "y": min(ys), "z": b["z"],
                        "dx": max(xs) - min(xs), "dy": max(ys) - min(ys), "dz": b["dz"]})
            continue
        if b["kind"] in ("base", "upper", "tall"):
            for i, (u0, u1, z0, z1, kind) in enumerate(front_rects(b)):
                if kind == "door":
                    add(b, f"door{i}", u0, u1, z0, z1, u1 - u0, "door")
                elif kind == "drawer":
                    add(b, f"drawer{i}", u0, u1, z0, z1, DRAWER_TRAVEL, "drawer")
                elif kind == "mw":
                    add(b, f"mw{i}", u0, u1, z0, z1, MW_TRAVEL, "drawer")
        elif b["role"] == "dishwasher":
            add(b, "door", 0, w, 0, b["dz"], DW_DOOR, "door")
        elif b["role"] == "range":
            add(b, "oven", 0, w, 0, 30, OVEN_DOOR, "door")
        elif b["role"] == "fridge":
            add(b, "door_a", 0, w / 2, 30, 70, w / 2, "door")
            add(b, "door_b", w / 2, w, 30, 70, w / 2, "door")
            add(b, "freezer", 0, w, 3, 30, FREEZER_TRAVEL, "drawer")
        elif b["kind"] == "door":      # the pantry door, swinging out into the kitchen
            out.append({"id": f"{b['id']}:swing", "of": b["id"], "kind": "door", "x": b["x"] - b["dy"], "y": b["y"],
                        "z": 0, "dx": b["dy"], "dy": b["dy"], "dz": b["dz"]})
    return out


def _hit(a, b):
    return all(min(a[k] + a["d" + k], b[k] + b["d" + k]) - max(a[k], b[k]) > TOL for k in "xyz")


def collisions(boxes: list[dict], shell: list[dict]) -> list[list[str]]:
    """Pairs of solid things that occupy the same space. The microwave is left
    out (it sits inside a shelf bay or a cabinet niche by design), as are sinks,
    which are set into their counter. Shell against shell is not checked: the
    room outside the kitchen is approximate."""
    solid = [b for b in boxes if b["kind"] in SOLID and b["id"] != "microwave"]
    walls = [b for b in shell if b["kind"] in ROOM_SOLID]
    pairs = []
    for i, a in enumerate(solid):
        for b in solid[i + 1:]:
            if _hit(a, b):
                pairs.append([a["id"], b["id"]])
        for b in walls:
            if _hit(a, b):
                pairs.append([a["id"], b["id"]])
    return pairs


def blocked_doors(opens: list[dict], boxes: list[dict], shell: list[dict]) -> list[list[str]]:
    """[what opens, what it hits] for each door or drawer that cannot open."""
    solid = [b for b in boxes if b["kind"] in SOLID and b["id"] != "microwave"] + [b for b in shell if b["kind"] in ROOM_SOLID]
    out = []
    for o in opens:
        for b in solid:
            if b["id"] != o["of"] and _hit(o, b):
                out.append([o["id"], b["id"]])
                break
    return out


def walkways(c: Config, boxes: list[dict], shell: list[dict]) -> dict:
    """Clear passage on each side of the island, to the nearest fixed thing."""
    if c.island_len <= 0:
        w = c.kitchen_w - c.counter_d
        return {"west": w, "north": w, "south": w, "east": w}
    x0, y0 = RANGE_D + c.island_aisle, c.counter_d + c.island_north_aisle
    x1, y1 = x0 + c.island_top_d, y0 + c.island_len
    fixed = [b for b in boxes if b["kind"] in SOLID and not b["id"].startswith("isl_") and b["z"] < 36] + \
            [b for b in shell if b["kind"] in ROOM_SOLID + ("rail",)]
    far = 999.0
    west = min([x0 - (b["x"] + b["dx"]) for b in fixed if b["x"] + b["dx"] <= x0 + TOL and b["y"] < y1 and b["y"] + b["dy"] > y0], default=far)
    east = min([b["x"] - x1 for b in fixed if b["x"] >= x1 - TOL and b["y"] < y1 and b["y"] + b["dy"] > y0], default=far)
    north = min([y0 - (b["y"] + b["dy"]) for b in fixed if b["y"] + b["dy"] <= y0 + TOL and b["x"] < x1 and b["x"] + b["dx"] > x0], default=far)
    south = min([b["y"] - y1 for b in fixed if b["y"] >= y1 - TOL and b["x"] < x1 and b["x"] + b["dx"] > x0], default=far)
    return {"west": west, "north": north, "south": south, "east": east}


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _seg_in_rect(a, b, r):
    """Length of segment a-b inside the axis-aligned rect r = (x0, y0, x1, y1)."""
    (x0, y0, x1, y1) = r
    dx, dy = b[0] - a[0], b[1] - a[1]
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if p == 0:
            if q < 0:
                return 0.0
            continue
        t = q / p
        if p < 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
    return max(0.0, t1 - t0) * math.hypot(dx, dy)


def flow(c: Config) -> dict:
    """Distances a cook walks, measured as the NKBA measures them: centre front of
    each work centre, in straight lines."""
    range_y = CORNER + 24
    sink = (CORNER + 2 + 24 + 16.5, c.counter_d)
    rng = (c.counter_d, range_y + RANGE_W / 2)
    if c.fridge_at == "hall":
        fy = range_y + RANGE_W + 30 + 33 + 1.25
        fridge = (c.fridge_d, fy + FRIDGE_W / 2)
    else:
        fridge = (c.wall2_len + 5.0, NICHE_Y0 + c.alcove_w / 2)   # its door faces west
    has_island = c.island_len > 0
    ix0 = RANGE_D + c.island_aisle
    iy0 = c.counter_d + c.island_north_aisle
    rect = (ix0, iy0, ix0 + c.island_top_d, iy0 + c.island_len)
    prep = None
    if has_island and c.prep_sink:
        sb = next(b for b in island_bases(c) if b["fronts"] == "door2+false")
        prep = (ix0, sb["y"] + sb["w"] / 2)
    wet = prep or sink            # the sink the cook preps at
    legs = {"wet_range": _dist(wet, rng), "range_fridge": _dist(rng, fridge), "fridge_wet": _dist(fridge, wet)}
    cut = 0.0
    if has_island:
        for a, b in ((sink, rng), (rng, fridge), (fridge, sink)):
            cut = max(cut, _seg_in_rect(a, b, rect))
    return {
        "pt_sink": list(sink), "pt_range": list(rng), "pt_fridge": list(fridge),
        "pt_prep": list(prep) if prep else None, "island_rect": list(rect) if has_island else None,
        "leg_wet_range_ft": legs["wet_range"] / 12, "leg_range_fridge_ft": legs["range_fridge"] / 12,
        "leg_fridge_wet_ft": legs["fridge_wet"] / 12,
        "triangle_longest_ft": max(legs.values()) / 12,
        "triangle_shortest_ft": min(legs.values()) / 12,
        "triangle_total_ft": sum(legs.values()) / 12,
        "fridge_to_cleanup_sink_ft": _dist(fridge, sink) / 12,
        "island_cut_in": cut,
    }


# ----------------------------------------------------------------------------
# CATALOG — what can be chosen, what it costs, and where the price was seen.
#
# Read on 2026-11-12 by three web searches (cabinets, floors, everything else).
# No retailer page could be opened from the build machine, so every price here is
# from a search-result snippet or is an estimate. `v` says which:
#   "seen"      the figure was in a retailer's or maker's search snippet
#   "tag"       the figure is on a store tag in one of the person's own photos
#   "estimate"  arithmetic or a range from cost guides; no page states it
# None of them is a quote. Claim A2 owns that. Hex colours are approximations for
# the drawing only; order samples (claim P2).
# ----------------------------------------------------------------------------
def _c(name, hex_, ral=""):
    return {"name": name, "hex": hex_, "ral": ral}


COLORS = {
    # bright lowers (27estore RAL lacquer; any RAL can be ordered)
    "ultramarine": _c("Ultramarine blue", "#1E3A8A", "RAL 5002"),
    "gentian": _c("Gentian blue", "#0F5C8C", "RAL 5010"),
    "sky": _c("Sky blue", "#1F82C0", "RAL 5015"),
    "emerald": _c("Emerald green", "#2F6B3A", "RAL 6001"),
    "mint": _c("Mint green", "#0E7A45", "RAL 6029"),
    "terracotta": _c("Terracotta", "#A9562F", "RAL 8023"),
    "redorange": _c("Red orange", "#C4491C", "RAL 2001"),
    "yellow": _c("Traffic yellow", "#F2B600", "RAL 1023"),
    "red": _c("Traffic red", "#BE1622", "RAL 3020"),
    "bordo": _c("Bordo red (polyester)", "#7A1E2B"),
    "cobalt": _c("Cobalt pearl (polyester)", "#23408F"),
    # light uppers
    "signalwhite": _c("Signal white", "#ECECE7", "RAL 9003"),
    "purewhite": _c("Pure white", "#F1ECE1", "RAL 9010"),
    "oyster": _c("Oyster white", "#E3D9C6", "RAL 1013"),
    "ivory": _c("Ivory", "#DDC49A", "RAL 1014"),
    "lightgrey": _c("Light grey", "#C5C7C4", "RAL 7035"),
    "pastelgreen": _c("Pastel green", "#B9CEAC", "RAL 6019"),
    # IKEA
    "ikea_gloss_white": _c("RINGHULT high-gloss white", "#F5F5F2"),
    "ikea_graybrown": _c("VOXTORP high-gloss dark gray-brown", "#4A4543"),
    "ikea_matt_white": _c("VOXTORP matt white", "#F2F1EC"),
    "ikea_dark_gray": _c("VOXTORP dark gray", "#4B4D50"),
    # Lioher
    "azul_marino": _c("Luxe Azul Marino gloss", "#1F2A44"),
    "luxe_blanco": _c("Luxe Blanco gloss", "#F4F4F2"),
    # the contractor's shaker line
    "fairy_green": _c("Fairy Green", "#6F8F96"),
    "navy_blue": _c("Navy Blue", "#232B45"),
    "swan_white": _c("Swan White", "#EFEDE4"),
    "artisanal_ash": _c("Artisanal Ash", "#B9BCBC"),
    "timber": _c("Timber", "#B08A60"),
    "gs_black": _c("Black", "#1F2023"),
    # IKEA TERRSJÖ: one colour, a matt terracotta with vertical scallops (`texture` tells the drawing)
    "terrsjo": {"name": "TERRSJÖ red-brown wave pattern", "hex": "#A9542E", "texture": "wave"},
    # Pius Kitchen and Bath's Slim Shaker line: five finishes, hex read off product photos, not swatches.
    # `texture: "wood"` draws a wood grain on the front (oak veneer panel, solid wood frame).
    "pius_white_oak": {"name": "White Oak (Pius)", "hex": "#CFB08A", "ral": "", "texture": "wood"},
    "pius_dover_white": _c("Dover White", "#EEEBE3"),
    "pius_sage": _c("Sage Green", "#9DA88F"),
    "pius_nordic_ash": {"name": "Nordic Ash", "hex": "#DCCDB6", "ral": "", "texture": "wood"},
    "pius_shadow_grey": _c("Shadow Grey", "#77797A"),
}
# Every RAL Classic colour, as 27estore lacquers them: 'ral_5010' and so on (model/ral.py).
_RAL_ALL = ral.colors()
COLORS.update(_RAL_ALL)
_RAL_ALL_LOW = ["ral_5010", "ral_5002", "ral_5015", "ral_6001", "ral_6029", "ral_8023", "ral_2001", "ral_1023", "ral_3020"]
_RAL_ALL_UP = ["ral_1013", "ral_9010", "ral_9003", "ral_1014", "ral_7035", "ral_6019"]
_RAL_LOW = ["ultramarine", "gentian", "sky", "emerald", "mint", "terracotta", "redorange", "yellow", "red"]
_RAL_UP = ["signalwhite", "purewhite", "oyster", "ivory", "lightgrey", "pastelgreen"]
_BM = _RAL_LOW + _RAL_UP        # Bofronts matches any Benjamin Moore colour

# Modwalls' Kiln handmade ceramic, the glossy glazes on its colour-chip pages (the person's screenshots of
# modwalls.com, 11 December 2026: 70 glossy, 39 matte; the matte page was not seen). Hex colours are read by
# eye off the chip photographs, for the drawing only: the maker says a hand-mixed glaze cannot be matched on a
# screen, so order the 4 USD chips before choosing.
KILN_GLAZES = {k: {"name": n, "hex": h} for k, n, h in [
    ("snow", "Snow", "#E4EAE6"), ("milk_gloss", "Milk Gloss", "#F3F4F0"), ("eggshell", "Eggshell", "#E7E9DF"),
    ("bone", "Bone", "#EAE9DE"), ("magnolia", "Magnolia", "#F1ECE9"), ("vellum", "Vellum", "#E1E3D6"),
    ("corn_silk", "Corn Silk", "#EDEBC6"), ("citrus", "Citrus", "#EFF3D0"), ("malt", "Malt", "#C8BC9E"),
    ("cookie", "Cookie", "#CDD1B2"), ("glow", "Glow", "#C29174"), ("peony", "Peony", "#F4AE9C"),
    ("sunflower", "Sunflower", "#F5EA78"), ("limoncello", "Limoncello", "#E4E489"), ("mustard", "Mustard", "#E2C44E"),
    ("saffron", "Saffron", "#E2C25A"), ("goldfish", "Goldfish", "#ECB52E"), ("zest", "Zest", "#EFA832"),
    ("sherbet", "Sherbet", "#EA9F42"), ("pumpkin", "Pumpkin", "#EC7A20"), ("ember", "Ember", "#B4522A"),
    ("terra_cotta", "Terra Cotta", "#995A31"), ("siren", "Siren", "#8C2B2F"), ("henna", "Henna", "#793327"),
    ("wine", "Wine", "#4A2529"), ("sepia", "Sepia", "#3A3428"),
    ("silver_fox", "Silver Fox", "#D7E3D1"), ("celadon", "Celadon", "#D6EDD6"), ("mint", "Mint", "#B7DFCB"),
    ("honeydew", "Honeydew", "#C7E1A5"), ("sweet_pea", "Sweet Pea", "#CEE2A8"), ("shadow_green", "Shadow Green", "#C8CDAE"),
    ("smoke", "Smoke", "#ADB7A1"), ("jade", "Jade", "#A8C3A3"), ("pear", "Pear", "#C8D489"),
    ("succulent", "Succulent", "#8EC37D"), ("chartreuse", "Chartreuse", "#D5DB3A"), ("wheatgrass", "Wheatgrass", "#B4C33A"),
    ("matcha", "Matcha", "#A6B55A"), ("caper", "Caper", "#94A75A"), ("green_apple", "Green Apple", "#8BB432"),
    ("fern", "Fern", "#698E3A"), ("dill", "Dill", "#5D892E"), ("olive", "Olive", "#6A6A48"),
    ("gypsum", "Gypsum", "#727E73"), ("hunter_green", "Hunter Green", "#2E4E23"), ("oz_green", "Oz Green", "#2D594B"),
    ("opaline", "Opaline", "#8ECFBB"), ("splash", "Splash", "#A8D7DF"), ("water", "Water", "#A7D1DB"),
    ("brine", "Brine", "#C7D7D7"), ("mineral", "Mineral", "#B5CFD1"), ("mystical", "Mystical", "#B7CDD5"),
    ("macy_gray", "Macy Gray", "#AEBABE"), ("dusk", "Dusk", "#7C8D97"), ("summer_sky", "Summer Sky", "#5B92C3"),
    ("teal_agate", "Teal Agate", "#3E7E89"), ("lake_como", "Lake Como", "#2E545F"), ("jeans", "Jeans", "#5E6D7F"),
    ("chambray", "Chambray", "#3D597D"), ("french_blue", "French Blue", "#2C5989"), ("caspian_blue", "Caspian Blue", "#1E344F"),
    ("navy", "Navy", "#1B223F"), ("heather", "Heather", "#5B5985"), ("carbon", "Carbon", "#2D2F2D"),
    ("licorice", "Licorice", "#141414"),
]}

# Modwalls' Vita, a glossy 1 in porcelain mosaic (15/16 in tiles) on mesh-backed sheets, stocked and shipped in
# 1 to 3 business days. The blends of the person's screenshot of the Vita page (11 December 2026), each a white
# field with coloured tiles among it: `share` is the part of the tiles that are coloured and `mix` the colours,
# in equal parts. MCM's recipe is the maker's (its product page, the person's screenshot of 11 December 2026:
# 70% Rice, 6% each of Maui Blue, Teal, Marigold, Honey Bee and Sunset); the others' are read by eye off the
# sheet photographs, their own pages not seen. `field` is the white the blend is laid in, if not Vita White.
# The solids' hex colours (Maui Blue, Cruise, Lanai, Honey Bee, Marigold, Canyon Sun, Sunset) are sampled
# off the solid sheets in the person's screenshot of the Vita page; Teal has no sheet there and is by eye.
# `custom`: not one of Modwalls' stocked blends, so at 1 in it is ordered as a Vita Custom Color Mix.
VITA_WHITE = "#F3F4F1"
VITA_BLENDS = {k: {"name": n, "share": s, "mix": m, **x} for k, n, s, m, x in [
    ("mcm", "MCM", 0.30, ["#5BB6C5", "#1E7C84", "#E3CA3B", "#D3B367", "#CA6048"],
     {"field": "#E7E7E2", "recipe": "70% Rice; 6% each Maui Blue, Teal, Marigold, Honey Bee, Sunset",
      "url": "https://modwalls.com/collections/vita-porcelain-mosaic-tile/products/vita-mosaic-porcelain-tile-mcm-blend-gloss"}),
    # Two of our own, made to sit with the Pius sage (saturation 0.13) where MCM's brightest colours (Marigold
    # 0.87, Teal 0.63) do not (13 December 2026). Not Modwalls blends: at 1 in they are a Vita Custom Color Mix.
    # Mellowed: MCM without Marigold and Teal, with Cruise, a greyed aqua, and Canyon Sun, a dustier terracotta.
    ("mcm_mellow", "MCM mellowed", 0.30, ["#5BB6C5", "#A4C4C5", "#D3B367", "#B8705D"],
     {"field": "#E7E7E2", "custom": True, "recipe": "70% Rice; 7.5% each Maui Blue, Cruise, Honey Bee, Canyon Sun"}),
    # MCM with Lanai, the line's soft green, for Marigold: the green ties to the lower cabinets.
    ("mcm_lanai", "MCM + Lanai", 0.30, ["#5BB6C5", "#1E7C84", "#8BB68E", "#D3B367", "#CA6048"],
     {"field": "#E7E7E2", "custom": True, "recipe": "70% Rice; 6% each Maui Blue, Teal, Lanai, Honey Bee, Sunset"}),
    ("atrium", "Atrium", 0.05, ["#7B3F45", "#8C5E3C", "#A9805C"], {}),
    # Tango at 4 in: more of its colours than the rule below gives (4%), as the person asked on 13 December 2026
    ("tango", "Tango", 0.08, ["#1A1A1A", "#C0392B", "#9A9A9A", "#B8925E", "#4FC9CF", "#A8D5B0"], {"share_4in": 0.09}),
    ("primary", "Primary", 0.15, ["#D2232A", "#F7C925", "#1B3A9A", "#2E9B4F", "#5B2F86", "#F28C28"], {}),
    ("cosmo", "Cosmo", 0.15, ["#F3CF3A", "#F39A3A", "#7E5BA6", "#A9C64A", "#6AD0D0", "#C9B8E6", "#8E9A4E"], {}),
    ("springtime", "Springtime", 0.25, ["#B8D93B", "#F6D43A", "#3FD0E0", "#F6A23A"], {}),
    ("sunrise", "Sunrise", 0.35, ["#2A4FA0", "#5FA6E0", "#9ED8E8", "#F08A3C"], {}),
    ("harvest", "Harvest", 0.35, ["#A9C79A", "#6F8A4A", "#3E5A3A", "#C8B48A", "#E9D46A", "#9AA08F"], {}),
    ("southwest", "Southwest", 0.45, ["#D8382E", "#F07D2C", "#A0A0A0", "#5CCFD6", "#F2C53A"], {}),
    ("fruit_punch", "Fruit Punch", 0.55, ["#E2302E", "#F7D02C", "#3B6FD6", "#F28C28", "#7FD6D2", "#79B856"], {}),
]}


# Grout for the Vita mosaic and its 4 in variant (`splash_grout`); each tile names the one it has by default.
GROUTS = {k: {"name": n, "hex": h} for k, n, h in [
    ("charcoal", "Charcoal", "#3B3B3D"), ("warm_grey", "Warm grey", "#8E8A82"),
    ("pale_grey", "Pale grey", "#C9C6BF"), ("white", "White", "#E6E4DE"),
]}


def kiln_glazes(c) -> list[str]:
    """The Kiln wedge's glazes as chosen: 1 to 4 keys of KILN_GLAZES, in the order picked."""
    return [g for g in (s.strip() for s in c.splash_kiln.split(",")) if g]


def splash_label(c) -> str:
    """The backsplash as the bill names it: the catalog's label, and for the Kiln wedge its glazes
    and for the Vita mosaic its blend. configurator.js, splashLabel(), says the same."""
    s = CATALOG["backsplash"][c.backsplash]
    if c.backsplash == "kiln_wedge":
        names = [KILN_GLAZES[g]["name"] for g in kiln_glazes(c)]
        return s["label"] + ": " + (names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1])
    if "blends" in s:
        return s["label"] + ": " + VITA_BLENDS[c.splash_vita]["name"] + " blend, " + GROUTS[splash_grout(c)]["name"].lower() + " grout"
    return s["label"]


def splash_grout(c) -> str:
    """The grout of a Vita backsplash: the one chosen, or the tile's own."""
    return c.splash_grout or CATALOG["backsplash"][c.backsplash].get("grout_default", "white")


def splash_price(c) -> float:
    """USD per sq ft installed: the catalog's, or for a blend of our own at 1 in, the Vita custom mix's."""
    s = CATALOG["backsplash"][c.backsplash]
    if s.get("custom_usd_sqft") and VITA_BLENDS[c.splash_vita].get("custom"):
        return s["custom_usd_sqft"]
    return s["usd_sqft"]


CATALOG = {
    "cab_line": {
        # usd_lf: USD per linear foot of run, counted as IKEA counts its "$/lin.ft"
        # (the 10x10 price over 20 ft): wall length with base and wall cabinets,
        # fronts, hinges, drawers, legs, toe kicks and cover panels.
        "sektion_27e_gloss": {
            "label": "IKEA SEKTION boxes + 27estore high-gloss lacquer fronts",
            "vendor": "IKEA Renton + 27estore (online)", "usd_lf": 335.0, "v": "estimate",
            "range": "8,500 to 13,000 USD for this kitchen",
            "gloss": True, "integrated": "ask", "sheen": "gloss", "door": "slab",
            "lower": _RAL_LOW + ["bordo", "cobalt"], "upper": _RAL_UP, "handles": ["integrated", "push", "begripa", "cup_black", "bar_black"],
            "note": "The only route found with true high gloss, any RAL colour and a published price "
                    "(32 to 36 USD per sq ft of front). One product image shows a routed integrated handle; "
                    "no spec for it was found, so ask before ordering. About 6 to 7 weeks.",
            "url": "https://www.27estore.com/high-gloss-color-lacquered-cabinet-doors"},
        "ringhult_27e_hybrid": {
            "label": "IKEA RINGHULT gloss white uppers + 27estore gloss lowers",
            "vendor": "IKEA Renton + 27estore (online)", "usd_lf": 270.0, "v": "estimate",
            "range": "7,000 to 10,500 USD for this kitchen",
            "gloss": True, "integrated": "ask", "sheen": "gloss", "door": "slab",
            "lower": _RAL_LOW + ["bordo", "cobalt"], "upper": ["ikea_gloss_white"], "handles": ["integrated", "push", "begripa", "cup_black", "bar_black"],
            "note": "Cheapest gloss two-tone when the uppers are IKEA's own white, which open by push latch; "
                    "the two gloss surfaces come from two makers and will not match exactly.",
            "url": "https://www.ikea.com/us/en/cat/ringhult-high-gloss-white-fronts-700370/"},
        "voxtorp_gloss": {
            "label": "IKEA VOXTORP high gloss, integrated handle",
            "vendor": "IKEA Renton", "usd_lf": 225.0, "v": "tag",
            "range": "7,000 to 9,500 USD for this kitchen",
            "gloss": True, "integrated": True, "sheen": "gloss", "door": "slab-jpull",
            "lower": ["ikea_graybrown"], "upper": ["ikea_graybrown", "ikea_matt_white"], "handles": ["integrated", "begripa", "cup_black", "bar_black"],
            "note": "In stock, integrated handle, high gloss, but one colour in the US: dark gray-brown. "
                    "225 USD per linear ft on the tag in your photo.",
            "url": "https://www.ikea.com/us/en/cat/voxtorp-fronts-700359/"},
        "voxtorp_matt": {
            "label": "IKEA VOXTORP matt two-tone, integrated handle",
            "vendor": "IKEA Renton", "usd_lf": 215.0, "v": "estimate",
            "range": "7,000 to 9,500 USD for this kitchen",
            "gloss": False, "integrated": True, "sheen": "matt", "door": "slab-jpull",
            "lower": ["ikea_dark_gray"], "upper": ["ikea_matt_white"], "handles": ["integrated", "begripa", "cup_black", "bar_black"],
            "note": "Integrated handle and two tones from stock, but matt and not bright.",
            "url": "https://www.ikea.com/us/en/cat/voxtorp-fronts-700359/"},
        "sektion_bofronts": {
            "label": "IKEA SEKTION boxes + Bofronts 'Pull' lacquer fronts",
            "vendor": "IKEA Renton + Bofronts (online)", "usd_lf": 520.0, "v": "estimate",
            "range": "14,000 to 20,000 USD for this kitchen",
            "gloss": False, "integrated": True, "sheen": "satin", "door": "slab-jpull",
            "lower": _BM, "upper": _BM, "handles": ["integrated", "begripa", "cup_black", "bar_black"],
            "note": "A recessed integrated pull and any Benjamin Moore colour at no extra cost, with a "
                    "published price (15x30 door 277 USD). The sheen is not stated and is probably satin.",
            "url": "https://bofronts.com/en-us/collections/lacquer-2"},
        "gs_shaker": {
            "label": "GS painted shaker (your contractor's line)",
            "vendor": "GS, 4th Ave S, Seattle", "usd_lf": 160.0, "v": "estimate",
            "range": "put your contractor's quote here",
            "gloss": False, "integrated": False, "sheen": "matt", "door": "shaker",
            "lower": ["fairy_green", "navy_blue", "gs_black", "timber"], "upper": ["swan_white", "artisanal_ash", "fairy_green", "timber"],
            "handles": ["bar", "begripa", "cup_black", "bar_black"],
            "note": "The line in your showroom photo. No public price; a like line sells online at about "
                    "2,540 USD per 10x10, so this figure is a guess. Painted shaker with pulls.",
            "url": "https://www.checkbook.org/wa/seattle/cabinet-suppliers/gs-building-supply/ob7qf"},
        # `new`: added on 2026-11-21; the configurator marks it New.
        "gs_27e_lacquer": {
            "label": "GS boxes + 27estore high-gloss lacquer doors, any RAL colour",
            "vendor": "GS, 4th Ave S, Seattle + 27estore (online)", "usd_lf": 290.0, "v": "estimate", "new": True,
            "range": "8,000 to 12,000 USD for this kitchen; ask GS for a boxes-only price",
            "gloss": True, "integrated": "ask", "sheen": "gloss", "door": "slab",
            "lower": _RAL_ALL_LOW + [k for k in _RAL_ALL if k not in _RAL_ALL_LOW],
            "upper": _RAL_ALL_UP + [k for k in _RAL_ALL if k not in _RAL_ALL_UP],
            "handles": ["integrated", "push", "bar", "begripa", "cup_black", "bar_black"],
            "note": "Your contractor's GS cabinet boxes with doors and drawer fronts from 27estore: high gloss lacquer "
                    "on 3/4 in MDF, all four edges lacquered, made to any size up to 4 x 9 ft, in any of the 210 RAL Classic "
                    "colours shown (27estore says 207; ask which it does not make). 36 USD per sq ft of front (39 list); "
                    "pearl and metallic colours are 12 USD more per sq ft, which this price leaves out; a gloss back is 60% "
                    "more; under 40 sq ft pays a small-order fee. A routed pull (model 5330) is offered at extra cost, so ask "
                    "about the integrated handle. No public price for GS boxes alone: about 100 USD per linear ft is assumed "
                    "for them, and 27estore's lead time is not stated.",
            "url": "https://www.27estore.com/high-gloss-color-lacquered-cabinet-doors"},
        "sektion_terrsjo": {
            "label": "IKEA SEKTION + TERRSJÖ wave-pattern fronts",
            "vendor": "IKEA Renton", "usd_lf": 260.0, "v": "estimate", "new": True,
            "range": "7,500 to 10,000 USD for this kitchen",
            "gloss": False, "integrated": False, "sheen": "matt", "door": "slab",
            "lower": ["terrsjo"], "upper": ["ikea_matt_white", "terrsjo"],
            "handles": ["knob_match", "push", "begripa", "cup_black", "bar_black"],
            "note": "IKEA's scalloped accent front by Sarah Fager: a matt terracotta door with vertical waves, in one "
                    "colour only, with a colour-matched knob in the box. 85 USD for 15x30 in and 134 for 18x30 on the "
                    "store tag in your photo (about 27 to 36 USD per sq ft of front); 24x30 is 164 on ikea.com. Matt, not "
                    "gloss, and no integrated handle. The uppers here are VOXTORP matt white; TERRSJÖ can go on them too.",
            "url": "https://www.ikea.com/us/en/p/terrsjoe-door-red-brown-wave-pattern-40605385/"},
        "pius_slim_shaker": {
            "label": "Pius Slim Shaker, white oak (assembled, framed)",
            "vendor": "Pius Kitchen and Bath, 2462 1st Ave S, Seattle", "usd_lf": 200.0, "v": "estimate", "new": True,
            "range": "5,000 to 8,000 USD for this kitchen; ask Pius for a quote",
            "gloss": False, "integrated": False, "sheen": "matt", "door": "shaker", "rail": 1.25,
            "lower": ["pius_white_oak", "pius_sage", "pius_shadow_grey", "pius_nordic_ash"],
            "upper": ["pius_dover_white", "pius_white_oak", "pius_nordic_ash"],
            "handles": ["bar_black", "cup_black", "bar", "begripa", "push"],
            "note": "A slim-rail shaker in white oak: solid wood door frame, oak veneer on an HDF centre panel, solid "
                    "wood face frame, 1/2 in plywood box, 3/4 in plywood shelves, dovetail drawers, soft-close hinges "
                    "and full-extension glides; partial overlay doors on a framed box. Sold fully assembled (flat pack "
                    "on request) and in stock. Also in Dover White, Sage Green, Nordic Ash and Shadow Grey; your "
                    "photo pairs white uppers with oak lowers. Pius publishes no price: like assembled slim shakers sell "
                    "online at about 2,800 to 3,300 USD per 10x10 (140 to 165 USD per ft), and real oak from a local "
                    "showroom costs more, so 200 is a guess. The rail width is not stated; 1.25 in is drawn. Swatch "
                    "colours are read off photos.",
            "url": "https://www.piuskb.com/product-page/natural-slim-shaker"},
        "lioher_shop": {
            "label": "Local shop, Lioher finger-pull gloss doors",
            "vendor": "a Seattle-area cabinet shop", "usd_lf": 650.0, "v": "estimate",
            "range": "15,000 to 28,000 USD for this kitchen; quotes needed",
            "gloss": True, "integrated": True, "sheen": "gloss", "door": "slab-jpull",
            "lower": ["azul_marino"], "upper": ["luxe_blanco"], "handles": ["integrated", "begripa", "cup_black", "bar_black"],
            "note": "A routed finger-pull edge in high gloss, navy over white only. No list price found.",
            "url": "https://lioher.com/doors/fingerpull/"},
        "bauformat": {
            "label": "Bauformat Seattle, handleless gloss lacquer",
            "vendor": "Bauformat, 2605 Western Ave, Seattle", "usd_lf": 900.0, "v": "estimate",
            "range": "25,000 USD and up per kitchen",
            "gloss": True, "integrated": True, "sheen": "gloss", "door": "slab-channel",
            "lower": _RAL_LOW, "upper": _RAL_UP, "handles": ["integrated", "begripa", "cup_black", "bar_black"],
            "note": "German handleless cabinets with lacquered channels, exactly the look, at a showroom "
                    "20 minutes away. Another dealer puts kitchens at 25,000 USD and up.",
            "url": "https://bauformatseattle.com/showroom"},
    },
    "handles": {
        "integrated": {"label": "Integrated (no hardware)", "usd_each": 0.0, "v": "seen", "vendor": "the front maker", "url": ""},
        "push": {"label": "Push-to-open latches", "usd_each": 7.0, "v": "estimate", "vendor": "IKEA UTRUSTA or Blum", "url": ""},
        "begripa": {"label": "IKEA BEGRIPA half-round, one colour or mixed", "usd_each": 4.0, "v": "tag", "vendor": "IKEA Renton",
                    "url": "https://www.ikea.com/us/en/p/begripa-handle-yellow-half-round-50572600/"},
        "cup_black": {"label": "Matte black cup pull, 3.5 in", "usd_each": 6.5, "v": "seen", "vendor": "LynnsGraceland on Amazon",
                      "url": "https://www.amazon.com/dp/B09NLR9YR8?th=1"},
        "bar_black": {"label": "Matte black square bar pull, 160 mm centres", "usd_each": 2.2, "v": "seen", "vendor": "Rergy on Amazon, 10 for $21.95",
                      "url": "https://www.amazon.com/dp/B07RZRNTRR?th=1"},
        "bar": {"label": "Bar pulls", "usd_each": 6.0, "v": "estimate", "vendor": "the cabinet supplier", "url": ""},
        "knob_match": {"label": "TERRSJÖ colour-matched knob (in the box)", "usd_each": 0.0, "v": "seen", "vendor": "IKEA Renton",
                       "url": "https://www.ikea.com/us/en/p/terrsjoe-door-red-brown-wave-pattern-40605385/"},
    },
    "cab_install": {
        "pro": {"label": "Installer assembles and installs", "usd_lf": 180.0, "v": "estimate",
                "vendor": "IKEA-kitchen installer", "url": "https://www.inchcalculator.com/new-cabinets-cost-guide/"},
        "self_assemble": {"label": "You assemble the boxes, installer hangs them", "usd_lf": 100.0, "v": "estimate",
                          "vendor": "IKEA-kitchen installer", "url": "https://www.thumbtack.com/wa/seattle/cabinets-companies"},
    },
    "counter": {
        "quartz_calacatta": {"label": "Quartz, Calacatta look (MSI or Pental)", "usd_sqft": 95.0, "v": "estimate", "hex": "#F1EEE8", "vein": "#C9B48F",
                             "vendor": "Granite & Marble Specialties, Lynnwood", "url": "https://granitemarblewa.com/showrooms/lynnwood-wa/quartz-countertops/"},
        "ikea_kasker": {"label": "IKEA KASKER custom quartz", "usd_sqft": 60.0, "v": "seen", "hex": "#F2F0EC", "vein": "#D5CBB8",
                        "vendor": "IKEA Renton", "url": "https://www.hunker.com/13723444/ikea-countertops-kitchen-ideas-and-inspiration"},
        "quartz_premium": {"label": "Quartz, Caesarstone or Cambria marble look", "usd_sqft": 120.0, "v": "estimate", "hex": "#F4F1EA", "vein": "#B9A27A",
                           "vendor": "Granite & Marble Specialties, Lynnwood", "url": "https://fixr.com/costs/install-quartz-countertop"},
        "porcelain": {"label": "Sintered stone / porcelain", "usd_sqft": 90.0, "v": "seen", "hex": "#EDEAE4", "vein": "#BDB6A8",
                      "vendor": "a Lynnwood fabricator", "url": "https://www.fixr.com/costs/install-stone-slab-countertops"},
        # Concrete greys and soapstone. `look` tells the drawing how to paint the slab.
        "quartz_concrete_light": {"label": "Quartz, pale concrete (Caesarstone Fresh or Raw Concrete)", "usd_sqft": 100.0, "v": "estimate", "hex": "#D3D0C9", "vein": "#B9B5AC", "look": "concrete",
                                  "vendor": "a Lynnwood fabricator", "url": "https://angi.com/articles/how-much-do-caesarstone-countertops-cost.htm"},
        "quartz_concrete": {"label": "Quartz, concrete grey (Caesarstone Sleek or Rugged Concrete)", "usd_sqft": 100.0, "v": "estimate", "hex": "#9C9B96", "vein": "#7F7E79", "look": "concrete",
                            "vendor": "a Lynnwood fabricator", "url": "https://angi.com/articles/how-much-do-caesarstone-countertops-cost.htm"},
        "soapstone": {"label": "Soapstone, honed (natural stone; soft, darkens when oiled)", "usd_sqft": 95.0, "v": "estimate", "hex": "#454B49", "vein": "#C3CAC6", "look": "soapstone",
                      "vendor": "a Seattle-area stone yard", "url": "https://www.fixr.com/costs/soapstone-countertop-installation"},
        "quartz_soapstone": {"label": "Quartz, soapstone look (Silestone Charcoal Soapstone)", "usd_sqft": 95.0, "v": "estimate", "hex": "#3D4144", "vein": "#B4B9BB", "look": "soapstone",
                             "vendor": "a Lynnwood fabricator", "url": "https://slabwise.com/guides/cost-per-sq-ft-quartz-countertop"},
        "butcher": {"label": "Butcher block, edge grain", "usd_sqft": 55.0, "v": "seen", "hex": "#C99B66", "vein": "#B5854F",
                    "vendor": "a Lynnwood fabricator", "url": "https://slabwise.com/guides/countertop-cost"},
        "laminate": {"label": "High-pressure laminate", "usd_sqft": 35.0, "v": "seen", "hex": "#E9E7E2", "vein": "#E0DDD6",
                     "vendor": "a Lynnwood fabricator", "url": "https://www.inchcalculator.com/new-countertop-cost-guide/"},
    },
    "sink": {
        "ruvati_32": {"label": "Ruvati 32 in undermount workstation, 16 ga", "usd": 430.0, "v": "seen", "style": "undermount",
                      "vendor": "The Sink Boutique (online)", "url": "https://thesinkboutique.com/products/ruvati-roma-32-inch-undermount-stainless-steel-workstation-kitchen-sink-16-gauge-rvh8300"},
        "havsen": {"label": "IKEA HAVSEN apron-front, white", "usd": 299.0, "v": "tag", "style": "apron",
                   "vendor": "IKEA Renton", "url": "https://www.ikea.com/us/en/p/havsen-apron-front-sink-white-40359228/"},
        # Pius's 30 in single basin, read off its product page on 2026-11-30: overall 30-1/8 W x 19-7/8 front to
        # back, bowl 28-1/2 x 18-1/2 x 8-1/2 deep, minimum cabinet 33 W, "Supports required for installation. 3cm
        # Stone strongly recommended." The page gives no height for the 30; 10 in is the 33 in double's, and the
        # 30's bowl is an inch deeper. Pius's guide has no 33 in farmhouse base (only FSB36), so the SB33 under it
        # is cut for the apron, or Pius makes an FSB33: ask them.
        "pius_farmhouse_30": {"label": "Pius Rounded Ceramic Farmhouse Sink, 30 in single basin", "usd": 450.0,
                              "v": "estimate", "style": "apron", "new": True,
                              "w": 30.125, "d": 19.875, "h": 10.0, "apron_h": 10.0, "bowl": (28.5, 18.5, 8.5), "min_cab": 33,
                              "vendor": "Pius Kitchen and Bath, 2462 1st Ave S, Seattle",
                              "url": "https://www.piuskb.com/product-page/rounded-ceramic-farmhouse-sink",
                              "note": "Pius publishes no price; 30 in single-bowl fireclay farmhouse sinks sell for about "
                                      "350 to 600 USD, so 450 is a guess. Needs a support frame inside the cabinet and "
                                      "an SB33 cut for the apron (or an FSB33 from Pius)."},
        "kraus_32": {"label": "Kraus Kore 32 in workstation", "usd": 600.0, "v": "seen", "style": "undermount",
                     "vendor": "DirectSinks (online)", "url": "https://directsinks.com/collections/kitchen-sinks-with-off-set-drains/products/kraus-kore-32-inch-undermount-workstation-kitchen-sink"},
        "hillesjon": {"label": "IKEA HILLESJON stainless double bowl", "usd": 189.0, "v": "seen", "style": "undermount",
                      "vendor": "IKEA Renton", "url": "https://www.ikea.com/us/en/p/hillesjoen-double-bowl-dual-mount-sink-stainless-steel-30324890"},
    },
    "faucet": {
        # `style` tells the drawing what to build: a "spring" (an exposed coil with
        # the spray head docked on a side arm, the commercial look) or a "gooseneck"
        # (a plain high arc with a pull-down head). `h_in` is the maker's overall
        # height, deck to top; `reach_in` the spout reach. Both are for the drawing
        # and for clearance under the window header, not for any gate.
        "majsjon": {"label": "IKEA MAJSJON pull-down, spring, stainless", "usd": 199.0, "v": "tag", "vendor": "IKEA Renton",
                    "style": "spring", "h_in": 22.375, "reach_in": 9.0, "hex": "#C9CBCD", "body": "square", "arm": True,
                    "note": "The faucet on the showroom display: boxy body, cone spray head, coil with a side arm. 199 USD on the store tag; 229 on ikea.com.",
                    "url": "https://www.ikea.com/us/en/p/majsjoen-pull-down-kitchen-faucet-with-spray-stainless-steel-90610619/"},
        "taksjon": {"label": "IKEA TAKSJON pull-down, spring, stainless", "usd": 179.0, "v": "seen", "vendor": "IKEA Renton",
                    "style": "spring", "h_in": 18.875, "reach_in": 8.0, "hex": "#C9CBCD", "body": "round", "arm": True,
                    "note": "The same spring-and-arm idea as MAJSJON, 3.5 in shorter, round body, curved lever.",
                    "url": "https://www.ikea.com/us/en/p/taksjoen-pull-down-kitchen-faucet-with-spray-stainless-steel-10610500/"},
        "kraus_bolden": {"label": "Kraus Bolden KPF-1610SFS, spring, spot-free stainless", "usd": 215.0, "v": "seen", "vendor": "Kraus (online); Home Depot sells it for less",
                         "style": "spring", "h_in": 18.0, "reach_in": 8.75, "hex": "#C4C6C8", "body": "round", "arm": True,
                         "note": "The most-bought faucet of this kind: brass body, open coil, two-function head with a flow toggle, 180 degree swivel, 1.8 gpm. 214.95 at Kraus; 143 to 192 seen at Home Depot and Riverbend Home.",
                         "url": "https://www.kraususa.com/kitchen/kitchen-faucet-collections/bolden.html"},
        "delta_antoni": {"label": "Delta Antoni 18803-SP-DST, spring, Spotshield stainless", "usd": 613.0, "v": "seen", "vendor": "Delta (list; out of stock at deltafaucet.com)",
                         "style": "spring", "h_in": 19.75, "reach_in": 9.25, "hex": "#C8CACB", "body": "round", "arm": True,
                         "note": "Delta's pro-style spring with a magnetic docking head and a braided hose; closest in proportion to the IKEA one.",
                         "url": "https://www.deltafaucet.com/kitchen/product/18803-SP-DST"},
        "moen_align": {"label": "Moen Align 5923SRS, pre-rinse spring, Spot Resist stainless", "usd": 793.0, "v": "seen", "vendor": "Moen (online); 672 to 743 at supply houses",
                       "style": "spring", "h_in": 21.75, "reach_in": 10.0, "hex": "#C6C8CA", "body": "round", "arm": True,
                       "note": "Pre-rinse spring with the Power Boost button, a 68 in hose and a lifetime warranty. 793.28 web price against a 991.60 list.",
                       "url": "https://www.moen.com/products/Align/Align-Spot-Resist-Stainless-One-Handle-Pre-Rinse-Spring-Pulldown-Kitchen-Faucet/5923SRS"},
        "delta_trinsic_pro": {"label": "Delta Trinsic Pro 9659-AR-DST, spring, Arctic stainless", "usd": 629.0, "v": "seen", "vendor": "Splashes (online; chrome); Arctic Stainless lists at 970",
                              "style": "spring", "h_in": 18.375, "reach_in": 9.0, "hex": "#C8CACB", "body": "round", "arm": True,
                              "note": "A 360 degree spring spout with a magnetic docking head, 1.8 gpm; a Touch2O version exists. 535 to 629 seen for the chrome 9659-DST.",
                              "url": "https://www.deltafaucet.com/kitchen/product/9659-AR-DST"},
        "kohler_tournant": {"label": "Kohler Tournant K-77515-VS, semi-pro spring, Vibrant stainless", "usd": 984.0, "v": "seen", "vendor": "SupplyHouse / GN Kitchen & Bath (online); discontinued by Kohler",
                            "style": "spring", "h_in": 24.5625, "reach_in": 10.0, "hex": "#C2C4C6", "body": "round", "arm": False,
                            "note": "The tallest: 24 9/16 in with a removable coil and a three-function head, 1.5 gpm. Kohler has discontinued it; 750 to 985 while retailers have stock.",
                            "url": "https://www.supplyhouse.com/Kohler-K-77515-VS-Tournant-Semi-Professional-1-Handle-Pull-Out-Kitchen-Faucet-with-Spray-Stainless-Steel"},
        "macksjon": {"label": "IKEA MACKSJON pull-down", "usd": 109.0, "v": "seen", "vendor": "IKEA Renton",
                     "style": "gooseneck", "h_in": 16.5, "reach_in": 8.5, "hex": "#C9CBCD", "body": "round", "arm": False,
                     "url": "https://www.ikea.com/us/en/p/macksjoen-pull-down-kitchen-faucet-with-spray-stainless-steel-80600833/"},
        "delta_leland": {"label": "Delta Leland pull-down", "usd": 320.0, "v": "seen", "vendor": "Home Depot Lynnwood",
                         "style": "gooseneck", "h_in": 14.875, "reach_in": 9.5, "hex": "#C8CACB", "body": "round", "arm": False,
                         "url": "https://www.homedepot.com/p/204184513"},
        "moen_arbor": {"label": "Moen Arbor pull-down", "usd": 338.0, "v": "seen", "vendor": "Home Depot Lynnwood",
                       "style": "gooseneck", "h_in": 15.5, "reach_in": 7.875, "hex": "#C6C8CA", "body": "round", "arm": False,
                       "url": "https://www.homedepot.com/p/203399674"},
    },
    "hood": {
        # 30 in wall-mount chimney hoods, ducted, each with a flue cover that reaches a 96 in
        # ceiling. Prices seen on retailers' pages in November 2026. `style` tells the drawing
        # what to build: "pyramid" (a sloped canopy), "glass" (a slim body under a tilted glass
        # canopy) or "slab" (a thin flat canopy). `hex` is the finish; `shell` a second colour
        # on the canopy where the maker pairs two. Sizes drawn are typical, not the maker's.
        "hauslane_wm530_white": {"label": "Hauslane WM-530, matte white, pyramid", "usd": 289.99, "v": "seen", "vendor": "Best Buy (online)",
                                 "style": "pyramid", "hex": "#F1F0EC", "cfm": None,
                                 "note": "The white one in your sketch, for the least: a convertible pyramid chimney hood in matte white. "
                                         "289.99 at Best Buy. Its blower rating was not on the page seen; check it is at least 300 CFM.",
                                 "url": "https://www.bestbuy.com/product/hauslane-30-inches-convertible-wall-range-hood-matte-white/J3GWQPQC6Y"},
        "zline_kb4stx_wm": {"label": "ZLINE KB4STX-WM-30, stainless with white matte shell, 400 CFM", "usd": 512.99, "v": "seen", "vendor": "Home Depot (online)",
                            "style": "pyramid", "hex": "#C9CBCD", "shell": "#F1F0EC", "cfm": 400,
                            "note": "A stainless body with a white matte shell on the canopy, 400 CFM, ducted only. 512.99 at Home Depot.",
                            "url": "https://www.homedepot.com/p/ZLINE-Kitchen-and-Bath-30-in-400-CFM-Ducted-Vent-Wall-Mount-Range-Hood-with-White-Matte-Shell-in-Stainless-Steel-KB4STX-WM-30/321458108"},
        "cafe_cvw73014_white": {"label": "Cafe CVW73014MWM, matte white, glass canopy, 350 CFM", "usd": 1034.99, "v": "seen", "vendor": "online retailers (1,034.99 seen at Best Buy)",
                                "style": "glass", "hex": "#F1F0EC", "cfm": 350,
                                "note": "GE's Cafe line: a matte white chimney with a glass canopy, 350 CFM, convertible. 1,034.99 at Best Buy.",
                                "url": "https://www.pcrichard.com/cafe-30-in-convertible-chimney-style-range-hood-with-350-cfm-4-fan-speeds-and-2-halogen-lights-matte-white/CVW73014MWM.html"},
        "cosmo_63175s": {"label": "Cosmo COS-63175S, stainless, pyramid, 380 CFM", "usd": 214.86, "v": "seen", "vendor": "Home Depot (online)",
                         "style": "pyramid", "hex": "#C9CBCD", "cfm": 380,
                         "note": "The cheapest stainless chimney hood seen: Cosmo's Vista pyramid canopy with touch controls, 380 CFM, ducted. "
                                 "214.86 at Home Depot; 325.99 at Walmart the same week.",
                         "url": "https://www.homedepot.com/p/Cosmo-30-in-Ducted-Wall-Mount-Range-Hood-in-Stainless-Steel-with-Touch-Controls-LED-Lighting-and-Permanent-Filters-COS-63175S/207084058"},
        "zline_kl3": {"label": "ZLINE KL3-30, stainless, slim flat canopy, 400 CFM", "usd": 429.95, "v": "seen", "vendor": "ZLINE (online)",
                      "style": "slab", "hex": "#C9CBCD", "cfm": 400,
                      "note": "A thin flat canopy under a square flue cover, the plainest shape here; 400 CFM, convertible. 429.95 list at ZLINE; "
                              "one retailer shows it discontinued, so check stock.",
                      "url": "https://zlinekitchen.com/products/zline-30-wall-mount-range-hood-stainless-steel-kl3-30"},
    },
    "knife_strip": {
        # An 18 in magnetic strip, its centre 47 in off the floor: 10 in over the
        # counter, 6 in under the uppers, above both children's shoulders (34 and
        # 40 in). Not behind the range: steam and grease, and a reach over a burner.
        "backsplash": {"label": "On the backsplash, just south of the range", "usd": 20.0, "v": "estimate", "vendor": "IKEA Renton (KUNGSFORS magnetic knife rack)",
                       "url": "https://www.ikea.com/us/en/p/kungsfors-magnetic-knife-rack-stainless-steel-40334921/"},
        "fridge_panel": {"label": "On the side of the refrigerator housing", "usd": 20.0, "v": "estimate", "vendor": "IKEA Renton (KUNGSFORS magnetic knife rack)",
                         "url": "https://www.ikea.com/us/en/p/kungsfors-magnetic-knife-rack-stainless-steel-40334921/"},
        "none": {"label": "No strip: knives in a drawer", "usd": 0.0, "v": "estimate", "vendor": "none", "url": ""},
    },
    "backsplash": {
        "tile": {"label": "Tile", "usd_sqft": 40.0, "v": "estimate", "hex": "#EDEBE6", "vendor": "a tile setter",
                 "url": "https://www.homeadvisor.com/cost/kitchens/tile-backsplash-install"},
        # Hand-painted 4 in tile is 8 to 20 USD per sq ft and a setter 12 to 22; small
        # patterned tile sets slowly. The white field with accents is mostly plain tile.
        "talavera": {"label": "Spanish (Talavera) patterned tile, assorted 4 in", "usd_sqft": 55.0, "v": "estimate", "hex": "#2C4FA3", "look": "talavera",
                     "vendor": "a tile setter; tile from a Talavera importer (online)", "url": "https://dgfloors.com/talavera-tile-backsplash/"},
        "half_talavera": {"label": "Spanish tiles alternating with white 4 in tile", "usd_sqft": 50.0, "v": "estimate", "hex": "#8FA0C8", "look": "talavera_half",
                          "vendor": "a tile setter; tile from a Talavera importer (online)", "url": "https://dgfloors.com/talavera-tile-backsplash/"},
        "white_talavera": {"label": "White 4 in tile with Spanish tiles scattered through it", "usd_sqft": 45.0, "v": "estimate", "hex": "#F2F0EA", "look": "talavera_sparse",
                           "vendor": "a tile setter; tile from a Talavera importer (online)", "url": "https://dgfloors.com/mexican-tile-backsplash/"},
        # Edward Martin's Merrick 8x8 matte porcelain: Color Mix is nine geometric designs, one to a tile (stripes,
        # colour blocks and chevrons in charcoal, olive, sky blue, ochre and brick on cream), laid among the same
        # line's plain Ambient White as the Talavera tile is laid among white 4 in above. Merrick's solid colours
        # were 12.62 USD per sq ft (86.94 a box of 16, 6.89 sq ft) in search results of 3 December 2026; the Color
        # Mix and Ambient White pages could not be read, so their price is taken to be the same. Installed: the
        # tile, 15% over for cuts and for choosing which design goes where, and a setter at about 18 USD per sq ft
        # (8 in tile sets faster than 4 in).
        "merrick_mix": {"label": "Modern geometric 8 in tile (Merrick Color Mix), all patterned", "usd_sqft": 33.0, "v": "estimate", "new": True,
                        "hex": "#B9A98E", "look": "merrick", "vendor": "a tile setter; Merrick 8x8 matte porcelain from Edward Martin (online)",
                        "url": "https://www.edwardmartin.com/products/merrick-8x8-matte-porcelain-tile-in-color-mix"},
        "merrick_half": {"label": "Modern geometric 8 in tiles alternating with white 8 in tile", "usd_sqft": 33.0, "v": "estimate", "new": True,
                         "hex": "#D4CBBA", "look": "merrick_half", "vendor": "a tile setter; Merrick 8x8 matte porcelain, Color Mix and Ambient White, from Edward Martin (online)",
                         "url": "https://www.edwardmartin.com/products/merrick-8x8-matte-porcelain-tile-in-color-mix"},
        "merrick_white": {"label": "White 8 in tile with modern geometric tiles scattered through it", "usd_sqft": 33.0, "v": "estimate", "new": True,
                          "hex": "#EEEAE0", "look": "merrick_sparse", "vendor": "a tile setter; Merrick 8x8 matte porcelain, Ambient White with Color Mix, from Edward Martin (online)",
                          "url": "https://www.edwardmartin.com/products/merrick-8x8-matte-porcelain-tile-in-color-mix"},
        # the same, with Merrick's plain Acoustic Amber, New-Age Terracotta, Ska Blue and Folk Green among the
        # Color Mix tiles (two in five of the coloured tiles), and a few more coloured tiles in the white: 3 in 10
        "merrick_white_solids": {"label": "White 8 in tile with modern geometric and solid amber, terracotta, blue and green tiles scattered through it",
                                 "usd_sqft": 33.0, "v": "estimate", "new": True, "hex": "#E9E1D2", "look": "merrick_sparse_solids",
                                 "vendor": "a tile setter; Merrick 8x8 matte porcelain, Ambient White with Color Mix, Acoustic Amber, New-Age Terracotta, Ska Blue and Folk Green, from Edward Martin (online)",
                                 "url": "https://www.edwardmartin.com/collections/merrick"},
        # White 8 in tile with one course of accents at mid-height: white, white, white, a Color Mix tile, along
        # both walls. The course's bottom is level with the top of the tile under the window (its sill 44 less
        # 2.5 in), so under the window runs one plain course and the band continues each side of it: one accent every 32 in.
        "merrick_stripe": {"label": "White 8 in tile with a band of modern geometric tiles: white, white, white, accent",
                           "usd_sqft": 33.0, "v": "estimate", "new": True, "hex": "#ECE7DC", "look": "merrick_stripe", "stripe_z0": 41.5,
                           "vendor": "a tile setter; Merrick 8x8 matte porcelain, Ambient White with Color Mix, from Edward Martin (online)",
                           "url": "https://www.edwardmartin.com/products/merrick-8x8-matte-porcelain-tile-in-color-mix"},
        "quartz_slab": {"label": "Full-height quartz slab, matching the counter", "usd_sqft": 100.0, "v": "seen", "hex": "#F1EEE8",
                        "vendor": "the counter fabricator", "url": "https://slabwise.com/guides/how-to-price-a-full-height-stone-backsplash-vs-a-tile-backsplash"},
        # Modwalls' Kiln ceramic wedge: 4 x 6 in, about 8 mm thick, a 3/16 in grout joint, 44.95 USD per sq ft in
        # any of the glazes (product page, the person's screenshot of 11 December 2026). Laid point up and point
        # down by turns in level rows, every row the same, as the maker's photographs show; up to four glazes
        # (`splash_kiln`), each wedge one of them at random. Made to order: 11 to 12 weeks for 20 to 100 sq ft,
        # 20 sq ft the least order and 5 sq ft the least of a colour, custom orders not returnable. Installed:
        # the tile, 15% over for the cut wedges at every end and edge, and a setter at about 25 USD per sq ft
        # (a shaped tile with a joint to keep even on both slopes sets slowly). Shipping is not in it.
        "kiln_wedge": {"label": "Handmade ceramic wedges, 4 x 6 in, point up and point down (Modwalls Kiln)", "usd_sqft": 77.0, "v": "estimate", "new": True,
                       "hex": "#E2C44E", "look": "kiln_wedge", "glazes": KILN_GLAZES, "max_glazes": 4, "lead": "11 to 12 weeks",
                       "vendor": "a tile setter; Kiln ceramic wedge from Modwalls (online)",
                       "url": "https://modwalls.com/collections/kiln-handmade-ceramic-tile/products/kiln-ceramic-tile-wedge"},
        # Modwalls' Vita 1 in glossy porcelain mosaic: each stocked blend is 17.95 USD per sq ft (the MCM blend's
        # product page, the person's screenshot of 11 December 2026). Installed: 10% over, and a setter at about
        # 22 USD per sq ft for sheet mosaic. A blend of our own is a Vita Custom Color Mix, 24.95 USD per sq ft
        # (the Vita page, same screenshot): installed, about 50; its lead time varies with the quantity.
        "vita_mosaic": {"label": "Glossy 1 in porcelain mosaic, white with a blend of colours (Modwalls Vita)", "usd_sqft": 42.0, "v": "estimate", "new": True,
                        "hex": "#E8E6E0", "look": "vita", "blends": VITA_BLENDS, "white": VITA_WHITE, "grouts": GROUTS, "grout_default": "white",
                        "custom_usd_sqft": 50.0, "lead": "ships in 1 to 3 business days",
                        "vendor": "a tile setter; Vita porcelain mosaic from Modwalls (online)",
                        "url": "https://modwalls.com/collections/vita-porcelain-mosaic-tile"},
        # The same blends at 4 in: Modwalls' Element glossy porcelain 4 x 4, which its Vita pages say coordinates with
        # Vita and sell in the same colours (the MCM page names Element Rice, Marigold and Honey Bee; whether Element
        # has every colour of every blend, Teal and Sunset among them, was not read). There is no premixed 4 in
        # sheet: the setter lays the colours out, spread evenly, with fewer coloured tiles than the 1 in blend
        # (`density_drop`, in parts of the whole: 10 points fewer, never under half the blend's own share; a blend's
        # `share_4in` overrides it), as the person asked on 13 December 2026. Element was 17.95 USD a tile listing on the same pages, taken to be per sq
        # ft like Vita. Installed: 10% over, and a setter at about 20 USD per sq ft (4 in sets faster than mosaic).
        "element_4in": {"label": "Glossy 4 in porcelain tile, white with a blend of colours (Modwalls Element)", "usd_sqft": 40.0, "v": "estimate", "new": True,
                        "hex": "#E8E6E0", "look": "vita", "blends": VITA_BLENDS, "white": VITA_WHITE, "inches": 4, "grouts": GROUTS, "grout_default": "charcoal", "density_drop": 0.10,
                        "lead": "ships in 1 to 3 business days if each colour is stocked",
                        "vendor": "a tile setter; Element porcelain 4x4 gloss from Modwalls (online)",
                        "url": "https://modwalls.com/collections/vita-porcelain-mosaic-tile/products/vita-mosaic-porcelain-tile-mcm-blend-gloss"},
        "paint": {"label": "Painted wall for now", "usd_sqft": 0.0, "v": "estimate", "hex": "#F3F0E8", "vendor": "none", "url": ""},
    },
    "floor": {
        # wear in mil; usd_sqft is material only. `kind` is "lvp" unless said; a floor that is
        # not floating click LVP names its own `install` (labour per sq ft, its label and source)
        # and `waste`. `wear` None: the maker's figure was not read, so claim C14 fails until it is.
        "flooret_sig_soho": {"label": "Flooret Modin Signature, Soho (natural oak)", "usd_sqft": 4.95, "v": "seen", "wear": 40, "thick_mm": 7, "plank": [9, 72], "hex": "#C8A67A",
                             "vendor": "Flooret (online)", "url": "https://www.flooret.com/products/soho"},
        "flooret_sig_elmstead": {"label": "Flooret Modin Signature, Elmstead (mid brown oak)", "usd_sqft": 4.95, "v": "seen", "wear": 40, "thick_mm": 7, "plank": [9, 72], "hex": "#9E7B56",
                                 "vendor": "Flooret (online)", "url": "https://www.flooret.com/products/elmstead"},
        "flooret_base_soho": {"label": "Flooret Modin Base, Soho", "usd_sqft": 2.95, "v": "seen", "wear": 20, "thick_mm": 5.5, "plank": [7, 48], "hex": "#C8A67A",
                              "vendor": "Flooret (online)", "url": "https://www.flooret.com/soho-base"},
        "lifeproof_sterling": {"label": "LifeProof Sterling Oak", "usd_sqft": 3.69, "v": "seen", "wear": 22, "thick_mm": 6.5, "plank": [8.7, 72], "hex": "#CDB89A",
                               "vendor": "Home Depot, 2901 184th St SW, Lynnwood", "url": "https://homedepot.com/p/327346474"},
        "nucore_dolce": {"label": "NuCore Performance Dolce Oak", "usd_sqft": 3.79, "v": "seen", "wear": 20, "thick_mm": 6.5, "plank": [7, 48], "hex": "#B9986E",
                         "vendor": "Floor & Decor, 13200 Aurora Ave N, Seattle", "url": "https://www.flooranddecor.com/nucore-performance-flooring/dolce-oak-waterproof-rigid-core-luxury-vinyl-plank---cork-pad-101329555.html"},
        "coretec_pro_bedford": {"label": "COREtec Pro Plus Enhanced HD, Bedford Oak", "usd_sqft": 5.39, "v": "seen", "wear": 20, "thick_mm": 5, "plank": [9, 72], "hex": "#B79670",
                                "vendor": "Great Floors, 5501 196th St SW, Lynnwood", "url": "https://build.com/coretec-vv492-02005/s1881737"},
        "coretec_premium_coretta": {"label": "COREtec Originals Premium 9 in, Coretta Oak", "usd_sqft": 9.09, "v": "seen", "wear": 30, "thick_mm": 12, "plank": [9, 72], "hex": "#CDB592",
                                    "vendor": "Great Floors, 5501 196th St SW, Lynnwood", "url": "https://coretecfloors.com/en-us/products/coretec-premium/coretta-oak-vv457-02908"},
        "adura_almond": {"label": "Mannington ADURA Max, Swiss Oak Almond", "usd_sqft": 5.69, "v": "seen", "wear": 20, "thick_mm": 8, "plank": [7, 48], "hex": "#D2B48C",
                         "vendor": "Great Floors, 5501 196th St SW, Lynnwood", "url": "https://www.nfm.com/mannington-swiss-oak-almond-7-x-48-luxury-vinyl-plank-6966073/6966073.html"},
        "karndean_baltic": {"label": "Karndean Korlok Select, Baltic Washed Oak", "usd_sqft": 3.99, "v": "seen", "wear": 20, "thick_mm": 6.5, "plank": [9, 56], "hex": "#D6C3A3",
                            "vendor": "a Karndean dealer", "url": "https://carpetexchange.com/karndean/korlok-select-baltic-washed-oak-rkp8101-balticwashedoak.html"},
        "provenza_naturally": {"label": "Provenza Uptown Chic, Naturally Yours", "usd_sqft": 5.09, "v": "seen", "wear": 20, "thick_mm": 8, "plank": [7.15, 60], "hex": "#C6A77F",
                               "vendor": "Contract Furnishings Mart, Everett", "url": "https://nfm.com/provenza-vinyl-uptown-chic-naturally-yours-7-15-x-48-luxury-vinyl-plank/3355304.html"},
        # Seven boards at Floor & Decor, photographed 2026-11-21 (inputs/fd-*.json). Prices from the store tags;
        # names, sizes and the rest from the tags where legible and from flooranddecor.com search snippets.
        "fd_cypress_point_hb": {"label": "OptiMax Cypress Point Herringbone (light greige oak look)", "usd_sqft": 4.89, "v": "tag", "new": True,
                                "kind": "hybrid", "lay": "herringbone", "wear": None, "thick_mm": 9, "plank": [5, 25], "hex": "#C9B9A4",
                                "install": {"label": "Herringbone hybrid plank installation", "usd_sqft": 5.50,
                                            "url": "https://dgfloors.com/herringbone-vinyl-flooring/"}, "waste": 0.15,
                                "note": "Waterproof, PVC-free hybrid resilient plank with a cork pad, laid as herringbone. 4.89 on the tag; 4.39 seen online. Herringbone costs more to lay and wastes more.",
                                "vendor": "Floor & Decor, 13200 Aurora Ave N, Seattle", "url": "https://www.flooranddecor.com/optimax-flooring/cypress-point-herringbone-hybrid-resilient-flooring-101156230.html"},
        "fd_maple_clearance": {"label": "Hard maple, smooth (clearance; name on the tag not legible)", "usd_sqft": 4.11, "v": "tag", "new": True,
                               "kind": "solid", "wear": None, "thick_mm": 19, "plank": [3.25, 42], "hex": "#C2A68C",
                               "install": {"label": "Nail-down hardwood installation", "usd_sqft": 5.00,
                                           "url": "https://www.homeadvisor.com/cost/flooring/install-wood-flooring"}, "waste": 0.10,
                               "note": "Clearance, while supplies last: 4.11, was 5.39 (24% off). A maple strip floor under the store's hardness chart; read its name, thickness and finish off the box before counting on it, and buy the whole floor at once.",
                               "vendor": "Floor & Decor, 13200 Aurora Ave N, Seattle", "url": "https://www.flooranddecor.com/clearance-wood"},
        "fd_marcel_red_oak": {"label": "Marcel Red Oak, smooth solid hardwood (pale, made in Canada)", "usd_sqft": 5.49, "v": "tag", "new": True,
                              "kind": "solid", "wear": 250, "wear_v": "estimate", "thick_mm": 19, "plank": [3.25, 42], "hex": "#D3C6AE",
                              "install": {"label": "Nail-down hardwood installation", "usd_sqft": 5.00,
                                          "url": "https://www.homeadvisor.com/cost/flooring/install-wood-flooring"}, "waste": 0.10,
                              "note": "3/4 in solid red oak, prefinished. A wood floor states no wear layer: 250 mil is the wood above the tongue, which can be sanded and refinished several times.",
                              "vendor": "Floor & Decor, 13200 Aurora Ave N, Seattle", "url": "https://www.flooranddecor.com/solid-hardwood-wood"},
        "fd_gunstock_red_oak": {"label": "Gunstock Red Oak, smooth engineered hardwood", "usd_sqft": 3.69, "v": "tag", "new": True,
                                "kind": "engineered", "wear": None, "thick_mm": 9.5, "plank": [3.25, 36], "hex": "#9A5F33",
                                "install": {"label": "Staple-down engineered hardwood installation", "usd_sqft": 4.50,
                                            "url": "https://www.angi.com/articles/engineered-hardwood-flooring-installation-cost.htm"}, "waste": 0.10,
                                "note": "3/8 in engineered red oak in a gunstock (orange-brown) stain, random lengths. The wood veneer on top is the wear layer; its thickness was not legible on the tag.",
                                "vendor": "Floor & Decor, 13200 Aurora Ave N, Seattle", "url": "https://www.flooranddecor.com/engineered-hardwood-wood/gunstock-red-oak-smooth-engineered-hardwood-100710961.html"},
        "fd_rustic_natural_red_oak": {"label": "Rustic Natural Red Oak, smooth engineered hardwood (made in USA)", "usd_sqft": 3.69, "v": "tag", "new": True,
                                      "kind": "engineered", "wear": None, "thick_mm": 9.5, "plank": [3.25, 36], "hex": "#C99A66",
                                      "install": {"label": "Staple-down engineered hardwood installation", "usd_sqft": 4.50,
                                                  "url": "https://www.angi.com/articles/engineered-hardwood-flooring-installation-cost.htm"}, "waste": 0.10,
                                      "note": "3/8 in engineered red oak, natural finish, rustic grade (knots and strong grain). The veneer's thickness was not legible on the tag.",
                                      "vendor": "Floor & Decor, 13200 Aurora Ave N, Seattle", "url": "https://www.flooranddecor.com/engineered-hardwood-wood/rustic-natural-red-oak-smooth-engineered-hardwood-101380236.html"},
        "fd_nucore_honeycomb": {"label": "NuCore Performance Honeycomb (NatureMatch, honey oak look)", "usd_sqft": 3.99, "v": "tag", "new": True,
                                "kind": "lvp", "wear": None, "thick_mm": 6.5, "plank": [7, 48], "hex": "#CDAE84",
                                "note": "Waterproof rigid core vinyl with a cork pad; NatureMatch embossing in register with the grain. The wear layer was not legible on the tag.",
                                "vendor": "Floor & Decor, 13200 Aurora Ave N, Seattle", "url": "https://www.flooranddecor.com/nucore-performance-flooring/honeycomb-waterproof-rigid-core-luxury-vinyl-plank---cork-pad-101068815.html"},
        "fd_nucore_glenridge": {"label": "NuCore Glenridge Oak (made in USA)", "usd_sqft": 2.99, "v": "tag", "new": True,
                                "kind": "lvp", "wear": None, "thick_mm": None, "plank": [7, 48], "hex": "#C2A27E",
                                "note": "Waterproof rigid core vinyl with a cork pad, the cheapest of the boards. Plank size estimated from the display; the wear layer and thickness were not legible on the tag.",
                                "vendor": "Floor & Decor, 13200 Aurora Ave N, Seattle", "url": "https://flooranddecor.com/nucore"},
    },
    "floor_removal": {
        "pro": {"label": "Installer removes and hauls the bamboo", "usd_sqft": 3.00, "v": "estimate", "vendor": "the flooring installer",
                "url": "https://contractorplus.app/resources/construction-costs/remove-flooring/tacoma-wa"},
        "diy": {"label": "You pull the bamboo; pay the dump", "usd_sqft": 0.35, "v": "estimate", "vendor": "transfer station", "url": ""},
    },
    "managed_by": {
        "self": {"label": "You hire the trades directly", "markup": 0.0, "v": "seen", "vendor": "", "url": ""},
        "gc": {"label": "A general contractor runs it", "markup": 0.18, "v": "seen", "vendor": "a general contractor",
               "url": "https://construction2style.com/contractor-markup-30-percent-normal-what-it-covers/"},
        # A contractor's quote goes here as one more option: `quote_usd` and `quote_desc` put its one price on
        # the bill, `covers` names the lines it replaces, and quoted() keeps every other line at this model's figure.
    },
    "pantry": {
        "open": {"label": "Lined with open shelves, walls as they are", "v": "estimate"},
        "door": {"label": "The same shelves behind a hinged door", "v": "estimate"},
        "cabinets": {"label": "Tall pantry cabinets, lower colour", "v": "estimate"},
    },
    "microwave_at": {
        "pantry": {"label": "On a 30 in shelf in the pantry"},
        "island": {"label": "Drawer microwave in the island"},
        "counter": {"label": "On the counter, as today"},
    },
    "island_waterfall": {
        # `usd_end`: the mitre and the extra fabrication for one end, over the slab itself, which is
        # priced at the chosen counter's installed rate per sq ft. Guides give 400 to 2,500 USD more
        # per waterfall end in quartz, all told; this model's figure for an end is about 1,600.
        "none": {"label": "No waterfall", "usd_end": 0.0, "v": "estimate", "vendor": "", "url": ""},
        "south": {"label": "One end, toward the living room", "usd_end": 600.0, "v": "estimate", "vendor": "the counter fabricator",
                  "url": "https://bobvila.com/articles/waterfall-countertop"},
        "both": {"label": "Both ends", "usd_end": 600.0, "v": "estimate", "vendor": "the counter fabricator",
                 "url": "https://bobvila.com/articles/waterfall-countertop"},
    },
    "fridge_at": {
        "hall": {"label": "Hall end of the long wall (the mock-up)"},
        "alcove": {"label": "Stays in the alcove"},
    },
}

# Every colour a line's maker offers can go on the lowers or on the uppers: each
# list is the maker's whole palette, with the colours meant for that position first.
for _line_ in CATALOG["cab_line"].values():
    _lo, _up = _line_["lower"], _line_["upper"]
    _line_["lower"] = _lo + [k for k in _up if k not in _lo]
    _line_["upper"] = _up + [k for k in _lo if k not in _up]

# Fixed work that no selection moves. usd is the typical figure from the trades
# search; all are estimates built from national guides with Seattle labour rates.
FIXED = {
    "demo": ("Demolition and disposal of the old kitchen", 1800.0, "a demolition crew", "https://angi.com/articles/how-to-demo-kitchen.htm"),
    "plumb_reconnect": ("Plumber: sink, faucet, disposal and dishwasher reconnect", 800.0, "a plumber", "https://bobvila.com/articles/cost-to-install-kitchen-faucet"),
    "undercab_labor": ("Electrician: under-cabinet lighting", 500.0, "an electrician", "https://homeadvisor.com/cost/electrical/install-under-cabinet-lighting"),
    "undercab_lights": ("IKEA MITTLED LED strips, driver and cords", 250.0, "IKEA Renton", "https://www.ikea.com/us/en/p/mittled-led-kitchen-cntrtp-lighting-strip-dimmable-white-10455434/"),
    "drywall_paint": ("Drywall patch and kitchen repaint", 1500.0, "a painter", "https://www.angi.com/articles/how-much-does-it-cost-paint-room/wa/seattle"),
    # the chimney hood and the uppers drawn in the owner's sketch of November 2026
    "hood_install": ("Installer and electrician: wall-mount chimney hood on the old hood's duct and circuit, cabinet over it removed", 750.0,
                     "an appliance installer", "https://www.bobvila.com/articles/range-hood-installation-cost/"),
    "glass_doors": ("Glass-panel fronts in the cabinet line's frame: the wine cabinet's door and the corner cabinet's door", 300.0,
                    "the cabinet supplier", ""),
    "wine_lattice": ("Diamond wine lattice for the 15 in wall cabinet, white oak", 150.0, "a cabinet shop or online insert maker", ""),
    "open_shelves": ("Three 27 x 10 in solid oak shelves on hidden brackets", 240.0, "a cabinet shop", ""),
}
FRIDGE_MOVE = {
    "fridge_circuit": ("Electrician: new 120 V refrigerator receptacle at the hall end", 700.0, "an electrician", "https://angi.com/articles/cost-to-install-dedicated-circuit.htm"),
    "ice_line": ("Plumber: ice-maker water line to the hall end", 400.0, "a plumber", "https://homeguide.com/costs/refrigerator-water-line-installation-cost"),
}
PREP_SINK = {
    "prep_rough": ("Plumber: supply, drain and vent to the island through the floor, ceiling below patched", 3000.0, "a plumber", ""),
    "prep_bowl": ("15 in undermount bar sink", 250.0, "Ruvati (online)", ""),
    "prep_faucet": ("IKEA MACKSJON pull-down faucet", 109.0, "IKEA Renton", "https://www.ikea.com/us/en/p/macksjoen-pull-down-kitchen-faucet-with-spray-stainless-steel-80600833/"),
    "prep_cutout": ("Second sink cut-out in the island top", 250.0, "the counter fabricator", ""),
}
PANTRY = {
    "open": [("pantry_shelves", "Shelving lining the alcove: back and both sides (IKEA BOAXEL or site-built)", 300.0, "IKEA Renton", "https://www.ikea.com/us/en/p/boaxel-shelving-unit-white-s09392616")],
    "door": [("pantry_shelves", "Shelving lining the alcove: back and both sides (IKEA BOAXEL or site-built)", 300.0, "IKEA Renton", "https://www.ikea.com/us/en/p/boaxel-shelving-unit-white-s09392616"),
             ("pantry_door", "Hinged door: frame the opening to 36 in, prehung door, casing, paint", 1000.0, "a carpenter", "https://www.homeadvisor.com/cost/doors-and-windows/interior-door")],
    "cabinets": [],     # priced as 3 linear ft more of the chosen cabinet line
}
MICROWAVE = {
    "counter": [],
    "pantry": [("mw_outlet", "Electrician: receptacle at the pantry shelf", 350.0, "an electrician", "")],
    "island": [("mw_drawer", "24 in drawer microwave", 1300.0, "an appliance dealer", ""),
               ("mw_circuit", "Electrician: circuit to the island", 450.0, "an electrician", "")],
}
FLOOR_WORK = {      # per sq ft of floor, typical
    "floor_labor": ("Floating click LVP installation", 3.50, "the flooring installer", "https://www.countbricks.com/post/lvp-installation-cost"),
    "floor_prep": ("Subfloor prep and levelling", 1.00, "the flooring installer", "https://dgfloors.com/cost-to-install-lvp-flooring/"),
}
FLOOR_KIND = {"lvp": "LVP", "hybrid": "Hybrid plank", "solid": "Solid hardwood", "engineered": "Engineered hardwood"}
FLOOR_WASTE = 0.10          # planks ordered over floor measured; 7% is the low convention, 12 to 15% for diagonal lays
BASEBOARD_LF, BASEBOARD_USD = 500.0, 3.50   # ASSUMED length; remove and reinstall
FLOOR_TRIM_USD = 700.0      # transitions at two baths, flush stair nose, scribe at the rail posts
PERMITS_USD = 200.0         # L&I electrical 78.80 (seen) plus an Edmonds plumbing permit; not taxed
PANTRY_CAB_LF = 3.0


def _line(ref, desc, qty, unit, price, vendor, url, v, group):
    qty = round(qty, 2)      # the bill states two decimals; every sum uses the stated quantity
    return {"ref": ref, "description": desc, "qty_per_unit": qty, "unit": unit,
            "unit_price": round(price, 2), "price_currency": "USD", "vendor": vendor or "to be chosen",
            "vendor_pn": ref, "url": url, "basis": v, "group": group,
            "extended": round(qty * price, 2)}


def splash_over_range(c: Config, boxes: list[dict]) -> list[float]:
    """The tile over the range: across the gap between the wall cabinets either side of the hood, from the
    top of the backsplash up to the hood's underside, as the person asked on 18 December 2026.
    [y0, y1, z0, z1] in inches on the long wall; empty if there is no hood."""
    hood = next((b for b in boxes if b["id"] == "hood"), None)
    if hood is None:
        return []
    z0 = c.base_h + c.counter_t + c.upper_gap
    ups = [b for b in boxes if b["kind"] == "upper" and b["face"] == "E" and b["z"] <= z0 + 0.5]
    y0 = max([b["y"] + b["dy"] for b in ups if b["y"] + b["dy"] <= hood["y"] + 0.5], default=hood["y"])
    y1 = min([b["y"] for b in ups if b["y"] >= hood["y"] + hood["dy"] - 0.5], default=hood["y"] + hood["dy"])
    return [y0, y1, z0, hood["z"]] if hood["z"] > z0 else []


def quantities(c: Config, boxes: list[dict]) -> dict:
    tops = [b for b in boxes if b["kind"] == "counter"]
    counter_sqft = sum(b["dx"] * b["dy"] for b in tops) / 144.0
    range_y = CORNER + 24
    w1_run = (range_y) + ((CORNER + 24 + RANGE_W + 63) if c.fridge_at == "hall" else c.wall1_len - 4) - range_y - RANGE_W
    splash_in = w1_run + (c.wall2_len - c.counter_d) - c.window_w
    over = splash_over_range(c, boxes)
    over_sqft = (over[1] - over[0]) * (over[3] - over[2]) / 144.0 if over else 0.0
    fronts = 0
    for b in boxes:
        f = b["fronts"]
        fronts += {"drawer3": 3, "door2+drawer": 3, "door2+false": 3, "door2+apron": 2, "door2": 2, "door1": 1,
                   "door1tall": 2, "corner": 1, "diag": 1, "microwave": 1, "trash": 2, "spice": 1}.get(f, 0)
    run_lf = (c.wall1_len + c.wall2_len + c.island_len) / 12.0
    if c.fridge_at == "hall" and c.pantry == "cabinets":
        run_lf += PANTRY_CAB_LF
    frontage = sum((b["dy"] if b["dx"] <= c.counter_d + 0.01 and b["id"].startswith("top_w1") else b["dx"] if b["id"] == "top_w2" else b["dy"] if b["id"] == "isl_top" else 0) for b in tops)
    falls = [b for b in boxes if b["kind"] == "waterfall"]
    return {"waterfall_ends": len(falls), "waterfall_sqft": sum(b["dx"] * b["dz"] for b in falls) / 144.0,
            "counter_sqft": counter_sqft, "backsplash_sqft": splash_in * c.upper_gap / 144.0 + over_sqft, "splash_hood": over,
            "fronts": fronts, "cab_run_lf": run_lf, "counter_frontage_in": frontage,
            "floor_order_sqft": c.floor_area_sqft * (1 + CATALOG["floor"][c.floor].get("waste", FLOOR_WASTE))}


def bom_lines(c: Config, q: dict) -> list[dict]:
    """Every line of the job, before contingency and tax."""
    L = []
    cat = CATALOG
    line = cat["cab_line"][c.cab_line]
    L.append(_line("cabinets", line["label"], q["cab_run_lf"], "linear ft", line["usd_lf"], line["vendor"], line["url"], line["v"], "cab_line"))
    ins = cat["cab_install"][c.cab_install]
    L.append(_line("cab_install", "Cabinets: " + ins["label"].lower(), q["cab_run_lf"], "linear ft", ins["usd_lf"], ins["vendor"], ins["url"], ins["v"], "cab_install"))
    h = cat["handles"][c.handles]
    if h["usd_each"] > 0:
        L.append(_line("handles", h["label"], q["fronts"], "each", h["usd_each"], h["vendor"], h["url"], h["v"], "handles"))
    t = cat["counter"][c.counter]
    L.append(_line("counter", "Countertop, installed: " + t["label"], q["counter_sqft"], "sq ft", t["usd_sqft"], t["vendor"], t["url"], t["v"], "counter"))
    if q["waterfall_ends"]:
        wf = cat["island_waterfall"][c.island_waterfall]
        L.append(_line("waterfall_slab", "Island waterfall ends, installed: " + t["label"], q["waterfall_sqft"], "sq ft", t["usd_sqft"], t["vendor"], t["url"], t["v"], "island_waterfall"))
        L.append(_line("waterfall_mitre", "Waterfall mitre and fabrication, per end", q["waterfall_ends"], "each", wf["usd_end"], wf["vendor"], wf["url"], wf["v"], "island_waterfall"))
    s = cat["backsplash"][c.backsplash]
    if s["usd_sqft"] > 0:
        L.append(_line("backsplash", "Backsplash, installed: " + splash_label(c), q["backsplash_sqft"], "sq ft", splash_price(c), s["vendor"], s["url"], s["v"], "backsplash"))
    k = cat["sink"][c.sink]
    L.append(_line("sink", k["label"], 1, "each", k["usd"], k["vendor"], k["url"], k["v"], "sink"))
    f = cat["faucet"][c.faucet]
    L.append(_line("faucet", f["label"], 1, "each", f["usd"], f["vendor"], f["url"], f["v"], "faucet"))
    hd = cat["hood"][c.hood]
    L.append(_line("hood", "Vent hood: " + hd["label"], 1, "each", hd["usd"], hd["vendor"], hd["url"], hd["v"], "hood"))
    ks = cat["knife_strip"][c.knife_strip]
    if ks["usd"] > 0 and knife_strip(c):
        L.append(_line("knife_strip", "Magnetic knife strip: " + ks["label"].lower(), 1, "each", ks["usd"], ks["vendor"], ks["url"], ks["v"], "knife_strip"))
    for ref, (d, usd, ven, url) in FIXED.items():
        L.append(_line(ref, d, 1, "job", usd, ven, url, "estimate", "fixed"))
    if c.fridge_at == "hall":
        for ref, (d, usd, ven, url) in FRIDGE_MOVE.items():
            L.append(_line(ref, d, 1, "job", usd, ven, url, "estimate", "fridge_at"))
        for ref, d, usd, ven, url in PANTRY[c.pantry]:
            L.append(_line(ref, d, 1, "job", usd, ven, url, "estimate", "pantry"))
    if c.island_len > 0 and c.prep_sink:
        for ref, (d, usd, ven, url) in PREP_SINK.items():
            L.append(_line(ref, d, 1, "job", usd, ven, url, "estimate", "prep_sink"))
    for ref, d, usd, ven, url in MICROWAVE[c.microwave_at]:
        L.append(_line(ref, d, 1, "job", usd, ven, url, "estimate", "microwave_at"))
    fl = cat["floor"][c.floor]
    L.append(_line("floor", FLOOR_KIND[fl.get("kind", "lvp")] + ": " + fl["label"], q["floor_order_sqft"], "sq ft", fl["usd_sqft"], fl["vendor"], fl["url"], fl["v"], "floor"))
    for ref, (d, usd, ven, url) in FLOOR_WORK.items():
        if ref == "floor_labor" and "install" in fl:
            d, usd, url = fl["install"]["label"], fl["install"]["usd_sqft"], fl["install"]["url"]
        L.append(_line(ref, d, c.floor_area_sqft, "sq ft", usd, ven, url, "estimate", "floor_work"))
    rm = cat["floor_removal"][c.floor_removal]
    L.append(_line("floor_removal", "Old bamboo: " + rm["label"].lower(), c.floor_area_sqft, "sq ft", rm["usd_sqft"], rm["vendor"], rm["url"], rm["v"], "floor_removal"))
    L.append(_line("baseboard", "Baseboard removed and reinstalled", BASEBOARD_LF, "linear ft", BASEBOARD_USD, "the flooring installer", "", "estimate", "floor_work"))
    L.append(_line("floor_trim", "Transitions, stair nose and scribing at the rail", 1, "job", FLOOR_TRIM_USD, "the flooring installer", "", "estimate", "floor_work"))
    mb = cat["managed_by"][c.managed_by]
    return quoted(c, L, mb) if "quote_usd" in mb else L


def quoted(c: Config, L: list[dict], q: dict) -> list[dict]:
    """The bill with a contractor's quote in it: the quote first, as one line, then
    every line it does not cover. A backsplash it sets keeps only the tile's price.
    The configurator's bill() does the same (site/marketing/configurator.js)."""
    out = [_line("quote", q["quote_desc"], 1, "job", q["quote_usd"], q["vendor"], q["url"], q["v"], "managed_by")]
    for l in L:
        if l["ref"] in q["covers"] or (l["ref"] == "counter" and c.counter in q["covers_counter"]):
            continue
        if l["ref"] == "backsplash" and c.backsplash in q["splash_tile"]:
            s = CATALOG["backsplash"][c.backsplash]
            l = _line("backsplash", "Backsplash tile, set by the quote's tiler: " + splash_label(c), l["qty_per_unit"], "sq ft",
                      max(0.0, splash_price(c) - q["splash_labour_usd_sqft"]), s["vendor"].split(";")[-1].strip() if ";" in s["vendor"] else "a tile shop",
                      s["url"], "estimate", "backsplash")
        out.append(l)
    return out


def money(c: Config, lines: list[dict]) -> dict:
    sub = sum(l["extended"] for l in lines)
    markup = sub * CATALOG["managed_by"][c.managed_by]["markup"]
    cont = (sub + markup) * c.contingency
    tax = (sub + markup + cont) * c.sales_tax
    total = sub + markup + cont + tax + PERMITS_USD
    return {"subtotal_usd": sub, "markup_usd": markup, "contingency_usd": cont, "tax_usd": tax,
            "permits_usd": PERMITS_USD, "total_usd": total, "headroom_usd": c.budget_usd - total}


# ----------------------------------------------------------------------------
# A place for everything. The cabinets are divided into bays (a drawer, a shelf
# behind a door, a pantry shelf, a spot on a counter) and every thing listed in
# model/inventory.py is given a bay by rule, in whatever layout is chosen.
#
# The rules, in the order they bind:
#   1. A cleaning chemical goes under a sink (or, the soap pump, on the counter at
#      it) and nowhere else; no food goes under a sink; no cabinet holds both.
#      The owner's rule (requirement R11).
#   2. What the children fetch for themselves sits no higher than the smaller
#      child's shoulder. Alcohol and medicine sit above the taller child's reach.
#   3. A heavy thing is not kept above counter height.
#   4. One kind of thing stays in one cabinet, so there is one place to remember
#      (requirement R10). A kind is split only when no cabinet takes all of it.
#   5. Nothing used every day, and no food, goes in the cabinet over the range.
#      Only cleaning things go under a sink.
#   6. Among the places left, a kind goes nearest to where it is first used, the
#      more so the more often it is used; things used every day stay between knee
#      and eye, heavy things low, things used a few times a year out of that band,
#      and a thing goes in a compartment about as tall as it is.
# Rule 6 is a score (`score` in `stow`); the others are refusals. The kinds are
# placed in this order: what stands on a counter, the chemicals, then daily before
# weekly before yearly; in each, the children's and the adults-only kinds first,
# then the kinds too tall for an ordinary shelf, then the bulkiest.
# ----------------------------------------------------------------------------
STOW_GAP = 0.3           # in, left between things standing side by side
DRAWER_IN_D = 20.5       # in, the inside of a drawer front to back, in a 24 in base (a 21 in drawer box)
OVERHEAD = 1.25          # a child's standing overhead reach over their stature. ASSUMED round figure (A6 owns the statures)
FREQ_W = {3: 1.0, 2: 0.4, 1: 0.1}     # what a foot from the place of use costs: daily, weekly, a few times a year
# face -> (the direction to your right as you face the cabinet, the direction out of it toward you)
_FRAME = {"E": ((0.0, -1.0), (1.0, 0.0)), "W": ((0.0, 1.0), (-1.0, 0.0)),
          "S": ((1.0, 0.0), (0.0, 1.0)), "N": ((-1.0, 0.0), (0.0, -1.0))}
# what a person calls each place
PLACE = {
    "corner": "Corner carousel", "w1_b3d24": "Drawers between the corner and the range", "w1_b3d30": "Drawers beside the range, prep side",
    "w1_b33": "Base beside the refrigerator", "w1_b3d36": "Drawers at the hall end", "w1_u_corner": "Corner wall cabinet (glass door)",
    "w1_u30": "Wall cabinet beside the hood, corner side",
    "w1_u3040": "Wall cabinet beside the hood, prep side", "w1_u1840": "Wall cabinet beside the refrigerator",
    "w1_u_wine": "Wine cabinet over the prep counter",
    "w1_u_fridge": "Cabinet over the refrigerator", "w1_u3640": "Wall cabinet at the hall end",
    "w2_b24": "Base left of the sink", "w2_sink": "Under the sink", "w2_b3d18": "Drawers right of the dishwasher",
    "w2_open": "Open shelves left of the window", "w2_u33": "Wall cabinet over the dishwasher",
    "pantry": "Pantry (the old refrigerator alcove)", "ctr_range_n": "Counter beside the range, corner side",
    "ctr_range_s": "Counter beside the range, prep side", "ctr_fridge": "End of the long counter",
    "ctr_sink_l": "Counter left of the sink", "ctr_sink_r": "Counter right of the sink",
    "isl_trash": "Island, the drawer over the bins", "isl_spice": "Island, spice pull-out on the end",
}


def place_words(unit: str) -> str:
    if unit in PLACE:
        return PLACE[unit]
    if unit.startswith("isl_b"):
        return "Island, " + ("north" if unit.endswith("0") else "middle") + " base"
    return unit


def _inner(b, u0, u1, d0, d1):
    """Part of a box's inside as x, y, dx, dy: u runs along its face, d back from the face."""
    f = b["face"]
    if f == "E":
        return b["x"] + b["dx"] - d1, b["y"] + u0, d1 - d0, u1 - u0
    if f == "W":
        return b["x"] + d0, b["y"] + u0, d1 - d0, u1 - u0
    if f == "S":
        return b["x"] + u0, b["y"] + b["dy"] - d1, u1 - u0, d1 - d0
    return b["x"] + u0, b["y"] + d0, u1 - u0, d1 - d0


def _face_pt(b, u):
    f = b["face"]
    if f == "E":
        return [b["x"] + b["dx"], b["y"] + u]
    if f == "W":
        return [b["x"], b["y"] + u]
    if f == "S":
        return [b["x"] + u, b["y"] + b["dy"]]
    return [b["x"] + u, b["y"]]


def bays(c: Config, boxes: list[dict]) -> list[dict]:
    """Every compartment a thing can be kept in: its inside as a box, which way it
    is reached from (`face`), its kind, the cabinet it is part of (`host`), the
    place a person would name (`unit`), and the point a person stands at (`pt`).

    Insides are the usual ones for frameless cabinets: 3/4 in sides, a drawer 20 in
    front to back, a shelf every 10 in or so in a wall cabinet, one shelf behind the
    doors of a base. A shelf can be left out to stand a tall thing (`above`)."""
    out: list[dict] = []
    by = {b["id"]: b for b in boxes}

    def add(host, name, kind, face, x, y, z, dx, dy, dz, words, unit=None, front=-1, pt=None, fill=1.0, blind=False):
        out.append({"id": f"{host}:{name}", "host": host, "unit": unit or host, "kind": kind, "face": face,
                    "x": x, "y": y, "z": z, "dx": dx, "dy": dy, "dz": dz, "front": front, "fill": fill,
                    "blind": blind, "pt": pt, "words": words, "above": None})
        return out[-1]

    def cab(b, name, kind, u0, u1, d0, d1, z, dz, words, **kw):
        x, y, dx, dy = _inner(b, u0, u1, d0, d1)
        return add(b["id"], name, kind, b["face"], x, y, z, dx, dy, dz, words, pt=_face_pt(b, (u0 + u1) / 2), **kw)

    def stacked(rows):
        for lo, hi in zip(rows, rows[1:]):
            lo["above"] = hi["id"]

    def deep(b):
        return b["dx"] if b["face"] in ("E", "W") else b["dy"]

    for b in boxes:
        f = b["fronts"]
        w = _face_w(b) if b["face"] else 0.0
        if b["kind"] == "base" and f == "spice":
            # three wire tiers on the pull-out, each about a third of the inside's height, 4 in deep shelves
            # front to back down a 20 in rack: reached from the front once it is pulled out
            z0, z1 = b["z"] + TOE + 0.75, b["z"] + b["dz"] - 0.75
            t = (z1 - z0) / 3
            stacked([cab(b, f"t{i}", "shelf", 1.5, w - 1.5, 1.0, 21.0, z0 + i * t + 0.5, t - 1.0,
                         ("bottom tier", "middle tier", "top tier")[i], front=0) for i in range(3)])
            continue
        if b["kind"] == "base" and f in ("drawer3", "door2+drawer", "door2+false", "door2+apron", "microwave", "corner", "trash"):
            z0, z1 = b["z"] + TOE, b["z"] + b["dz"]
            if f == "corner":
                if b["id"].endswith("_return"):
                    continue
                lo = z0 + 0.75
                t = (z1 - 0.5 - lo - 0.75) / 2
                stacked([cab(b, "lower", "susan", w - 21, w - 1, 0.5, 20.5, lo, t, "lower tray", unit="corner"),
                         cab(b, "upper", "susan", w - 21, w - 1, 0.5, 20.5, lo + t + 0.75, t, "upper tray", unit="corner")])
                out[-1]["tallable"] = out[-2]["tallable"] = True
                continue
            drawers = [(i, r) for i, r in enumerate(front_rects(b)) if r[4] == "drawer"]
            if f == "trash":
                drawers = drawers[1:]           # the pull-out below holds the two bins, not things
            for n, (i, (_u0, _u1, rz0, rz1, _k)) in enumerate(drawers):
                h = rz1 - rz0
                word = ("bottom drawer", "middle drawer", "top drawer")[n] if len(drawers) == 3 else "top drawer" if f == "trash" else "drawer"
                cab(b, f"d{n}", "drawer", 1.5, w - 1.5, 0.75, 0.75 + DRAWER_IN_D, rz0 + 1.0, h - (2.5 if h >= 8 else 1.75), word, front=i)
            if f == "door2+drawer":
                lo = z0 + 0.75
                t = (z1 - 5.0 - 0.5 - lo - 0.75) / 2
                stacked([cab(b, "lower", "floor", 0.75, w - 0.75, 0.5, 23.0, lo, t, "behind the doors, on the bottom"),
                         cab(b, "upper", "shelf", 0.75, w - 0.75, 0.5, 23.0, lo + t + 0.75, t, "behind the doors, on the shelf")])
                out[-1]["tallable"] = out[-2]["tallable"] = True      # leave the shelf out and a 23 in thing stands here
            if f in ("door2+false", "door2+apron"):
                # the bowl, the trap and a disposal take the top and some of the floor: 70% of it is counted
                cab(b, "under", "undersink", 1.5, w - 1.5, 1.0, 21.0, z0 + 0.75, 14.0, "on the cabinet floor", fill=0.7)
        elif b["kind"] == "upper" and f == "diag":
            # two adjustable shelves, three compartments. Each shelf is a pentagon; it is counted as its two
            # wings, the strip along the long wall (reached as from the east) and the strip along the sink
            # wall (as from the south), which leaves only the small triangle behind the door's middle
            sd, W, n = b["side_d"], b["dx"], 3
            t = b["dz"] / n
            door = [b["x"] + (W + sd) / 2 + 0.5, b["y"] + (W + sd) / 2 + 0.5]
            wings = (("a", "E", b["x"] + 0.75, b["y"] + 0.75, sd - 0.75, W - 1.5),
                     ("b", "S", b["x"] + sd, b["y"] + 0.75, W - sd - 0.75, sd - 0.75))
            for wid, face, x, y, dx, dy in wings:
                rows = []
                for i in range(n):
                    word = ("bottom shelf", "second shelf", "top shelf")[i]
                    rows.append(add(b["id"], f"s{i}{wid}", "shelf", face, x, y, b["z"] + i * t + 0.75, dx, dy, t - 1.0, word, pt=door))
                    rows[-1]["seen"] = bool(b.get("glass"))
                stacked(rows)
        elif b["kind"] == "upper" and b.get("insert") == "wine":
            continue        # a diamond lattice for bottles lying down, not shelves: nothing in the inventory is stowed there
        elif b["kind"] == "openshelf":
            above = [o["z"] for o in boxes if o["kind"] == "openshelf" and o["x"] == b["x"] and o["z"] > b["z"]]
            top = b["z"] + b["dz"]
            word = ("bottom", "middle", "top")[OPEN_SHELF_Z.index(b["z"])] if b["z"] in OPEN_SHELF_Z else "open"
            row = add(b["id"], "on", "shelf", b["face"], b["x"] + 0.5, b["y"] + 0.5, top, b["dx"] - 1.0, b["dy"] - 1.0,
                      (min(above) - top - 0.5) if above else 12.0, f"{word} open shelf", unit="w2_open",
                      pt=_face_pt(b, _face_w(b) / 2))
            row["seen"] = True
        elif b["kind"] == "upper" and f in ("door2", "door1", "corner"):
            n = 1 if deep(b) > 20 else max(1, round(b["dz"] / 10.0))
            t = b["dz"] / n
            rows = []
            for i in range(n):
                word = "shelf" if n == 1 else ("bottom shelf", "second shelf", "third shelf", "top shelf")[i if i < n - 1 else 3]
                rows.append(cab(b, f"s{i}", "shelf", 0.75, w - 0.75, 1.0, deep(b) - 0.75, b["z"] + i * t + 0.75, t - 1.0, word, blind=(f == "corner")))
                rows[-1]["seen"] = bool(b.get("glass"))         # behind a glass front: on show with the door shut
                rows[-1]["deep"] = deep(b) > 20                 # over the refrigerator: 2 ft deep and high
            stacked(rows)
        elif b["kind"] == "tall":
            rows = [cab(b, f"s{i}", "pantry", 0.75, w - 0.75, 1.0, deep(b) - 0.75, b["z"] + 5.25 + i * 13.7, 12.9,
                        f"shelf {i + 1} from the floor", unit="pantry") for i in range(4)]
            rows += [cab(b, f"s{4 + j}", "pantry", 0.75, w - 0.75, 1.0, deep(b) - 0.75, b["z"] + 60.4 + j * 9.8, 9.0,
                         f"shelf {5 + j} from the floor", unit="pantry") for j in range(2)]
            stacked(rows)
        elif b["kind"] == "shelf":
            door = [c.wall2_len + 5.0, NICHE_Y0 + c.alcove_w / 2]      # where a person stands to reach in
            side = {"W": "back", "S": "north side", "N": "south side"}[b["face"]]
            add(b["id"], "on", "pantry", b["face"], b["x"] + 0.25, b["y"] + 0.25, b["z"] + b["dz"], b["dx"] - 0.5, b["dy"] - 0.5,
                12.5 if b["z"] < 70 else 16.0, f"{side}, the {b['z']:g} in shelf", unit="pantry", pt=door)
            if b["z"] == 16 and b["face"] == "W":
                # the floor under the shelves: the back 18 in of the recess, which leaves the front to stand in
                add(b["id"], "floor", "pantry", "W", b["x"] + b["dx"] - 18.0, b["y"] + 0.25, 0.0, 18.0, b["dy"] - 0.5,
                    15.0, "on the floor, at the back", unit="pantry", pt=door)

    # spots on the counters, against the wall: beside the range on each side, the end
    # of the long counter, and each side of the sink. The middle of the long counter
    # and the island top are left clear to work on.
    top, clear = c.base_h + c.counter_t, c.upper_gap - 1.0
    range_y, range_end = CORNER + 24, CORNER + 24 + RANGE_W
    south = by.get("top_w1_south")
    if south:
        end = south["y"] + south["dy"]
        add("top_w1_north", "range_n", "counter", "E", 1.0, range_y - 22.0, top, 24.0, 21.0, clear, "against the wall",
            unit="ctr_range_n", pt=[c.counter_d, range_y - 4.0])
        add("top_w1_south", "range_s", "counter", "E", 1.0, range_end + 1.0, top, 24.0, 19.0, clear, "against the wall",
            unit="ctr_range_s", pt=[c.counter_d, range_end + 4.0])
        add("top_w1_south", "fridge", "counter", "E", 1.0, end - 21.0, top, 24.0, 20.0, clear, "against the wall",
            unit="ctr_fridge", pt=[c.counter_d, end - 11.0])
    sink = by.get("sink")
    if sink:
        x0, x1 = c.counter_d + 1.5, sink["x"] + sink["dx"] + 2.5
        add("top_w2", "sink_l", "counter", "S", x0, 1.0, top, sink["x"] - 2.0 - x0, 24.0, clear, "against the wall",
            unit="ctr_sink_l", pt=[sink["x"] - 6.0, c.counter_d])
        add("top_w2", "sink_r", "counter", "S", x1, 1.0, top, c.wall2_len - 1.0 - x1, 24.0, clear, "against the wall",
            unit="ctr_sink_r", pt=[x1 + 4.0, c.counter_d])

    # a microwave on a pantry shelf or in a pantry cabinet takes its own width out of the bay it stands in
    mw = by.get("microwave")
    if mw:
        keep = []
        for b in out:
            hit = b["kind"] != "counter" and all(min(b[k] + b["d" + k], mw[k] + mw["d" + k]) - max(b[k], mw[k]) > TOL for k in "xyz")
            if not hit:
                keep.append(b)
                continue
            ax = "x" if _FRAME[b["face"]][0][0] else "y"
            lo, hi, m0, m1 = b[ax], b[ax] + b["d" + ax], mw[ax] - 0.5, mw[ax] + mw["d" + ax] + 0.5
            left, right = max(0.0, m0 - lo), max(0.0, hi - m1)
            if max(left, right) < 6.0:
                continue                      # the microwave fills it
            if left >= right:
                b["d" + ax] = left
            else:
                b[ax], b["d" + ax] = m1, right
            keep.append(b)
        ids = {b["id"] for b in keep}
        for b in keep:
            if b["above"] not in ids:
                b["above"] = None
        out = keep
    return out


def _bay_xy(b, a, back):
    """The point `a` from a bay's left edge as you face it and `back` out from its back wall."""
    (rx, ry), (ox, oy) = _FRAME[b["face"]]
    x0 = b["x"] if rx + ox > 0 else b["x"] + b["dx"]
    y0 = b["y"] if ry + oy > 0 else b["y"] + b["dy"]
    return x0 + a * rx + back * ox, y0 + a * ry + back * oy


def _sky_fit(sky, w, d, depth):
    """Where a w x d footprint stands on a skyline with the least reach forward: (a, back), or None."""
    best = None
    for a0, _a1, _t in sky:
        if a0 + w > sky[-1][1] + 1e-6:
            continue
        back = max(t for s0, s1, t in sky if s0 < a0 + w - 1e-6 and s1 > a0 + 1e-6)
        if back + d > depth + 1e-6:
            continue
        if best is None or back < best[1] - 1e-6:
            best = (a0, back)
    return best


def _sky_put(sky, a, w, back):
    new = []
    for s0, s1, t in sky:
        if s1 <= a + 1e-9 or s0 >= a + w - 1e-9:
            new.append([s0, s1, t])
            continue
        if s0 < a:
            new.append([s0, a, t])
        if s1 > a + w:
            new.append([a + w, s1, t])
    new.append([a, a + w, back])
    new.sort()
    return new


def stow(c: Config, boxes: list[dict], f: dict | None = None) -> dict:
    """Give every thing in the inventory a bay, by the rules above. Deterministic."""
    G, things = inventory.GROUPS, inventory.THINGS
    B = bays(c, boxes)
    bay = {b["id"]: b for b in B}
    units: dict[str, list[str]] = {}
    for b in B:
        units.setdefault(b["unit"], []).append(b["id"])
    f = f or flow(c)
    pts = {"range": f["pt_range"], "sink": f["pt_sink"], "fridge": f["pt_fridge"],
           "prep": f["pt_prep"] or [c.counter_d, CORNER + 24 + RANGE_W + 20.0],
           "dishwasher": [CORNER + 2 + 24 + 33 + DW_W / 2, c.counter_d]}
    kid_max, adult_min, heavy_max = c.kid_small_h * SHOULDER, c.kid_big_h * OVERHEAD, c.base_h + c.counter_t + 1.0

    # per bay: its width and depth as a thing meets them, and the skyline of what stands in it, from the back
    st = {}
    for b in B:
        along_x = bool(_FRAME[b["face"]][0][0])
        wide, deep = (b["dx"], b["dy"]) if along_x else (b["dy"], b["dx"])
        st[b["id"]] = {"depth": deep * b["fill"] + STOW_GAP, "dz": b["dz"], "sky": [[0.0, wide + STOW_GAP, 0.0]],
                       "n": 0, "dead": False, "kinds": set()}
    holds: dict[str, set] = {}        # unit -> {"food", "chemical"}
    placed: list[dict] = []
    unplaced: list[dict] = []

    def score(gid, b):
        g, kind, z, s = G[gid], b["kind"], b["z"], st[b["id"]]
        if bool(g.get("counter")) != (kind == "counter"):
            return None
        if (g.get("chemical") and kind not in ("undersink", "counter")) or (kind == "undersink" and "undersink" not in g["wants"]):
            return None
        if (g.get("kid") and z > kid_max) or (g.get("adult") and z < adult_min) or (g.get("heavy") and z > heavy_max):
            return None
        if b.get("hot") and (g["freq"] == 3 or g.get("food")):
            return None
        cost = FREQ_W[g["freq"]] * _dist(b["pt"], pts[g["near"]]) / 12.0 if g["near"] else 0.0
        cost += g["wants"].index(kind) * 0.75 if kind in g["wants"] else 4.0
        if g.get("heavy"):
            cost += 0.03 * z
        elif g["freq"] == 3:
            cost += 0.06 * max(0.0, 15.0 - z) + 0.12 * max(0.0, z - 62.0)
        elif g["freq"] == 2:
            cost += 0.5 if z < 10.0 or z > 66.0 else 0.0
        elif 20.0 <= z <= 62.0:
            cost += 1.5
        if b.get("deep"):
            cost += {3: 1.5, 2: 0.5, 1: -0.5}[g["freq"]]
        if b.get("seen"):         # an open shelf or a glass front: what is on show is chosen to be seen
            cost += -1.0 if g.get("show") else 0.5
        if kind == "susan" or b["blind"]:
            cost += 0.8 * g["freq"]
        others = len(s["kinds"] - {gid})
        cost += (2.5 if kind == "counter" else 0.4) * others        # one kind to a shelf, where there is a shelf to spare
        if b.get("tallable") and tallest[gid] <= 11.5:
            cost += 0.6                                             # leave the few tall places for tall things
        # a compartment about as tall as the tallest thing of the kind; a shelf above can be left out for it
        up = b["above"]
        tall = bay[up]["z"] + bay[up]["dz"] - z if up and not st[up]["dead"] and st[up]["n"] == 0 else 0.0
        if tallest[gid] <= s["dz"] + 1e-6:
            cost += 0.06 * (s["dz"] - tallest[gid])
        elif tallest[gid] > tall + 1e-6:
            cost += 2.0
        return cost

    def trial(unit, order, todo):
        """Stand `todo` in the bays `order` of one unit, on a copy of its state. -> (got, left, copy)"""
        s2 = {bid: dict(st[bid], sky=[seg[:] for seg in st[bid]["sky"]], kinds=set(st[bid]["kinds"])) for bid in units[unit]}
        got, left = [], list(todo)
        for bid in order:
            b, s, rest = bay[bid], s2[bid], []
            if s["dead"]:
                continue
            if b["kind"] == "drawer":         # seen from above: the long things first, in lanes; the short ones in front of them
                left = sorted(left, key=lambda t: (-max(t["d"], t["w"]), -min(t["d"], t["w"]), t["id"]))
            for t in left:
                if t["h"] > s["dz"] + 1e-6:
                    up = b["above"]
                    tall = bay[up]["z"] + bay[up]["dz"] - b["z"] if up else 0.0
                    if up and not s2[up]["dead"] and s2[up]["n"] == 0 and t["h"] <= tall + 1e-6:
                        s["dz"], s2[up]["dead"], s["merged"] = tall, True, up      # the shelf above is left out
                    else:
                        rest.append(t)
                        continue
                for rot, (w, d) in enumerate(((t["w"], t["d"]), (t["d"], t["w"]))):
                    hit = _sky_fit(s["sky"], w + STOW_GAP, d + STOW_GAP, s["depth"])
                    if hit:
                        s["sky"] = _sky_put(s["sky"], hit[0], w + STOW_GAP, hit[1] + d + STOW_GAP)
                        s["n"] += 1
                        x, y = _bay_xy(b, hit[0] + w / 2, hit[1] + d / 2)
                        along_x = bool(_FRAME[b["face"]][0][0])
                        got.append({"t": t["id"], "g": t["group"], "bay": bid, "unit": unit, "x": round(x, 2), "y": round(y, 2),
                                    "z": round(b["z"], 2), "rot": rot, "face": b["face"], "h": t["h"],
                                    "wx": w if along_x else d, "wy": d if along_x else w})
                        break
                else:
                    rest.append(t)
            left = rest
            if not left:
                break
        return got, left, s2

    def commit(g, gid, got, s2):
        for bid, s in s2.items():
            st[bid] = s
        for p in got:
            st[p["bay"]]["kinds"].add(gid)
            holds.setdefault(p["unit"], set()).update(k for k in ("food", "chemical") if g.get(k))
        placed.extend(got)

    by_group: dict[str, list[dict]] = {}
    by_id = {t["id"]: t for t in things}
    pins = dict(p.split("=") for p in c.stow_pins.replace(" ", "").split(";") if p)
    for tid, bid in pins.items():
        if tid not in by_id or bid not in bay:
            raise ValueError(f"stow_pins: {tid}={bid}: no such thing or place")
    for t in things:
        if t["id"] not in pins:
            by_group.setdefault(t["group"], []).append(t)
    tallest = {gid: max(t["h"] for t in ts) for gid, ts in by_group.items()}
    for t in things:
        tallest.setdefault(t["group"], t["h"])

    def rank(gid):
        g = G[gid]
        return (0 if g.get("counter") else 1 if g.get("chemical") else 2, -g["freq"], 0 if g.get("kid") or g.get("adult") else 1,
                0 if tallest[gid] > 12.5 else 1, -sum(t["w"] * t["d"] for t in by_group[gid]), gid)

    for gid in sorted(by_group, key=rank):
        g = G[gid]
        todo = sorted(by_group[gid], key=lambda t: (-t["h"], -t["d"], -t["w"], t["id"]))
        tried: set[str] = set()
        while todo:
            options = []
            for unit in units:
                if unit in tried:
                    continue
                if (g.get("chemical") and "food" in holds.get(unit, ())) or (g.get("food") and "chemical" in holds.get(unit, ())):
                    continue
                scored = sorted((sc, bid) for bid in units[unit] for sc in [score(gid, bay[bid])] if sc is not None)
                if not scored:
                    continue
                cost_of = {bid: sc for sc, bid in scored}
                got, left, s2 = trial(unit, [bid for _sc, bid in scored], todo)
                if got:
                    cost = sum(cost_of[p["bay"]] for p in got) / len(got)
                    options.append((bool(left), cost + 3.0 * len(left) / len(todo), unit, got, left, s2))
            if not options:
                break
            _part, _cost, unit, got, left, s2 = min(options, key=lambda o: (o[0], o[1], o[2]))
            commit(g, gid, got, s2)
            tried.add(unit)
            todo = left
        unplaced.extend(todo)

    # pinned things last, where the owner put them, in whatever room is left there
    for tid, bid in pins.items():
        t = by_id[tid]
        got, _left, s2 = trial(bay[bid]["unit"], [bid], [t])
        if got:
            commit(G[t["group"]], t["group"], got, s2)
        else:
            unplaced.append(t)

    # ---- what the claims read
    where: dict[str, list[str]] = {}
    for p in placed:
        if p["unit"] not in where.setdefault(p["g"], []):
            where[p["g"]].append(p["unit"])
    split = sorted(gid for gid, us in where.items() if len(us) > 1)
    mixed = sorted(u for u, ks in holds.items() if {"food", "chemical"} <= ks)
    far, far_what = 0.0, ""
    kid_over, adult_under = -kid_max, 99.0
    for p in placed:
        g, b = G[p["g"]], bay[p["bay"]]
        if g["freq"] == 3 and g["near"]:
            d = _dist(b["pt"], pts[g["near"]]) / 12.0
            if d > far:
                far, far_what = d, f"{g['label']}, in {place_words(p['unit']).lower()}, from the {g['near']}"
        if g.get("kid"):
            kid_over = max(kid_over, b["z"] - kid_max)
        if g.get("adult"):
            adult_under = min(adult_under, b["z"] - adult_min)
    merged = {s["merged"] for s in st.values() if s.get("merged")}
    return {
        "bays": [dict(b, dz=st[b["id"]]["dz"], used=st[b["id"]]["n"]) for b in B if b["id"] not in merged],
        "placed": placed,
        "unplaced": [t["id"] for t in unplaced],
        "where": where,
        "unplaced_labels": sorted({t["label"] for t in unplaced}),
        "split": [G[g]["label"] for g in split], "mixed": [place_words(u) for u in mixed],
        "far_ft": far, "far_what": far_what, "kid_over_in": kid_over, "adult_margin_in": adult_under,
        "kid_max_in": kid_max, "adult_min_in": adult_min,
    }


def stow_table(st: dict) -> list[dict]:
    """The plan as a person reads it: each place, each compartment in it, and what is in it."""
    by_id = {t["id"]: t for t in inventory.THINGS}
    bay = {b["id"]: b for b in st["bays"]}
    rows: dict = {}
    for p in st["placed"]:
        b = bay[p["bay"]]
        r = rows.setdefault((p["unit"], p["bay"]), {"place": place_words(p["unit"]), "unit": p["unit"], "bay": p["bay"],
                                                     "where": b["words"], "z": b["z"], "things": {}})
        label = by_id[p["t"]]["label"]
        r["things"][label] = r["things"].get(label, 0) + 1
    return sorted(rows.values(), key=lambda r: (r["place"], -r["z"], r["bay"]))


def build(config: Config | None = None) -> dict:
    """Resolve every derived quantity. Pure, deterministic, no I/O."""
    c = config or CONFIG
    for g in ("cab_line", "counter", "sink", "faucet", "hood", "knife_strip", "backsplash", "floor", "handles",
              "cab_install", "floor_removal", "managed_by", "pantry", "microwave_at", "fridge_at", "island_waterfall"):
        if getattr(c, g) not in CATALOG[g]:
            raise ValueError(f"{g}={getattr(c, g)!r} is not in CATALOG[{g!r}]: {sorted(CATALOG[g])}")
    glazes = kiln_glazes(c)
    if not 1 <= len(glazes) <= 4 or any(g not in KILN_GLAZES for g in glazes) or len(set(glazes)) < len(glazes):
        raise ValueError(f"splash_kiln={c.splash_kiln!r}: 1 to 4 different keys of KILN_GLAZES")
    if c.splash_grout and c.splash_grout not in GROUTS:
        raise ValueError(f"splash_grout={c.splash_grout!r} is not in GROUTS: {sorted(GROUTS)}")
    if c.splash_vita not in VITA_BLENDS:
        raise ValueError(f"splash_vita={c.splash_vita!r} is not in VITA_BLENDS: {sorted(VITA_BLENDS)}")
    if c.knife_strip == "fridge_panel" and c.fridge_at != "hall":
        raise ValueError("knife_strip='fridge_panel' needs the refrigerator housing at the hall end")
    if c.microwave_at == "island" and c.island_len <= 0:
        raise ValueError("microwave_at='island' needs an island")
    boxes = wall1(c) + wall2(c) + island(c) + alcove(c) + counters(c)
    for b in boxes:
        if b["face"] and b["kind"] in ("base", "upper", "tall"):
            b["rects"] = front_rects(b)
    shell = room(c)
    opens = open_volumes(c, boxes)
    hits = collisions(boxes, shell)
    blocked = blocked_doors(opens, boxes, shell)
    ways = walkways(c, boxes, shell)
    f = flow(c)
    st = stow(c, boxes, f)
    q = quantities(c, boxes)
    lines = bom_lines(c, q)
    m = money(c, lines)
    line = CATALOG["cab_line"][c.cab_line]
    fl = CATALOG["floor"][c.floor]

    # agreement between representations (rule 6): the boxes drawn on each wall
    # must fill the wall the contractor measured
    w1 = sum(b["dy"] for b in boxes if b["id"].startswith("w1_") and b["z"] == 0 and b["kind"] in ("base", "panel", "filler")) + RANGE_W + (FRIDGE_W if c.fridge_at == "hall" else 0)
    w2 = CORNER + sum(b["dx"] for b in boxes if b["id"].startswith("w2_") and b["z"] == 0 and b["id"] != "w2_corner_return") + DW_W
    win = next(b for b in boxes if b["id"] == "window")
    u_l = next(b for b in boxes if b["id"] == "w2_open0")
    u_r = next(b for b in boxes if b["id"] == "w2_u33")
    window_gap = min(win["x"] - (u_l["x"] + u_l["dx"]), u_r["x"] - (win["x"] + win["dx"]))

    seats = int(c.island_len // STOOL_W) if c.island_len > 0 else 0
    knee = c.island_top_d - c.base_d - 1.0 if c.island_len > 0 else 0.0
    east_of_island = c.kitchen_w - (RANGE_D + c.island_aisle + c.island_top_d) if c.island_len > 0 else c.kitchen_w - c.counter_d
    dw_stand = c.island_north_aisle - c.base_d - 1.5 if c.island_len > 0 else 99.0
    mw = next((b for b in boxes if b["id"] == "microwave"), None)
    mw_bottom = mw["z"] if mw else DRAWER_MW_BOTTOM
    finish_unmet = [n for n, ok in (
        ("high gloss", bool(line["gloss"])),
        ("lower colour offered", c.lower_color in line["lower"]),
        ("upper colour offered", c.upper_color in line["upper"]),
        ("two different colours", c.lower_color != c.upper_color)) if not ok]

    out = {
        "boxes": boxes,
        "room": shell,
        "opens": opens,
        "collision_pairs": hits,
        "collision_count": len(hits),
        "blocked_doors": blocked,
        "blocked_door_count": len(blocked),
        "walkway_min_in": min(ways.values()),
        "walkways": ways,
        **f, **q, **m,
        "wall1_fill_error_in": abs(w1 - c.wall1_len),
        "wall2_fill_error_in": abs(w2 - c.wall2_len),
        "run_fill_error_in": max(abs(w1 - c.wall1_len), abs(w2 - c.wall2_len)),
        "window_gap_in": window_gap,
        "work_aisle_in": ways["west"],
        "dishwasher_standing_in": dw_stand,
        "island_seats": seats,
        "island_knee_in": knee,
        "east_of_island_in": east_of_island,
        "microwave_bottom_in": mw_bottom,
        "microwave_over_reach_in": mw_bottom - (c.kid_small_h * SHOULDER - REACH_DROP),
        "kid_big_shoulder_in": c.kid_big_h * SHOULDER,
        "kid_small_shoulder_in": c.kid_small_h * SHOULDER,
        "finish_unmet": finish_unmet,
        "finish_unmet_count": len(finish_unmet),
        "handle_integrated": line["integrated"],
        "floor_wear_mil": fl["wear"] or 0,      # not read: nothing to count, so C14 fails
        "knife_strip_to_range_in": (lambda b: (b["y"] - (CORNER + 24 + RANGE_W)) if b else -1.0)(knife_strip(c)),
        "faucet_h_in": CATALOG["faucet"][c.faucet]["h_in"],
        "faucet_style": CATALOG["faucet"][c.faucet]["style"],
        "faucet_under_window_head_in": win["z"] + win["dz"] - (c.base_h + c.counter_t + CATALOG["faucet"][c.faucet]["h_in"]),
        "floor_cover": q["floor_order_sqft"] / c.floor_area_sqft,
        # where everything goes (stow): the plan, and what each claim about it reads
        "stow": {"bays": st["bays"], "placed": st["placed"], "unplaced": st["unplaced"], "where": st["where"]},
        "stow_things": len(inventory.THINGS),
        "stow_unplaced_count": len(st["unplaced"]), "stow_unplaced": st["unplaced_labels"],
        "stow_mixed_count": len(st["mixed"]), "stow_mixed": st["mixed"],
        "stow_split_count": len(st["split"]), "stow_split": st["split"],
        "stow_far_ft": st["far_ft"], "stow_far_what": st["far_what"],
        "stow_kid_over_in": st["kid_over_in"], "stow_adult_margin_in": st["adult_margin_in"],
        "stow_kid_max_in": st["kid_max_in"], "stow_adult_min_in": st["adult_min_in"],
        "bom": {
            "schema": "nopekit.bom/1", "currency": "USD", "build_quantity": 1,
            "budget_total": c.budget_usd,
            "charges": [
                {"id": "gc-markup", "amount": round(m["markup_usd"], 2), "description": "general contractor overhead and profit"},
                {"id": "contingency", "amount": round(m["contingency_usd"], 2), "description": f"contingency, {c.contingency:.0%} of the subtotal"},
                {"id": "sales-tax", "amount": round(m["tax_usd"], 2), "description": f"Edmonds sales tax, {c.sales_tax:.1%}, on labour and materials"},
                {"id": "permits", "amount": PERMITS_USD, "description": "electrical and plumbing permits"},
            ],
            "lines": lines,
        },
        "config": asdict(c),
    }
    return out


# The recorded design. Why these, and what lost, is in decisions/.
CONFIG = Config(
    fridge_at="hall", pantry="open", island_len=64, island_top_d=40, island_aisle=48,
    prep_sink=False, microwave_at="counter",
    cab_line="pius_slim_shaker", lower_color="pius_sage", upper_color="pius_white_oak",
    handles="cup_black", cab_install="self_assemble",
    counter="quartz_concrete_light", backsplash="white_talavera", sink="pius_farmhouse_30",
    faucet="kraus_bolden", hood="cosmo_63175s", knife_strip="backsplash", floor="fd_cypress_point_hb",
    floor_removal="pro", managed_by="self",
)

if __name__ == "__main__":
    import json
    d = build()
    d.pop("boxes"); d.pop("bom"); d.pop("room"); d.pop("opens")
    print(json.dumps(d, indent=2, sort_keys=True))
