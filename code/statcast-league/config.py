"""Every threshold the league-wide audit uses, in one place, with the reason for each.

Change a number here and every check, report and test picks it up. The defaults reproduce the
single-pitcher Christian Scott audit (code/statcast-audit) where the two overlap.
"""

# ---- Scope ----
REGULAR_SEASON_ONLY = True          # keep game_type 'R' when the column is present
PITCH_KEY = ['game_pk', 'at_bat_number', 'pitch_number']   # one row per pitch

# ---- Value ranges for tracked pitches (league-wide) ----
# Wider than the Scott audit's speed floor of 60 mph, because position players pitch at 35 to 60 mph
# and that is real. Spin below 500 rpm is checked separately so knuckleballs can be exempted.
RANGES = {
    'release_speed': (30, 106),       # mph
    'release_spin_rate': (500, 3800),  # rpm
    'release_extension': (3.5, 8.5),  # ft
    'hb': (-30, 30),                  # arm-side horizontal break, in
    'ivb': (-30, 30),                 # induced vertical break, in
    'plate_x': (-5, 5),               # ft from the center of the plate
    'plate_z': (-3, 8),               # ft above the ground
    'arm_angle': (-90, 90),           # degrees
}
SPIN_FLOOR = 500                    # rpm. Below this is a capture error for anything but a knuckleball
SPIN_FLOOR_EXEMPT = ['KN']          # knuckleballs really do spin this little

# ---- Spin outages ----
SPIN_OUTAGE_SHARE = 1.0             # a pitcher-outing or game counts as an outage when this share of tracked pitches has no spin
SPIN_OUTAGE_MIN_PITCHES = 10        # ignore outings shorter than this

# ---- Field agreement ----
FIELD_GAP_FT = 0.01                 # api_break_x_arm vs pfx_x, after the sign flip for the pitcher's hand

# ---- Pitch tags vs movement (nearest-centroid check) ----
TAG_FEATURES = ['release_speed', 'hb', 'ivb']
TAG_EXCLUDE = ['PO', 'IN', 'UN', 'AB']   # pitchouts, intentional balls, unknown, automatic balls
TAG_MIN_CANDIDATE = 20              # a pitch type needs this many pitches in a season to be a "looks like" answer
TAG_RATIO = 0.6                     # flag when another type's center is at least 40% closer than the pitch's own
TAG_MIN_PITCHER_SEASON = 100        # skip pitcher-seasons too small for stable centers
RARE_TAG_MAX = 4                    # a pitch type thrown 4 or fewer times in a season is a one-off tag

# ---- Outing-level shifts on the primary fastball ----
FASTBALLS = ['FF', 'SI']            # the primary fastball is whichever of these the pitcher threw most
SHIFT_MOVE_IN = 2.0                 # inches of horizontal or vertical break vs the season average
SHIFT_VELO_MPH = 1.5                # mph vs the season average
SHIFT_MIN_PITCHES = 5               # fastballs needed in an outing to judge it
OTHER_TYPES_IN = 1.0                # inches an other pitch type must move, the same way as the fastball
OTHER_TYPES_MIN_PITCHES = 3         # pitches of a type needed in the outing to count it
OTHER_TYPES_SHARE = 0.75            # share of his other pitch types that must move with the fastball to blame the tracking.
                                    # A calibration error moves every pitch. If only his arm-side pitches moved, it was the pitcher.
PARK_SHIFT_MIN_PITCHERS = 3         # pitchers with enough fastballs in the same game to test a park-wide shift
PARK_SHIFT_SHARE = 0.6              # share of them moving the same direction by PARK_SHIFT_IN
PARK_SHIFT_IN = 1.0
ALTITUDE_PARKS = {'COL': 'Coors Field'}   # thin air changes movement for everyone, so a shift there is real

# ---- Innings from the game state ----
OUTS_ON_EVENT = {'strikeout': 1, 'field_out': 1, 'force_out': 1, 'grounded_into_double_play': 2, 'double_play': 2,
                 'fielders_choice_out': 1, 'sac_fly': 1, 'sac_bunt': 1, 'strikeout_double_play': 2, 'triple_play': 3,
                 'sac_fly_double_play': 2, 'sac_bunt_double_play': 2, 'fielders_choice': 0,
                 'caught_stealing_2b': 1, 'caught_stealing_3b': 1, 'caught_stealing_home': 1,
                 'pickoff_1b': 1, 'pickoff_2b': 1, 'pickoff_3b': 1,
                 'pickoff_caught_stealing_2b': 1, 'pickoff_caught_stealing_3b': 1, 'pickoff_caught_stealing_home': 1}
STRIKEOUTS = ['strikeout', 'strikeout_double_play']
WALKS = ['walk', 'intent_walk']
