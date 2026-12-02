#!/bin/sh
# Build the site, redraw the Pius plan and elevations for the marketing page
# (tools/drawings.py), then finish the grounding map (see tools/ground_map.py).
# The drawings come before the map because the map fails the script when
# something on it is joined to nothing, and the drawings do not depend on it.
# Use this instead of a bare `nopekit site build`: the build rewrites the map.
set -e
cd "$(dirname "$0")/.."
: "${PYTHONPATH:?set PYTHONPATH to <nopekit>/src}"
python3 -m nopekit site build
python3 tools/drawings.py
python3 tools/ground_map.py
