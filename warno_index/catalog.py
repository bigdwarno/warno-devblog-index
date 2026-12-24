"""Canonical division and DLC tag data."""

# Canonical division tags, transcribed from the WARYES divisions catalog.
# This is deliberately data, not a broad regex, so tags remain stable across runs.
DIVISIONS = [
    "1 CANADIAN DIVISION", "1. LUFTLANDE-DIVISION", "1. PANZERGRENADIERDIVISION",
    "1ST ARMOURED DIVISION",
    "1ST CAVALRY DIVISION", "2ND INFANTRY DIVISION", "2ND MARINE DIVISION",
    "2ND PANZERGRENADIER DIVISION", "3RD ARMORED DIVISION", "4E DIVISIE",
    "4E DIVISION BLINDEE", "4TH ARMOURED DIVISION", "4TH MARINE DIVISION",
    "4TH MOTORIZED RIFLE DIVISION", "5E DIVISION BLINDEE", "5TH PANZER DIVISION",
    "6E DIVISION LEGERE BLINDEE", "6TH INFANTRY DIVISION (LIGHT)",
    "6TH GUARDS MOTOR RIFLE BRIGADE", "7TH PANZER DIVISION",
    "7TH INFANTRY DIVISION (LIGHT)", "8TH INFANTRY DIVISION (MECH.)",
    "9TH INFANTRY DIVISION (MOT.)", "9TH PANZER DIVISION",
    "11E DIVISION PARACHUTISTE", "11TH ARM. CAVALRY REGT.",
    "11TH ARM. CAVALRY REGIMENT", "16DE PANTSERDIVISIE", "19TH MOTOSTRELECKA DIVIZE",
    "20. MOT.-SCHUTZEN-DIVISION", "20TH TANK DIVISION", "24TH INFANTRY DIVISION (MECH.)",
    "25-YA TANK. DIV.", "25TH TANK DIVISION", "27-YA GV. MOTOSTRELK. DIV.",
    "27TH GUARDS MOTOR RIFLE DIVISION", "35TH INFANTRY DIVISION (MECH.)",
    "35TH GUARDS AIR ASSAULT BRIGADE", "39-YA GV. MOTOSTRELK. DIV.",
    "39TH GUARDS MOTOR RIFLE DIVISION", "56TH GUARDS AIR ASSAULT BRIGADE",
    "71-YA ZAP. TANK. DIV.", "76TH GUARDS AIRBORNE DIVISION",
    "79TH GUARDS TANK DIVISION", "82ND AIRBORNE DIVISION", "101ST AIRBORNE DIVISION",
    "119-Y OTD. TANK. POLK", "119TH INDEPENDENT TANK REGIMENT",
    "152E DIVISION D'INFANTERIE", "157TH MOTOR RIFLE DIVISION",
    "303. TANKOVA DIVIZE", "BERLIN COMMAND", "BERLINER GRUPPIERUNG",
    "CLKA", "DIVMOB", "DON-100", "HOME DEFENCE REGION LONDON",
    "JYSKE DIVISION", "K.D.A. BEZIRK ERFURT", "KORPUS DESANTOWY",
    "MNAD", "RUGENER GRUPPIERUNG", "TERRITORIALKOMMANDO SUD",
    "VERFUGUNGSTRUPPENKOMMANDO 42", "ZONE DE DEFENSE - PARIS",
    "1ST PANZERGRENADIERDIVISION", "1ST PANZERGRENADIER DIVISION",
    "2ND MOTOSTRELECKA DIVIZE", "1-YA GV. MOTOSTRELK. DIV.",
    "1-YA GV. TANK. DIV.", "2-YA GV. MOTOSTRELK. DIV.",
    "4 DYWIZJA ZMECHANIZOWANA", "20 WARSZAWSKA DYWIZJA PANCERNA",
    "16E DIVISION MECANISEE", "DIVISION ACORZANDA BRUNETE",
    "DIVISION MOBILISATION", "1ST TANKOVA DIVIZE", "303RD TANKOVA DIVIZE",
    "2-YA TAMANSKAYA GV. MOTOSTRELK. DIV.", "1-YA GVARDEYSKAYA PROLETARSKAYA MOTOSTRELKOVAYA DIVIZIYA",
    "DIVISION MECANIZADA GUZMAN EL BUENO N. 2", "M.T.T.", "26TH INFANTRY DIVISION",
    "1A DIVISIÓN DE TANQUES",
    "DIVIZIONI I 1-RË I KËMBËSORISË",
]

