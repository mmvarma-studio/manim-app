"""Deterministic Chemistry registries: Elements, Atoms, Molecules, Bonds, Reactions, Lab Objects.

Every reaction stores exact stoichiometric coefficients and atom counts so the
ScientificCorrectnessValidator guarantees conservation of mass/atoms before rendering.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ElementSpec:
    symbol: str
    name: str
    atomic_number: int
    mass_number: int
    shells: tuple[int, ...]
    color: str
    stroke: str = "#0F172A"
    category: str = "nonmetal"

    @property
    def protons(self) -> int:
        return self.atomic_number

    @property
    def neutrons(self) -> int:
        return self.mass_number - self.atomic_number

    @property
    def electrons(self) -> int:
        return self.atomic_number

    @property
    def valence_electrons(self) -> int:
        return self.shells[-1] if self.shells else 0


@dataclass(frozen=True)
class AtomNode:
    symbol: str
    x: float
    y: float
    radius: float = 0.34
    charge: str = ""


@dataclass(frozen=True)
class BondEdge:
    a: int
    b: int
    bond_type: str = "single"  # single, double, triple, ionic


@dataclass(frozen=True)
class MoleculeSpec:
    id: str
    formula: str
    name: str
    geometry: str
    bond_angle: str | None
    atoms: tuple[AtomNode, ...]
    bonds: tuple[BondEdge, ...]
    composition: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class ReactionSpec:
    id: str
    name: str
    equation: str
    reactants: tuple[tuple[int, str], ...]  # (coefficient, molecule_id)
    products: tuple[tuple[int, str], ...]


@dataclass(frozen=True)
class ChemicalBondSpec:
    id: str
    kind: str  # ionic | covalent
    example: str
    description: str
    elements: tuple[str, ...]


@dataclass(frozen=True)
class LabObjectSpec:
    id: str
    name: str
    purpose: str
    default_color: str


# ElementRegistry (Elements 1-20 + common transition metals; CPK-inspired colors w/ high light-canvas contrast)
ELEMENT_REGISTRY: dict[str, ElementSpec] = {
    "H": ElementSpec("H", "Hydrogen", 1, 1, (1,), "#FFFFFF", "#334155", "nonmetal"),
    "He": ElementSpec("He", "Helium", 2, 4, (2,), "#D9FFFF", "#0E7490", "noble_gas"),
    "Li": ElementSpec("Li", "Lithium", 3, 7, (2, 1), "#CC80FF", "#581C87", "alkali_metal"),
    "Be": ElementSpec("Be", "Beryllium", 4, 9, (2, 2), "#C2FF00", "#3F6212", "alkaline_earth"),
    "B": ElementSpec("B", "Boron", 5, 11, (2, 3), "#FFB5B5", "#9F1239", "metalloid"),
    "C": ElementSpec("C", "Carbon", 6, 12, (2, 4), "#334155", "#0F172A", "nonmetal"),
    "N": ElementSpec("N", "Nitrogen", 7, 14, (2, 5), "#2563EB", "#1E3A8A", "nonmetal"),
    "O": ElementSpec("O", "Oxygen", 8, 16, (2, 6), "#EF4444", "#991B1B", "nonmetal"),
    "F": ElementSpec("F", "Fluorine", 9, 19, (2, 7), "#84CC16", "#365314", "halogen"),
    "Ne": ElementSpec("Ne", "Neon", 10, 20, (2, 8), "#38BDF8", "#0369A1", "noble_gas"),
    "Na": ElementSpec("Na", "Sodium", 11, 23, (2, 8, 1), "#7C3AED", "#4C1D95", "alkali_metal"),
    "Mg": ElementSpec("Mg", "Magnesium", 12, 24, (2, 8, 2), "#22C55E", "#14532D", "alkaline_earth"),
    "Al": ElementSpec("Al", "Aluminium", 13, 27, (2, 8, 3), "#94A3B8", "#334155", "post_transition"),
    "Si": ElementSpec("Si", "Silicon", 14, 28, (2, 8, 4), "#F59E0B", "#92400E", "metalloid"),
    "P": ElementSpec("P", "Phosphorus", 15, 31, (2, 8, 5), "#F97316", "#9A3412", "nonmetal"),
    "S": ElementSpec("S", "Sulfur", 16, 32, (2, 8, 6), "#EAB308", "#854D0E", "nonmetal"),
    "Cl": ElementSpec("Cl", "Chlorine", 17, 35, (2, 8, 7), "#16A34A", "#14532D", "halogen"),
    "Ar": ElementSpec("Ar", "Argon", 18, 40, (2, 8, 8), "#06B6D4", "#155E75", "noble_gas"),
    "K": ElementSpec("K", "Potassium", 19, 39, (2, 8, 8, 1), "#8B5CF6", "#4C1D95", "alkali_metal"),
    "Ca": ElementSpec("Ca", "Calcium", 20, 40, (2, 8, 8, 2), "#10B981", "#065F46", "alkaline_earth"),
    "Fe": ElementSpec("Fe", "Iron", 26, 56, (2, 8, 14, 2), "#EA580C", "#7C2D12", "transition_metal"),
    "Cu": ElementSpec("Cu", "Copper", 29, 64, (2, 8, 18, 1), "#C2410C", "#7C2D12", "transition_metal"),
}

# AtomRegistry lookup helper
ATOM_REGISTRY: dict[str, dict[str, object]] = {
    sym: {
        "symbol": el.symbol,
        "name": el.name,
        "protons": el.protons,
        "neutrons": el.neutrons,
        "electrons": el.electrons,
        "shells": el.shells,
        "mass_number": el.mass_number,
        "color": el.color,
        "stroke": el.stroke,
    }
    for sym, el in ELEMENT_REGISTRY.items()
}

# MoleculeRegistry with accurate connectivity and 2D projected geometry
MOLECULE_REGISTRY: dict[str, MoleculeSpec] = {
    "H2": MoleculeSpec(
        id="H2",
        formula="H₂",
        name="Hydrogen gas",
        geometry="linear",
        bond_angle="180°",
        atoms=(AtomNode("H", -0.34, 0.0, 0.25), AtomNode("H", 0.34, 0.0, 0.25)),
        bonds=(BondEdge(0, 1, "single"),),
        composition={"H": 2},
    ),
    "O2": MoleculeSpec(
        id="O2",
        formula="O₂",
        name="Oxygen gas",
        geometry="linear",
        bond_angle="180°",
        atoms=(AtomNode("O", -0.45, 0.0, 0.34), AtomNode("O", 0.45, 0.0, 0.34)),
        bonds=(BondEdge(0, 1, "double"),),
        composition={"O": 2},
    ),
    "Cl2": MoleculeSpec(
        id="Cl2",
        formula="Cl₂",
        name="Chlorine gas",
        geometry="linear",
        bond_angle="180°",
        atoms=(AtomNode("Cl", -0.48, 0.0, 0.36), AtomNode("Cl", 0.48, 0.0, 0.36)),
        bonds=(BondEdge(0, 1, "single"),),
        composition={"Cl": 2},
    ),
    "Na": MoleculeSpec(
        id="Na",
        formula="Na",
        name="Sodium atom",
        geometry="monatomic",
        bond_angle=None,
        atoms=(AtomNode("Na", 0.0, 0.0, 0.38),),
        bonds=(),
        composition={"Na": 1},
    ),
    "NaCl": MoleculeSpec(
        id="NaCl",
        formula="NaCl",
        name="Sodium chloride",
        geometry="ionic pair",
        bond_angle=None,
        atoms=(AtomNode("Na", -0.52, 0.0, 0.35, charge="+"), AtomNode("Cl", 0.52, 0.0, 0.39, charge="−")),
        bonds=(BondEdge(0, 1, "ionic"),),
        composition={"Na": 1, "Cl": 1},
    ),
    "H2O": MoleculeSpec(
        id="H2O",
        formula="H₂O",
        name="Water",
        geometry="bent",
        bond_angle="104.5°",
        atoms=(
            AtomNode("O", 0.0, 0.22, 0.36),
            AtomNode("H", -0.62, -0.28, 0.24),
            AtomNode("H", 0.62, -0.28, 0.24),
        ),
        bonds=(BondEdge(0, 1, "single"), BondEdge(0, 2, "single")),
        composition={"H": 2, "O": 1},
    ),
    "CO2": MoleculeSpec(
        id="CO2",
        formula="CO₂",
        name="Carbon dioxide",
        geometry="linear",
        bond_angle="180°",
        atoms=(
            AtomNode("C", 0.0, 0.0, 0.32),
            AtomNode("O", -0.82, 0.0, 0.34),
            AtomNode("O", 0.82, 0.0, 0.34),
        ),
        bonds=(BondEdge(0, 1, "double"), BondEdge(0, 2, "double")),
        composition={"C": 1, "O": 2},
    ),
    "CH4": MoleculeSpec(
        id="CH4",
        formula="CH₄",
        name="Methane",
        geometry="tetrahedral (2D projection)",
        bond_angle="109.5°",
        atoms=(
            AtomNode("C", 0.0, 0.0, 0.32),
            AtomNode("H", 0.0, 0.72, 0.22),
            AtomNode("H", 0.72, 0.0, 0.22),
            AtomNode("H", 0.0, -0.72, 0.22),
            AtomNode("H", -0.72, 0.0, 0.22),
        ),
        bonds=(BondEdge(0, 1, "single"), BondEdge(0, 2, "single"), BondEdge(0, 3, "single"), BondEdge(0, 4, "single")),
        composition={"C": 1, "H": 4},
    ),
    "NH3": MoleculeSpec(
        id="NH3",
        formula="NH₃",
        name="Ammonia",
        geometry="trigonal pyramidal (2D projection)",
        bond_angle="107°",
        atoms=(
            AtomNode("N", 0.0, 0.25, 0.34),
            AtomNode("H", -0.68, -0.32, 0.22),
            AtomNode("H", 0.0, -0.48, 0.22),
            AtomNode("H", 0.68, -0.32, 0.22),
        ),
        bonds=(BondEdge(0, 1, "single"), BondEdge(0, 2, "single"), BondEdge(0, 3, "single")),
        composition={"N": 1, "H": 3},
    ),
    "C6H12O6": MoleculeSpec(
        id="C6H12O6",
        formula="C₆H₁₂O₆",
        name="Glucose",
        geometry="ring (simplified)",
        bond_angle=None,
        atoms=(AtomNode("C", 0.0, 0.0, 0.38),),
        bonds=(),
        composition={"C": 6, "H": 12, "O": 6},
    ),
    "HCl": MoleculeSpec(
        id="HCl",
        formula="HCl",
        name="Hydrochloric acid",
        geometry="linear",
        bond_angle="180°",
        atoms=(AtomNode("H", -0.36, 0.0, 0.24), AtomNode("Cl", 0.36, 0.0, 0.36)),
        bonds=(BondEdge(0, 1, "single"),),
        composition={"H": 1, "Cl": 1},
    ),
    "NaOH": MoleculeSpec(
        id="NaOH",
        formula="NaOH",
        name="Sodium hydroxide",
        geometry="ionic pair (simplified)",
        bond_angle=None,
        atoms=(
            AtomNode("Na", -0.62, 0.0, 0.34, charge="+"),
            AtomNode("O", 0.22, 0.0, 0.33, charge="−"),
            AtomNode("H", 0.78, 0.0, 0.22),
        ),
        bonds=(BondEdge(0, 1, "ionic"), BondEdge(1, 2, "single")),
        composition={"Na": 1, "O": 1, "H": 1},
    ),
    "H2O2": MoleculeSpec(
        id="H2O2",
        formula="H₂O₂",
        name="Hydrogen peroxide",
        geometry="skewed chain (2D projection)",
        bond_angle=None,
        atoms=(
            AtomNode("H", -0.78, -0.25, 0.22),
            AtomNode("O", -0.32, 0.16, 0.32),
            AtomNode("O", 0.32, -0.16, 0.32),
            AtomNode("H", 0.78, 0.25, 0.22),
        ),
        bonds=(BondEdge(0, 1, "single"), BondEdge(1, 2, "single"), BondEdge(2, 3, "single")),
        composition={"H": 2, "O": 2},
    ),
}

# ChemicalBondRegistry
CHEMICAL_BOND_REGISTRY: dict[str, ChemicalBondSpec] = {
    "ionic_nacl": ChemicalBondSpec(
        id="ionic_nacl",
        kind="ionic",
        example="NaCl",
        description="Sodium transfers 1 valence electron to Chlorine, forming Na⁺ and Cl⁻ ions attracted electrostatically.",
        elements=("Na", "Cl"),
    ),
    "covalent_h2": ChemicalBondSpec(
        id="covalent_h2",
        kind="covalent",
        example="H₂",
        description="Two Hydrogen atoms share 1 pair of electrons to complete their outer shells.",
        elements=("H", "H"),
    ),
    "covalent_h2o": ChemicalBondSpec(
        id="covalent_h2o",
        kind="covalent",
        example="H₂O",
        description="Oxygen shares electrons with two Hydrogen atoms forming two polar covalent bonds.",
        elements=("H", "O"),
    ),
}

# ReactionRegistry
REACTION_REGISTRY: dict[str, ReactionSpec] = {
    "water_formation": ReactionSpec(
        id="water_formation",
        name="Formation of Water",
        equation="2H₂ + O₂ → 2H₂O",
        reactants=((2, "H2"), (1, "O2")),
        products=((2, "H2O"),),
    ),
    "methane_combustion": ReactionSpec(
        id="methane_combustion",
        name="Combustion of Methane",
        equation="CH₄ + 2O₂ → CO₂ + 2H₂O",
        reactants=((1, "CH4"), (2, "O2")),
        products=((1, "CO2"), (2, "H2O")),
    ),
    "nacl_synthesis": ReactionSpec(
        id="nacl_synthesis",
        name="Formation of Sodium Chloride",
        equation="2Na + Cl₂ → 2NaCl",
        reactants=((2, "Na"), (1, "Cl2")),
        products=((2, "NaCl"),),
    ),
    "photosynthesis": ReactionSpec(
        id="photosynthesis",
        name="Photosynthesis (Simplified Overall)",
        equation="6CO₂ + 6H₂O → C₆H₁₂O₆ + 6O₂",
        reactants=((6, "CO2"), (6, "H2O")),
        products=((1, "C6H12O6"), (6, "O2")),
    ),
    "acid_base_neutralization": ReactionSpec(
        id="acid_base_neutralization",
        name="Acid-Base Neutralization",
        equation="HCl + NaOH → NaCl + H₂O",
        reactants=((1, "HCl"), (1, "NaOH")),
        products=((1, "NaCl"), (1, "H2O")),
    ),
    "hydrogen_peroxide_decomp": ReactionSpec(
        id="hydrogen_peroxide_decomp",
        name="Decomposition of Hydrogen Peroxide",
        equation="2H₂O₂ → 2H₂O + O₂",
        reactants=((2, "H2O2"),),
        products=((2, "H2O"), (1, "O2")),
    ),
}


@dataclass(frozen=True)
class PhSubstanceSpec:
    name: str
    ph: int
    kind: str  # acid | neutral | base
    color: str


PH_SUBSTANCE_REGISTRY: tuple[PhSubstanceSpec, ...] = (
    PhSubstanceSpec("Battery Acid", 1, "acid", "#DC2626"),
    PhSubstanceSpec("Lemon Juice", 2, "acid", "#EA580C"),
    PhSubstanceSpec("Vinegar", 3, "acid", "#F59E0B"),
    PhSubstanceSpec("Pure Water", 7, "neutral", "#16A34A"),
    PhSubstanceSpec("Baking Soda", 9, "base", "#0EA5E9"),
    PhSubstanceSpec("Soap", 10, "base", "#2563EB"),
    PhSubstanceSpec("Bleach", 13, "base", "#6D28D9"),
    PhSubstanceSpec("NaOH", 14, "base", "#581C87"),
)

PH_SCALE_COLORS: tuple[str, ...] = (
    "#B91C1C", "#DC2626", "#EA580C", "#F59E0B", "#EAB308",
    "#A3E635", "#4ADE80", "#16A34A", "#14B8A6", "#0EA5E9",
    "#2563EB", "#4F46E5", "#6D28D9", "#7E22CE", "#581C87",
)

PERIODIC_TREND_ROWS: tuple[tuple[str, ...], ...] = (
    ("Li", "Be", "B", "C", "N", "O", "F", "Ne"),
    ("Na", "Mg", "Al", "Si", "P", "S", "Cl", "Ar"),
)

ELEMENT_RADIUS_PM: dict[str, int] = {
    "Li": 152, "Be": 112, "B": 85, "C": 77, "N": 70, "O": 66, "F": 64, "Ne": 38,
    "Na": 186, "Mg": 160, "Al": 143, "Si": 117, "P": 110, "S": 104, "Cl": 99, "Ar": 71,
}

ELEMENT_ELECTRONEGATIVITY: dict[str, float] = {
    "Li": 1.0, "Be": 1.6, "B": 2.0, "C": 2.6, "N": 3.0, "O": 3.4, "F": 4.0, "Ne": 0.0,
    "Na": 0.9, "Mg": 1.3, "Al": 1.6, "Si": 1.9, "P": 2.2, "S": 2.6, "Cl": 3.2, "Ar": 0.0,
}

# LaboratoryObjectRegistry
LABORATORY_OBJECT_REGISTRY: dict[str, LabObjectSpec] = {
    "beaker": LabObjectSpec("beaker", "Beaker", "Holding and mixing liquids", "#38BDF8"),
    "flask": LabObjectSpec("flask", "Erlenmeyer Flask", "Swirling solutions and reactions", "#A78BFA"),
    "test_tube": LabObjectSpec("test_tube", "Test Tube", "Small-scale qualitative tests", "#34D399"),
    "burner": LabObjectSpec("burner", "Bunsen Burner", "Controlled heating", "#F97316"),
    "dropper": LabObjectSpec("dropper", "Dropper / Pipette", "Adding drops of indicator or reagent", "#94A3B8"),
}


def count_atoms(terms: tuple[tuple[int, str], ...]) -> dict[str, int]:
    totals: dict[str, int] = {}
    for coeff, mol_id in terms:
        spec = MOLECULE_REGISTRY.get(mol_id)
        if not spec:
            raise KeyError(f"Unknown molecule '{mol_id}' in reaction registry.")
        for sym, qty in spec.composition.items():
            totals[sym] = totals.get(sym, 0) + coeff * qty
    return totals


def verify_atom_conservation(reaction: ReactionSpec) -> tuple[bool, dict[str, int], dict[str, int]]:
    lhs = count_atoms(reaction.reactants)
    rhs = count_atoms(reaction.products)
    return lhs == rhs, lhs, rhs


def find_element_in_prompt(lower_prompt: str, default: str = "C") -> ElementSpec:
    import re

    for sym, el in ELEMENT_REGISTRY.items():
        if re.search(rf"\b{re.escape(el.name.lower())}\b", lower_prompt):
            return el
    return ELEMENT_REGISTRY[default]
