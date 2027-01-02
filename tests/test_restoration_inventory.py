"""The restoration dashboard must distinguish recovered files from placeholders."""
import json
from pathlib import Path
import tempfile
import unittest
from tools.build_restoration_data import audit, ROOT

class RestorationInventoryTests(unittest.TestCase):
    def test_known_bodies_and_shared_stadium_models_are_not_overstated(self):
        data=audit()
        recovered={c['id'] for c in data['characters'] if c['body_available'] and not c['hero']}
        self.assertEqual(recovered,{'cra-1','cra-2','eniripsa-2','enutrof-2','iop-1'})
        # Generated bodies are playable, and never counted as recovered originals.
        generated={c['body_path'] for c in data['characters'] if c['body_generated']}
        self.assertEqual(len(generated),41)
        self.assertFalse(any(c['body_generated'] and c['body_available'] for c in data['characters']))
        rebuilt={s['model_path'] for s in data['stadiums'] if s['geometry_generated']}
        self.assertEqual({s['id'] for s in data['stadiums'] if s['geometry_generated']},{'BEACH','PIXEL','KARA','BRAKMAR','BONTA','FRIGOST','FOREST','BALLOTIN'})
        self.assertFalse(any(s['geometry_generated'] and s['original_geometry_available'] for s in data['stadiums']))
        self.assertEqual({a['path'] for a in data['asset_status'] if a['status']=='generated'},generated|rebuilt)
        self.assertFalse(any(a['available'] for a in data['asset_status'] if a['status']=='generated'))
        self.assertEqual(data['summary']['bodies_generated']+data['summary']['legends_generated'],41)
        self.assertEqual(data['summary']['geometry_found'],1)
        self.assertEqual(data['summary']['geometry_generated'],8)
        self.assertEqual(len(data['asset_status']),data['summary']['assets_expected'])
        self.assertEqual(sum(a['available'] for a in data['asset_status']),data['summary']['assets_found'])
        self.assertEqual(data['summary']['assets_missing'],data['summary']['assets_expected']-data['summary']['assets_found'])
        self.assertEqual(data['summary']['audio_from_video'],10)
        self.assertEqual(sum(a['status']=='restored_from_video' for a in data['asset_status']),10)
        self.assertEqual(data['summary']['completion_percent'],round(100*data['summary']['assets_found']/data['summary']['assets_expected'],1))
        self.assertEqual(data['summary']['assets_found'],sum(g['found'] for g in data['asset_groups']))
        self.assertEqual(data['summary']['assets_expected'],sum(g['expected'] for g in data['asset_groups']))
        self.assertEqual(next(g['expected'] for g in data['asset_groups'] if g['label'].startswith('Corps animés')),46)
        self.assertEqual({t['file'] for s in data['stadiums'] for t in s['tracks'] if t['restored_from_video']},
                         {f'music/music_{phase}_loop_{i:02d}.mp3' for phase in ('tactic','resolution') for i in range(1,4)}
                         | {f'music/8_bits_{phase}_{i:02d}.mp3' for phase in ('tactique','resolution') for i in range(1,3)})
        self.assertTrue(all(s['surface_available'] for s in data['stadiums']))
        self.assertTrue(all(not s['original_geometry_available'] for s in data['stadiums'] if s['id']!='FARMSTEAD'))
        self.assertEqual(next(c['name'] for c in data['characters'] if c['hero']==511),'Kabrok')

    def test_audio_deduplicates_references_includes_unreferenced_files_and_rejects_escape(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            def write(path,value):
                p=root/path;p.parent.mkdir(parents=True,exist_ok=True)
                p.write_text(json.dumps(value) if not isinstance(value,str) else value)
            write('resources/sound.json',{'one':'interface/click.mp3','alias':'interface/click.mp3','absent':'interactions/missing.mp3','escape':'../secret.mp3'})
            write('resources/stadiums.json',{'stadiums':{'FARMSTEAD':{'path':'theme/model.dae','strategicMusics':['music/one.mp3'],'resolutionMusics':['music/one.mp3']}}})
            write('resources/stadium_art.json',{'template':'assets/model.dae','stadiums':{'FARMSTEAD':'grass'},'textures':{'grass':{'path':'assets/grass.png'}}})
            write('resources/offline_characters.json',{'special_characters':[]})
            write('assets/sounds/interface/click.mp3','sound')
            write('assets/sounds/tuto/voice.mp3','voice')
            write('assets/sounds/music/one.mp3','music')
            write('assets/grass.png','image')
            write('assets/model.dae','geometry')
            data=audit(root);audio=data['audio']
            self.assertEqual(len(audio),3)
            self.assertEqual(data['summary']['audio_found'],3)
            self.assertEqual(data['summary']['audio_expected'],4)
            self.assertEqual(len(audio),3)  # The FX workshop keeps its own scope.
            click=next(a for a in audio if a['file']=='interface/click.mp3')
            self.assertEqual(click['aliases'],['one','alias'])
            self.assertFalse(next(a for a in audio if a['file']=='interactions/missing.mp3')['available'])
            self.assertFalse(next(a for a in audio if a['file']=='tuto/voice.mp3')['referenced'])
            self.assertFalse(any('..' in a['path'] for a in audio))
            with tempfile.NamedTemporaryFile() as external:
                external.write(b'not part of the checkout');external.flush()
                (root/'assets/sounds/interface/click.mp3').unlink()
                (root/'assets/sounds/interface/click.mp3').symlink_to(external.name)
                self.assertFalse(next(a for a in audit(root)['audio'] if a['file']=='interface/click.mp3')['available'])

if __name__=='__main__':unittest.main()
