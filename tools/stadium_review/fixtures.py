"""Prépare deux matchs de démonstration par stade pour `jeu.mjs` : avec et sans l'ouverture."""
import json
from pathlib import Path

from tools.browser_benchmark import create_fixture
from tools.flash_protocol import Codec
from tools.game_config import STADIUMS

sortie = Path('.local/stades/travail/fixtures')
sortie.mkdir(parents=True, exist_ok=True)
for numero, nom in enumerate(STADIUMS, 1):
    d = create_fixture('mixed')
    match = d['steps'][0]['decoded']
    for suffixe, sans_ouverture in (('', False), ('-jeu', True)):
        match.update(matchStadium=numero, skipIntro=sans_ouverture)
        d['steps'][0]['hex'] = Codec().envelope('MATCH_INFORMATION', match).hex()
        d['name'] = nom
        (sortie / f'{nom}{suffixe}.json').write_text(json.dumps(d))
print(*STADIUMS)
