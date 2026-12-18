"""Courtship cue profiles (scaffold C2b) and the drive rate of each pheromone population (C2).

A profile is the set of sensory populations a partner's cues reach (ledger ``profiles.*``): virgin female =
F cells; mated female = F cells + M cells + Gr32a + Or67d (DEC-038); male = M cells + Gr32a + Or67d; Or67d female =
F cells + Or67d (C2c, DEC-022: a virgin female carrying the male smell, which isolates the smell route). Two control
profiles carry no partner: ``no_cue`` drives nothing (the model's zero basal firing, Shiu et al. 2024), and
``p1_activation`` drives P1 directly through the declared route, as the positive control of scaffold C10: every pC1
cell (the record), or, as ``p1a_activation`` (C10c, DEC-043), only the P1a types Hoopfer et al. 2015 drove.

Two families (DEC-028):
- ``combo:<populations>``: every non-empty combination of the four cue groups (``profiles.cue_groups``; DEC-013), named
  in the ledger's order, each cue at its own sweep rate. H1 fits on the 1- and 2-cue ones and scores the 3- and 4-cue
  ones; the four natural profiles are among them.
- ``rubin:<type set>``: the Rubin et al. 2026 Fig. S5D downstream test, each split line's MaleCNS pC1 types (the
  ``rubin_*`` populations) driven through the declared route at C10's rates (``courtship.p1_activation_sweep_hz``).
"""
import itertools
from dataclasses import dataclass

from flytrap.connectome import populations as population_spec
from flytrap.core import params
from flytrap.core.registry import Registry

PROFILES = Registry("profile")

# Population -> ledger entry of its drive rate (scaffold C2; DEC-041). F cells and M cells have a measured rate with a
# sweep (Toda et al. 2012, ppk23 cells; M cells borrow it); Gr32a neurons (Lacaille et al. 2007 Fig. 3E dose range)
# and Or67d ORNs have only a sweep range, so a sweep point must be chosen.
RATE_ENTRY = {
    "f_cells_fore": "courtship.f_cell_rate_hz",
    "m_cells_fore": "courtship.m_cell_rate_hz",
    "gr32a_grn": "courtship.gr32a_rate_sweep_hz",
    "or67d_orn": "courtship.cva_rate_sweep_hz",
    "p1": "courtship.p1_activation_sweep_hz",          # scaffold C10: a declared drive, not a cue
    "p1a": "courtship.p1_activation_sweep_hz",         # C10c (DEC-043): the P1a types only, at the same rates
}
MEASURED = {"f_cells_fore", "m_cells_fore"}
RUBIN_PREFIX = "rubin_"                                # Rubin et al. 2026 line populations: C10's declared P1 rates


@dataclass(frozen=True)
class Profile:
    name: str
    populations: tuple[str, ...]
    citation: str
    declared: bool = False      # True: drive non-sensory neurons through Brain.drive_declared, citing ``citation``


def rate_for(population: str, sweep_index: int | None = None) -> float:
    """The drive rate (Hz). sweep_index 0 or 1 picks the low or high end of the population's sweep; None uses the
    measured value, which only F cells have."""
    if population.startswith(RUBIN_PREFIX):
        name = RATE_ENTRY["p1"]
    elif population in RATE_ENTRY:
        name = RATE_ENTRY[population]
    else:
        raise KeyError(f"no cue rate for {population!r}; known: {sorted(RATE_ENTRY)} and {RUBIN_PREFIX}*")
    if sweep_index is not None and not (type(sweep_index) is int and sweep_index in (0, 1)):
        raise ValueError(f"sweep_index is None, 0 or 1; got {sweep_index!r}")
    if population in MEASURED:
        return params.get(name) if sweep_index is None else params.sweep(name)[sweep_index]
    if sweep_index is None:
        raise ValueError(f"{population} has no measured rate; choose a sweep point (0 or 1) of {name}")
    return params.get(name)[sweep_index]


def pre_tap_rate_for(population: str) -> float | None:
    """The cue's drive above rest before contact (courtship.pre_tap_rate_hz; DEC-035: cVA reaches the male from 3 mm,
    Clowney et al. 2015 Fig. 6E), or None: the cue's neurons stay at rest during the pre-tap."""
    return params.get("courtship.pre_tap_rate_hz").get(population)


def _register_profiles() -> None:
    for name in ("virgin_female", "mated_female", "male", "or67d_female"):
        key = f"profiles.{name}"
        PROFILES.register(name, Profile(name, tuple(params.get(key)), f"C2; {params.entry(key)['source']}"))
    PROFILES.register("no_cue", Profile("no_cue", (), "control: no drive (DEC-012; Shiu et al. 2024, zero basal firing)"))
    PROFILES.register("p1_activation", Profile("p1_activation", ("p1",), "C10; von Philipsborn et al. 2011; "
                                               "Hoopfer et al. 2015 (P1 activation positive control)", declared=True))
    PROFILES.register("p1a_activation", Profile("p1a_activation", ("p1a",), "C10c (DEC-043); Hoopfer et al. 2015 "
                                                "(P1a split); Rubin et al. 2026 (P1a = pC1_4a, 4b, 12b)", declared=True))


def combination_name(populations) -> str:
    """The profile name of a set of cue groups, in the ledger's order."""
    chosen = set(populations)
    return "combo:" + "+".join(g for g in params.get("profiles.cue_groups") if g in chosen)


def rubin_name(population: str) -> str:
    return "rubin:" + population.removeprefix(RUBIN_PREFIX)


def _register_combinations() -> None:
    groups = params.get("profiles.cue_groups")
    for r in range(1, len(groups) + 1):
        for combo in itertools.combinations(groups, r):
            PROFILES.register(combination_name(combo), Profile(combination_name(combo), combo,
                                                               "C2; DEC-013, DEC-028 (cue combinations for H1)"))


def _register_rubin_lines() -> None:
    for name in population_spec.spec():
        if name.startswith(RUBIN_PREFIX):
            PROFILES.register(rubin_name(name), Profile(
                rubin_name(name), (name,), "C10; Rubin et al. 2026 Fig. S5D (downstream test, DEC-028)", declared=True))


_register_profiles()
_register_combinations()
_register_rubin_lines()