# Country membership for each canonical division tag. Multinational formations
# appear in every applicable country's list. “West Germany” and “East Germany”
# distinguish the two German states represented in WARNO.
DIVISIONS_BY_COUNTRY = {
    "United States": [
        "1ST CAVALRY DIVISION", "2ND MARINE DIVISION", "3RD ARMORED DIVISION",
        "4TH MARINE DIVISION",
        "6TH INFANTRY DIVISION (LIGHT)", "7TH INFANTRY DIVISION (LIGHT)",
        "8TH INFANTRY DIVISION (MECH.)", "9TH INFANTRY DIVISION (MOT.)",
        "11TH ARM. CAVALRY REGT.", "11TH ARM. CAVALRY REGIMENT",
        "24TH INFANTRY DIVISION (MECH.)", "26TH INFANTRY DIVISION",
        "35TH INFANTRY DIVISION (MECH.)",
        "82ND AIRBORNE DIVISION", "101ST AIRBORNE DIVISION",
        "BERLIN COMMAND", "MNAD",
    ],
    "Canada": ["1 CANADIAN DIVISION", "MNAD"],
    "United Kingdom": [
        "1ST ARMOURED DIVISION", "2ND INFANTRY DIVISION", "4TH ARMOURED DIVISION",
        "BERLIN COMMAND", "HOME DEFENCE REGION LONDON", "MNAD",
    ],
    "France": [
        "4E DIVISION BLINDEE", "5E DIVISION BLINDEE", "6E DIVISION LEGERE BLINDEE",
        "11E DIVISION PARACHUTISTE", "152E DIVISION D'INFANTERIE",
        "16E DIVISION MECANISEE", "ZONE DE DEFENSE - PARIS",
    ],
    "West Germany": [
        "1. LUFTLANDE-DIVISION", "1ST PANZERGRENADIERDIVISION",
        "1ST PANZERGRENADIER DIVISION", "2ND PANZERGRENADIER DIVISION",
        "20. MOT.-SCHUTZEN-DIVISION", "9TH PANZER DIVISION",
        "TERRITORIALKOMMANDO SUD", "VERFUGUNGSTRUPPENKOMMANDO 42",
    ],
    "East Germany": [
        "5TH PANZER DIVISION", "6TH GUARDS MOTOR RIFLE BRIGADE", "7TH PANZER DIVISION",
        "K.D.A. BEZIRK ERFURT", "BERLINER GRUPPIERUNG", "RUGENER GRUPPIERUNG",
        "4TH MOTORIZED RIFLE DIVISION",
    ],
    "Belgium": ["16DE PANTSERDIVISIE", "DIVMOB", "DIVISION MOBILISATION", "MNAD"],
    "Netherlands": ["4E DIVISIE", "CLKA", "MNAD"],
    "Spain": ["DIVISION ACORZANDA BRUNETE", "DIVISION MECANIZADA GUZMAN EL BUENO N. 2"],
    "Denmark": ["JYSKE DIVISION"],
    "Czechoslovakia": [
        "19TH MOTOSTRELECKA DIVIZE", "2ND MOTOSTRELECKA DIVIZE",
        "303. TANKOVA DIVIZE", "303RD TANKOVA DIVIZE", "1ST TANKOVA DIVIZE",
    ],
    "Poland": [
        "4 DYWIZJA ZMECHANIZOWANA", "20 WARSZAWSKA DYWIZJA PANCERNA",
        "KORPUS DESANTOWY",
    ],
    "Soviet Union": [
        "1-YA GV. MOTOSTRELK. DIV.", "1-YA GV. TANK. DIV.",
        "1-YA GVARDEYSKAYA PROLETARSKAYA MOTOSTRELKOVAYA DIVIZIYA",
        "2-YA GV. MOTOSTRELK. DIV.", "2-YA TAMANSKAYA GV. MOTOSTRELK. DIV.",
        "25-YA TANK. DIV.", "25TH TANK DIVISION", "27-YA GV. MOTOSTRELK. DIV.",
        "27TH GUARDS MOTOR RIFLE DIVISION", "35TH GUARDS AIR ASSAULT BRIGADE",
        "39-YA GV. MOTOSTRELK. DIV.", "39TH GUARDS MOTOR RIFLE DIVISION",
        "56TH GUARDS AIR ASSAULT BRIGADE", "71-YA ZAP. TANK. DIV.",
        "76TH GUARDS AIRBORNE DIVISION", "79TH GUARDS TANK DIVISION",
        "119TH INDEPENDENT TANK REGIMENT",
        "157TH MOTOR RIFLE DIVISION", "DON-100", "20TH TANK DIVISION",
    ],
    "Cuba": ["M.T.T.", "1A DIVISIÓN DE TANQUES"],
    "Albania": ["DIVIZIONI I 1-RË I KËMBËSORISË"],
    "Austria": ["1. PANZERGRENADIERDIVISION"],
}

