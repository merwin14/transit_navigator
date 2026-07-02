"""Tool definitions + executors exposed to the LLM assistant."""
import json
from datetime import datetime
from app.core.data_store import resolve_stop
from app.core.router_engine import find_routes
from app.core.scorer import classify
from app.core.waypoints import find_waypoints

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "plan_trip",
            "description": "Plan a multi-modal journey between two Kochi stops. Returns fastest, comfortable and cheapest options with fares, times and crowd levels.",
            "parameters": {
                "type": "object",
                "properties": {
                    "origin": {"type": "string", "description": "Origin stop name, e.g. 'Aluva'"},
                    "destination": {"type": "string", "description": "Destination stop name, e.g. 'Fort Kochi'"},
                    "hour": {"type": "integer", "description": "Departure hour 0-23 (optional)"},
                },
                "required": ["origin", "destination"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "find_waypoints",
            "description": "Find food/stationery/pharmacy near a transfer stop that fit within the minutes available before the next leg.",
            "parameters": {
                "type": "object",
                "properties": {
                    "stop": {"type": "string"},
                    "buffer_min": {"type": "number", "description": "Minutes before next leg"},
                    "category": {"type": "string", "enum": ["food", "stationery", "pharmacy"]},
                },
                "required": ["stop", "buffer_min"],
            },
        },
    },
]

def execute_tool(name: str, args: dict) -> str:
    now = datetime.now()
    if name == "plan_trip":
        o = resolve_stop(args["origin"])
        d = resolve_stop(args["destination"])
        if not o or not d:
            return json.dumps({"error": "Could not resolve origin/destination stop."})
        hour = int(args.get("hour", now.hour))
        routes = find_routes(o["stop_id"], d["stop_id"], hour, now.weekday())
        return json.dumps(classify(routes))
    if name == "find_waypoints":
        return json.dumps(find_waypoints(args["stop"], float(args["buffer_min"]),
                                         args.get("category")))
    return json.dumps({"error": f"Unknown tool {name}"})
