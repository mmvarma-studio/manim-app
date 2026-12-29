"""Central searchable ObjectRegistry with metadata, synonyms, and optional SVG hook."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Literal

from engine.object_registry.builders import BUILDER_MAP

ASSETS_ROOT = Path(__file__).resolve().parents[2] / "assets"


@dataclass
class ObjectMetadata:
    id: str
    name: str
    category: str
    synonyms: list[str] = field(default_factory=list)
    concepts: list[str] = field(default_factory=list)
    default_scale: float = 1.0
    default_color: str = "#3B82F6"
    bbox: tuple[float, float] = (1.0, 1.0)
    anchors: dict[str, tuple[float, float]] = field(
        default_factory=lambda: {"center": (0.0, 0.0), "top": (0.0, 0.5), "bottom": (0.0, -0.5)}
    )
    available_actions: list[str] = field(
        default_factory=lambda: ["appear", "disappear", "move", "scale", "rotate", "highlight", "group"]
    )
    components: list[str] = field(default_factory=list)
    creation_method: Literal["procedural", "composed", "svg"] = "procedural"


class ObjectRegistry:
    """Central registry for all reusable visual objects."""

    def __init__(self) -> None:
        self._meta: dict[str, ObjectMetadata] = {}
        self._builders: dict[str, Callable[..., Any]] = {}
        self._synonym_index: dict[str, str] = {}
        self._seed_defaults()

    def register(self, meta: ObjectMetadata, builder: Callable[..., Any]) -> None:
        self._meta[meta.id] = meta
        self._builders[meta.id] = builder
        self._synonym_index[meta.id.lower()] = meta.id
        self._synonym_index[meta.name.lower()] = meta.id
        for syn in meta.synonyms:
            self._synonym_index[syn.lower()] = meta.id

    def get(self, obj_id: str) -> ObjectMetadata | None:
        return self._meta.get(obj_id)

    def all_objects(self) -> list[ObjectMetadata]:
        return list(self._meta.values())

    def find_exact(self, name: str) -> ObjectMetadata | None:
        return self._meta.get(name.strip().lower())

    def find_by_synonym(self, word: str) -> ObjectMetadata | None:
        obj_id = self._synonym_index.get(word.strip().lower())
        return self._meta.get(obj_id) if obj_id else None

    def find_by_category(self, category: str) -> list[ObjectMetadata]:
        low = category.strip().lower()
        return [m for m in self._meta.values() if m.category.lower() == low]

    def find_by_concept(self, concept: str) -> list[ObjectMetadata]:
        low = concept.strip().lower()
        return [m for m in self._meta.values() if low in [c.lower() for c in m.concepts]]

    def search(self, query: str) -> list[ObjectMetadata]:
        q = query.strip().lower()
        return [
            m
            for m in self._meta.values()
            if q in m.id.lower()
            or q in m.name.lower()
            or any(q in s.lower() for s in m.synonyms)
            or q in m.category.lower()
        ]

    def build(self, obj_id: str, **overrides: Any) -> Any:
        meta = self._meta.get(obj_id)
        if not meta:
            raise KeyError(f"Object {obj_id!r} is not registered.")
        use_svg = bool(overrides.pop("use_svg", True))
        with_overlays = bool(overrides.pop("with_overlays", True))
        scale_val = float(overrides.get("scale", meta.default_scale))

        def _call_procedural() -> Any:
            builder = self._builders[obj_id]
            kw = dict(overrides)
            try:
                return builder(**kw)
            except TypeError:
                s = kw.pop("scale", None)
                mob = builder(**kw)
                if s is not None:
                    mob.scale(s)
                return mob

        # Prefer bundled offline SVG assets (Fluent Emoji Flat / Noto Color) unless caller
        # opts out or object is an exact geometric/articulated procedural rig.
        from engine.object_registry.svg_loader import (
            PROCEDURAL_ARTICULATED_PREFERRED,
            load_svg_mobject,
        )

        if use_svg and meta.id not in PROCEDURAL_ARTICULATED_PREFERRED:
            mob = load_svg_mobject(
                meta.id,
                meta.category,
                target_bbox=meta.bbox,
                scale=scale_val,
                with_overlays=with_overlays,
                fallback_builder=_call_procedural,
            )
            if mob is not None:
                return mob
        return _call_procedural()

    def _seed_defaults(self) -> None:
        specs: list[ObjectMetadata] = [
            # Characters
            ObjectMetadata("boy", "Boy", "characters", ["boys", "schoolboy", "lad"], ["bar_graph", "comparison", "classroom", "addition"], bbox=(0.9, 1.5), available_actions=["appear", "move", "walk", "group", "count", "highlight", "point", "wave"]),
            ObjectMetadata("girl", "Girl", "characters", ["girls", "schoolgirl", "female student"], ["bar_graph", "comparison", "classroom", "addition"], bbox=(0.9, 1.5), available_actions=["appear", "move", "walk", "group", "count", "highlight", "point", "wave"]),
            ObjectMetadata("child", "Child", "characters", ["children", "kid", "kids"], ["division", "sharing", "addition", "subtraction"], bbox=(0.8, 1.3), available_actions=["appear", "move", "walk", "receive", "group", "count", "highlight"]),
            ObjectMetadata("teacher", "Teacher", "characters", ["instructor", "educator", "professor"], ["classroom", "explanation"], bbox=(1.1, 1.7), available_actions=["appear", "move", "point", "explain", "talk", "wave", "highlight"]),
            ObjectMetadata("student", "Student", "characters", ["students", "pupil", "learner"], ["classroom", "comparison", "addition"], bbox=(0.9, 1.4), available_actions=["appear", "move", "sit", "stand", "group", "count", "highlight"]),
            ObjectMetadata("human", "Human", "characters", ["person", "people", "man", "woman", "stickman"], ["walk", "motion", "coordinate_geometry"], bbox=(0.9, 2.0), available_actions=["appear", "move", "walk", "run", "jump", "point", "wave", "highlight"]),
            # Fruits & Food
            ObjectMetadata("apple", "Apple", "fruits", ["apples", "fruit", "fruits"], ["addition", "subtraction", "multiplication", "pie_chart", "pictograph", "bar_graph"], bbox=(0.85, 0.9), default_color="#EF4444", available_actions=["appear", "disappear", "move", "combine", "separate", "count", "group", "highlight"]),
            ObjectMetadata("banana", "Banana", "fruits", ["bananas"], ["addition", "subtraction", "pie_chart", "pictograph", "bar_graph"], bbox=(0.8, 0.9), default_color="#FACC15", available_actions=["appear", "disappear", "move", "combine", "separate", "count", "group", "highlight"]),
            ObjectMetadata("orange", "Orange", "fruits", ["oranges", "citrus"], ["addition", "subtraction", "pie_chart", "pictograph", "bar_graph"], bbox=(0.82, 0.85), default_color="#F97316", available_actions=["appear", "disappear", "move", "combine", "separate", "count", "group", "highlight"]),
            ObjectMetadata("mango", "Mango", "fruits", ["mangoes", "mangos"], ["addition", "pie_chart", "pictograph", "bar_graph"], bbox=(0.8, 0.9), default_color="#F59E0B", available_actions=["appear", "disappear", "move", "combine", "separate", "count", "group", "highlight"]),
            ObjectMetadata("pizza", "Pizza", "food", ["pizzas", "pie"], ["fractions", "division", "pie_chart"], bbox=(1.7, 1.7), default_color="#F59E0B", available_actions=["appear", "divide", "highlight", "scale", "rotate"]),
            ObjectMetadata("cake", "Cake", "food", ["cakes", "birthday cake"], ["fractions", "division"], bbox=(1.2, 1.1), default_color="#F472B6", available_actions=["appear", "divide", "highlight"]),
            ObjectMetadata("chocolate", "Chocolate", "food", ["chocolates", "candy", "candies", "sweet", "sweets"], ["division", "sharing", "multiplication", "addition"], bbox=(0.7, 0.45), default_color="#78350F", available_actions=["appear", "move", "distribute", "combine", "separate", "count", "group", "highlight"]),
            # Vehicles
            ObjectMetadata("car", "Car", "vehicles", ["cars", "automobile", "vehicle"], ["speed", "motion", "line_graph", "comparison"], bbox=(2.8, 1.4), default_color="#3B82F6", components=["chassis", "cabin", "rear_wheel", "front_wheel"], available_actions=["appear", "drive", "move", "accelerate", "brake", "rotate_wheels", "follow_path", "highlight"]),
            ObjectMetadata("bus", "Bus", "vehicles", ["buses", "coach"], ["speed", "motion", "comparison"], bbox=(3.6, 1.6), default_color="#EAB308", components=["body", "windows", "wheels"], available_actions=["appear", "drive", "move", "rotate_wheels", "highlight"]),
            ObjectMetadata("bicycle", "Bicycle", "vehicles", ["bike", "bikes", "cycle", "bicycles"], ["speed", "motion", "comparison"], bbox=(2.6, 1.2), default_color="#06B6D4", components=["wheel_left", "wheel_right", "frame", "seat", "handlebar"], available_actions=["appear", "drive", "move", "rotate_wheels", "highlight"]),
            # Everyday
            ObjectMetadata("ball", "Ball", "everyday", ["balls", "toy", "toys", "sphere"], ["subtraction", "addition", "gravity", "physics", "probability"], bbox=(0.85, 0.85), default_color="#38BDF8", available_actions=["appear", "disappear", "move", "bounce", "fall", "combine", "separate", "count", "highlight"]),
            ObjectMetadata("box", "Box", "everyday", ["boxes", "crate", "package"], ["addition", "multiplication", "physics"], bbox=(0.95, 0.95), default_color="#D97706", available_actions=["appear", "move", "stack", "group", "highlight"]),
            ObjectMetadata("basket", "Basket", "everyday", ["baskets", "bin", "container"], ["multiplication", "grouping", "shopping"], bbox=(1.7, 1.0), default_color="#B45309", available_actions=["appear", "contains", "group", "highlight"]),
            ObjectMetadata("book", "Book", "everyday", ["books", "textbook", "notebook"], ["classroom", "data", "addition", "bar_graph"], bbox=(0.7, 0.85), default_color="#8B5CF6", available_actions=["appear", "move", "stack", "count", "highlight"]),
            ObjectMetadata("desk", "Desk", "everyday", ["desks", "table", "tables", "chair", "chairs"], ["classroom", "workspace"], bbox=(1.4, 0.85), default_color="#B45309", available_actions=["appear", "highlight"]),
            ObjectMetadata("house", "House", "everyday", ["houses", "home", "building"], ["geometry", "neighborhood"], bbox=(1.7, 2.0), default_color="#60A5FA", available_actions=["appear", "highlight"]),
            ObjectMetadata("tree", "Tree", "science", ["trees", "plant", "plants"], ["photosynthesis", "nature", "garden", "water_cycle"], bbox=(1.3, 1.8), default_color="#22C55E", available_actions=["appear", "grow", "highlight"]),
            ObjectMetadata("keyboard", "Keyboard", "everyday", ["keyboards", "input"], ["computer_processing", "computer_science"], bbox=(1.8, 0.7), default_color="#334155", available_actions=["appear", "highlight", "send_data"]),
            ObjectMetadata("cpu", "CPU", "everyday", ["processor", "chip", "computer"], ["computer_processing", "computer_science"], bbox=(1.3, 1.3), default_color="#6366F1", available_actions=["appear", "highlight", "process"]),
            ObjectMetadata("monitor", "Monitor", "everyday", ["screen", "display", "output"], ["computer_processing", "computer_science"], bbox=(1.9, 1.6), default_color="#1E293B", available_actions=["appear", "highlight", "receive_data"]),
            ObjectMetadata("die", "Die", "mathematics", ["dice", "number cube"], ["probability", "statistics"], bbox=(1.0, 1.0), default_color="#F8FAFC", available_actions=["appear", "rotate", "highlight", "count"]),
            # Science & Math
            ObjectMetadata("sun", "Sun", "science", ["star", "sunlight"], ["water_cycle", "solar_system", "photosynthesis"], bbox=(1.8, 1.8), default_color="#FACC15", available_actions=["appear", "rotate", "highlight"]),
            ObjectMetadata("earth", "Earth", "science", ["globe", "world"], ["solar_system", "geography"], bbox=(0.9, 0.9), default_color="#0284C7", available_actions=["appear", "orbit", "rotate", "highlight"]),
            ObjectMetadata("moon", "Moon", "science", ["lunar"], ["solar_system", "astronomy"], bbox=(0.5, 0.5), default_color="#CBD5E1", available_actions=["appear", "orbit", "highlight"]),
            ObjectMetadata("planet", "Planet", "science", ["planets"], ["solar_system", "astronomy"], bbox=(0.8, 0.8), default_color="#3B82F6", available_actions=["appear", "orbit", "highlight"]),
            ObjectMetadata("cloud", "Cloud", "science", ["clouds"], ["water_cycle", "weather"], bbox=(1.8, 1.1), default_color="#E2E8F0", available_actions=["appear", "move", "rain", "highlight"]),
            ObjectMetadata("atom", "Atom", "science", ["atoms", "molecule", "molecules"], ["chemistry", "atoms"], bbox=(1.5, 1.1), default_color="#38BDF8", available_actions=["appear", "rotate", "highlight"]),
            ObjectMetadata("battery", "Battery", "science", ["electric cell", "battery cell", "power"], ["electricity", "circuits"], bbox=(1.1, 0.65), default_color="#22C55E", available_actions=["appear", "connect", "highlight"]),
            ObjectMetadata("bulb", "Light Bulb", "science", ["lightbulb", "lamp"], ["electricity", "circuits"], bbox=(0.8, 1.0), default_color="#FACC15", available_actions=["appear", "glow", "highlight"]),
            ObjectMetadata("circle", "Circle", "mathematics", ["circles", "disc"], ["geometry", "fractions", "transform"], bbox=(1.6, 1.6), default_color="#3B82F6", available_actions=["appear", "draw", "move", "scale", "transform", "divide", "highlight"]),
            ObjectMetadata("square", "Square", "mathematics", ["squares"], ["geometry", "area", "perimeter", "transform"], bbox=(1.5, 1.5), default_color="#22C55E", available_actions=["appear", "draw", "move", "scale", "rotate", "transform", "highlight"]),
            ObjectMetadata("rectangle", "Rectangle", "mathematics", ["rectangles", "garden"], ["geometry", "area", "perimeter"], bbox=(2.1, 1.3), default_color="#22C55E", available_actions=["appear", "draw", "highlight", "scale"]),
            ObjectMetadata("triangle", "Triangle", "mathematics", ["triangles"], ["geometry", "pythagorean_theorem"], bbox=(1.8, 1.6), default_color="#3B82F6", available_actions=["appear", "draw", "rotate", "highlight"]),
            # Everyday & Time (extended real-world catalog)
            ObjectMetadata("clock", "Clock", "everyday", ["clocks", "time", "watch", "hour", "minute"], ["time", "measurement", "schedule"], bbox=(1.5, 1.5), default_color="#2563EB", components=["hour_hand", "minute_hand"], available_actions=["appear", "tick", "rotate", "highlight"]),
            ObjectMetadata("coin", "Coin", "everyday", ["coins", "money", "rupee", "dollar", "currency", "price"], ["finance", "shopping", "probability", "addition"], bbox=(0.9, 0.9), default_color="#FACC15", available_actions=["appear", "count", "combine", "group", "highlight"]),
            ObjectMetadata("bottle", "Bottle", "everyday", ["bottles", "cup", "glass", "jar", "flask"], ["volume", "measurement", "water_cycle"], bbox=(0.8, 1.5), default_color="#38BDF8", components=["liquid"], available_actions=["appear", "fill", "highlight"]),
            ObjectMetadata("chair", "Chair", "everyday", ["chairs", "seat", "stool"], ["classroom", "workspace"], bbox=(0.9, 1.3), default_color="#D97706", available_actions=["appear", "highlight"]),
            ObjectMetadata("ruler", "Ruler", "mathematics", ["rulers", "scale", "measure", "length", "cm"], ["measurement", "geometry", "perimeter"], bbox=(2.4, 0.5), default_color="#FACC15", available_actions=["appear", "highlight"]),
            ObjectMetadata("balance_scale", "Balance Scale", "mathematics", ["balance", "weighing", "weight", "mass", "equality"], ["balance", "comparison", "measurement"], bbox=(2.6, 1.7), default_color="#475569", components=["beam", "left_pan", "right_pan"], available_actions=["appear", "tip", "compare", "highlight"]),
            ObjectMetadata("umbrella", "Umbrella", "everyday", ["umbrellas", "parasol"], ["weather", "water_cycle"], bbox=(1.6, 1.4), default_color="#EF4444", available_actions=["appear", "highlight"]),
            ObjectMetadata("school", "School", "everyday", ["schools", "college", "university"], ["classroom", "education"], bbox=(2.5, 2.2), default_color="#FEF3C7", available_actions=["appear", "highlight"]),
            ObjectMetadata("phone", "Phone", "everyday", ["phones", "smartphone", "mobile", "cellphone"], ["communication", "computer_processing"], bbox=(0.8, 1.3), default_color="#1E293B", available_actions=["appear", "send_data", "highlight"]),
            ObjectMetadata("laptop", "Laptop", "everyday", ["laptops", "notebook", "macbook", "pc"], ["communication", "computer_processing"], bbox=(2.2, 1.4), default_color="#334155", available_actions=["appear", "process", "send_data", "highlight"]),
            # Vehicles & Infrastructure
            ObjectMetadata("rocket", "Rocket", "vehicles", ["rockets", "spaceship", "shuttle", "missile"], ["solar_system", "travel", "motion", "gravity"], bbox=(1.4, 2.4), default_color="#F8FAFC", components=["flame"], available_actions=["appear", "launch", "move", "highlight"]),
            ObjectMetadata("airplane", "Airplane", "vehicles", ["airplanes", "plane", "planes", "jet", "flight", "aircraft"], ["travel", "speed", "motion"], bbox=(2.4, 1.4), default_color="#FFFFFF", available_actions=["appear", "move", "follow_path", "highlight"]),
            ObjectMetadata("train", "Train", "vehicles", ["trains", "locomotive", "railway", "metro"], ["travel", "speed", "motion"], bbox=(2.6, 1.5), default_color="#EF4444", components=["wheels"], available_actions=["appear", "drive", "move", "rotate_wheels", "highlight"]),
            ObjectMetadata("boat", "Boat", "vehicles", ["boats", "ship", "sailboat", "yacht"], ["travel", "water_cycle", "motion"], bbox=(2.1, 1.8), default_color="#B45309", available_actions=["appear", "move", "highlight"]),
            ObjectMetadata("traffic_light", "Traffic Light", "everyday", ["signal", "stoplight", "traffic"], ["safety", "road", "speed"], bbox=(0.8, 2.0), default_color="#1E293B", components=["red", "yellow", "green"], available_actions=["appear", "glow", "highlight"]),
            # Nature & Life
            ObjectMetadata("mountain", "Mountain", "science", ["mountains", "hill", "peak", "volcano"], ["water_cycle", "weather", "nature_life"], bbox=(2.5, 1.8), default_color="#64748B", available_actions=["appear", "highlight"]),
            ObjectMetadata("water_drop", "Water Drop", "science", ["drop", "droplet", "raindrop", "water"], ["water_cycle", "weather"], bbox=(0.8, 1.1), default_color="#0EA5E9", available_actions=["appear", "fall", "rain", "highlight"]),
            ObjectMetadata("flower", "Flower", "science", ["flowers", "rose", "blossom", "petal"], ["nature_life", "photosynthesis", "garden"], bbox=(1.1, 1.5), default_color="#EC4899", available_actions=["appear", "grow", "highlight"]),
            ObjectMetadata("leaf", "Leaf", "science", ["leaves", "foliage"], ["nature_life", "photosynthesis"], bbox=(1.0, 0.8), default_color="#22C55E", available_actions=["appear", "grow", "fall", "highlight"]),
            ObjectMetadata("bird", "Bird", "science", ["birds", "sparrow", "crow", "eagle"], ["nature_life", "travel"], bbox=(1.6, 1.0), default_color="#38BDF8", components=["wing"], available_actions=["appear", "move", "fly", "highlight"]),
            ObjectMetadata("fish", "Fish", "science", ["fishes", "shark", "goldfish"], ["nature_life", "water_cycle"], bbox=(1.8, 0.9), default_color="#F97316", available_actions=["appear", "move", "highlight"]),
            # Science & Engineering Lab
            ObjectMetadata("thermometer", "Thermometer", "science", ["thermometers", "temperature", "heat", "temp", "fever"], ["temperature", "weather", "chemistry_lab"], bbox=(0.7, 1.8), default_color="#EF4444", components=["mercury", "bulb"], available_actions=["appear", "fill", "highlight"]),
            ObjectMetadata("magnet", "Magnet", "science", ["magnets", "magnetic", "pole", "compass"], ["magnetism", "physics"], bbox=(1.3, 1.3), default_color="#EF4444", available_actions=["appear", "glow", "highlight"]),
            ObjectMetadata("prism", "Prism", "science", ["prisms", "rainbow", "optics", "light", "spectrum"], ["optics", "physics"], bbox=(2.6, 1.4), default_color="#38BDF8", components=["beams"], available_actions=["appear", "glow", "highlight"]),
            ObjectMetadata("gear", "Gear", "science", ["gears", "cog", "wheel", "machine", "engine"], ["mechanics", "engineering"], bbox=(1.3, 1.3), default_color="#64748B", available_actions=["appear", "rotate", "highlight"]),
            ObjectMetadata("pendulum", "Pendulum", "science", ["pendulums", "swing", "oscillation"], ["mechanics", "gravity", "time"], bbox=(1.1, 1.7), default_color="#2563EB", components=["arm"], available_actions=["appear", "swing", "highlight"]),
            ObjectMetadata("beaker", "Beaker", "science", ["beakers", "test tube", "potion", "chemical"], ["chemistry_lab", "science", "temperature"], bbox=(1.1, 1.3), default_color="#22C55E", available_actions=["appear", "fill", "glow", "highlight"]),
        ]
        for meta in specs:
            self.register(meta, BUILDER_MAP[meta.id])


default_registry = ObjectRegistry()