# Steam's complete DLC product names as of the source-page review.
DLC_TAGS = [
    "Tropic Storm", "Nemesis #9 - Havana Sunrise", "LANDJUT", "Expansion Pass",
    "SOUTHAG", "Nemesis #8 - School's Out!", "Nemesis #7 - State of Emergency",
    "Nemesis #6 - The Magdeburg Counterstrike", "Nemesis #5 - Southern Flank",
    "Nemesis #4 - Capital Defence", "Nemesis #3 - Homefront", "NORTHAG",
    "RP #11 - Low Countries' Lions", "Early Access Pack", "Nemesis #1 - Air Assault",
    "Nemesis #2 - Plateau d'Albion", "Digital Guides", "Reinforcement Pack #1",
    "Reinforcement Pack #2 - Railway", "Reinforcement Pack #3 - Stoneware",
    "Reinforcement Pack #4 - Albion Map", "RP #5 - Valley and Factory",
    "RP #6 - Kreide", "RP #7 - Cliff", "RP #8 - Ohmen", "RP #9 - Surrounded",
    "RP #10 - Eiche",
]

# Map each DLC division to the canonical Steam DLC tag. Base-game divisions are omitted.
DIVISION_DLC = {
    "1 CANADIAN DIVISION": "SOUTHAG",
    "DIVISION MECANIZADA GUZMAN EL BUENO N. 2": "Nemesis #5 - Southern Flank",
    "2ND MOTOSTRELECKA DIVIZE": "Nemesis #5 - Southern Flank",
    "1ST CAVALRY DIVISION": "Nemesis #6 - The Magdeburg Counterstrike",
    "1-YA GVARDEYSKAYA PROLETARSKAYA MOTOSTRELKOVAYA DIVIZIYA": "Nemesis #6 - The Magdeburg Counterstrike",
    "ZONE DE DEFENSE - PARIS": "Nemesis #7 - State of Emergency",
    "DON-100": "Nemesis #7 - State of Emergency",
    "VERFUGUNGSTRUPPENKOMMANDO 42": "Nemesis #8 - School's Out!",
    "71-YA ZAP. TANK. DIV.": "Nemesis #8 - School's Out!",
    "M.T.T.": "Nemesis #9 - Havana Sunrise",
    "26TH INFANTRY DIVISION": "Nemesis #9 - Havana Sunrise",
    "1A DIVISIÓN DE TANQUES": "Tropic Storm",
    "JYSKE DIVISION": "LANDJUT",
    "CLKA": "RP #11 - Low Countries' Lions",
    "DIVMOB": "RP #11 - Low Countries' Lions",
    "1ST ARMOURED DIVISION": "NORTHAG",
    "2ND INFANTRY DIVISION": "NORTHAG",
    "4TH ARMOURED DIVISION": "NORTHAG",
}

DIVISION_MATCH_ALIASES = {
    "1. PANZERGRENADIERDIVISION": (
        "Austrian 1. Panzergrenadierdivision",
    ),
    "DIVIZIONI I 1-RË I KËMBËSORISË": (
        "Divizioni i 1-rë i Këmbësorisë",
        "Divizioni i 1-re i Kembesorise",
    ),
    "1A DIVISIÓN DE TANQUES": (
        "1a División de Tanques",
        "1a Division de Tanques",
    ),
    "2-YA TAMANSKAYA GV. MOTOSTRELK. DIV.": (
        "2-ya Tamanskaya Gvardeyskaya Motostrelkovaya Diviziya",
        "2nd Guards Tamanskaya Motor Rifle Division",
    ),
    "1-YA GV. MOTOSTRELK. DIV.": (
        "1-ya Gvardeyskaya Motostrelkovaya Diviziya",
    ),
    "1-YA GV. TANK. DIV.": ("1-ya Gvardeyskaya Tankovaya Diviziya",),
    "2-YA GV. MOTOSTRELK. DIV.": ("2-ya Gvardeyskaya Motostrelkovaya Diviziya",),
}

DIVISION_CANONICAL = {
    "AUSTRIAN 1. PANZERGRENADIERDIVISION": "1. PANZERGRENADIERDIVISION",
    "11TH ARM. CAVALRY REGT.": "11TH ARM. CAVALRY REGIMENT",
    "GRUPA DESANTOWA": "KORPUS DESANTOWY",
    "119-Y OTD. TANK. POLK": "119TH INDEPENDENT TANK REGIMENT",
    "1ST PANZERGRENADIERDIVISION": "1ST PANZERGRENADIER DIVISION",
    "UNTERNEHMEN ZENTRUM": "BERLINER GRUPPIERUNG",
    "25-YA TANK. DIV.": "25TH TANK DIVISION",
    "303. TANKOVA DIVIZE": "303RD TANKOVA DIVIZE",
    "1-YA GVARDEYSKAYA PROLETARSKAYA MOTOSTRELKOVAYA DIVIZIYA": "1-YA GV. MOTOSTRELK. DIV.",
    "2-YA GV. MOTOSTRELK. DIV.": "2-YA TAMANSKAYA GV. MOTOSTRELK. DIV.",
}

_grouped_divisions = {
    DIVISION_CANONICAL.get(name, name)
    for names in DIVISIONS_BY_COUNTRY.values()
    for name in names
}
_canonical_division_names = {DIVISION_CANONICAL.get(name, name) for name in DIVISIONS}
_ungrouped_divisions = _canonical_division_names - _grouped_divisions
if _ungrouped_divisions:
    raise ValueError(f"Divisions missing country assignments: {sorted(_ungrouped_divisions)}")


def canonical_divisions() -> list[str]:
    return sorted({DIVISION_CANONICAL.get(name, name) for name in DIVISIONS}, key=str.casefold)


def division_aliases() -> dict[str, list[str]]:
    aliases: dict[str, set[str]] = {name: set() for name in canonical_divisions()}
    for name in DIVISIONS:
        canonical = DIVISION_CANONICAL.get(name, name)
        if name != canonical:
            aliases[canonical].add(name)
        aliases[canonical].update(DIVISION_MATCH_ALIASES.get(name, ()))
    for alias, canonical in DIVISION_CANONICAL.items():
        if canonical in aliases:
            aliases[canonical].add(alias)
    return {name: sorted(values, key=str.casefold) for name, values in aliases.items()}
